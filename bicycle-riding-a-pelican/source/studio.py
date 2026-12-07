"""The Blender side: materials, sky, lights, camera, meshes and the Cycles settings."""
import math
import os

import numpy as np

import bpy
from mathutils import Matrix

from common import norm
from timeline import FPS, SUN_ELEVATION

HERE = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------ node helpers
class N:
    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.out = self.nt.nodes.new("ShaderNodeOutputMaterial")

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def feed(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.nt.links.new(value, socket)
        else:
            socket.default_value = value

    def attr(self, name, out="Color"):
        return self.node("ShaderNodeAttribute", attribute_name=name).outputs[out]

    def math(self, op, a, b=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.feed(n.inputs[0], a)
        if b is not None:
            self.feed(n.inputs[1], b)
        return n.outputs[0]

    def vmath(self, op, a, b=None):
        n = self.node("ShaderNodeVectorMath", operation=op)
        self.feed(n.inputs[0], a)
        if b is not None:
            self.feed(n.inputs[1], b)
        return n.outputs["Value" if op in ("DOT_PRODUCT", "LENGTH") else "Vector"]

    def maprange(self, v, a, b, c=0.0, d=1.0, smooth=True):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP" if smooth else "LINEAR")
        self.feed(n.inputs["Value"], v)
        for key, val in (("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            self.feed(n.inputs[key], val)
        return n.outputs["Result"]

    def mix(self, fac, a, b):
        n = self.node("ShaderNodeMix", data_type="RGBA")
        ins = {s.identifier: s for s in n.inputs}
        self.feed(ins["Factor_Float"], fac)
        self.feed(ins["A_Color"], a)
        self.feed(ins["B_Color"], b)
        return {s.identifier: s for s in n.outputs}["Result_Color"]

    def noise(self, vec, scale, detail=2.0, rough=0.55):
        n = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        self.feed(n.inputs["Vector"], vec)
        self.feed(n.inputs["Scale"], scale)
        self.feed(n.inputs["Detail"], detail)
        self.feed(n.inputs["Roughness"], rough)
        return n.outputs["Fac"]

    def bsdf(self, **inputs):
        n = self.node("ShaderNodeBsdfPrincipled")
        for k, v in inputs.items():
            self.feed(n.inputs[k.replace("_", " ")], v)
        return n.outputs[0]

    def shader(self, kind, **inputs):
        n = self.node(kind)
        for k, v in inputs.items():
            self.feed(n.inputs[k], v)
        return n.outputs[0]

    def mix_shader(self, fac, a, b):
        n = self.node("ShaderNodeMixShader")
        self.feed(n.inputs[0], fac)
        self.nt.links.new(a, n.inputs[1])
        self.nt.links.new(b, n.inputs[2])
        return n.outputs[0]

    def done(self, shader):
        self.nt.links.new(shader, self.out.inputs["Surface"])


def rgba(c):
    return (c[0], c[1], c[2], 1.0)


class Materials:
    def __init__(self):
        self.m = {}
        self.sun_inputs = []

    def get(self, name):
        if name not in self.m:
            mat = bpy.data.materials.new(name)
            getattr(self, "make_" + name)(N(mat))
            self.m[name] = mat
        return self.m[name]

    def _simple(self, n, col=None, **kw):
        base = n.attr("col") if col is None else rgba(col)
        n.done(n.bsdf(Base_Color=base, **kw))

    def make_feather(self, n):
        col = n.attr("col")
        grain = n.noise(n.node("ShaderNodeNewGeometry").outputs["Position"], 60.0, 1.0)
        n.done(n.bsdf(Base_Color=col, Roughness=0.62, Sheen_Weight=0.25, Sheen_Roughness=0.4,
                      Specular_IOR_Level=0.25, Emission_Color=col,
                      Emission_Strength=n.maprange(grain, 0.3, 0.7, 0.014, 0.022)))

    def make_bill(self, n):
        col = n.attr("col")
        n.done(n.bsdf(Base_Color=col, Roughness=0.36, Coat_Weight=0.2, Emission_Color=col, Emission_Strength=0.035))

    def make_pouch(self, n):
        col = n.attr("col")
        a = n.bsdf(Base_Color=col, Roughness=0.40, Coat_Weight=0.15, Emission_Color=col, Emission_Strength=0.06)
        b = n.shader("ShaderNodeBsdfTranslucent", Color=col)
        n.done(n.mix_shader(0.42, a, b))

    def make_eye(self, n):
        self._simple(n, Roughness=0.05, Coat_Weight=0.6)

    def make_bikeeye(self, n):
        col = n.attr("col")
        n.done(n.bsdf(Base_Color=col, Roughness=0.04, Coat_Weight=0.8, Emission_Color=col, Emission_Strength=0.16))

    def make_glint(self, n):
        n.done(n.shader("ShaderNodeEmission", Color=(1, 0.97, 0.92, 1), Strength=2.6))

    def make_paint(self, n):
        self._simple(n, Roughness=0.24, Coat_Weight=0.9, Coat_Roughness=0.04, Metallic=0.15)

    def make_chrome(self, n):
        self._simple(n, (0.74, 0.74, 0.76), Roughness=0.15, Metallic=1.0)

    def make_chain(self, n):
        self._simple(n, (0.055, 0.055, 0.062), Roughness=0.38, Metallic=0.85)

    def make_tire(self, n):
        self._simple(n, Roughness=0.72)

    def make_cream(self, n):
        self._simple(n, Roughness=0.45)

    def make_leather(self, n):
        self._simple(n, (0.17, 0.060, 0.019), Roughness=0.40, Coat_Weight=0.15)

    def make_can(self, n):
        n.done(n.bsdf(Base_Color=(0.98, 0.66, 0.17, 1), Roughness=0.24, Metallic=0.85, Emission_Color=(1.0, 0.55, 0.08, 1), Emission_Strength=0.30))

    def make_brass(self, n):
        self._simple(n, (0.91, 0.61, 0.17), Roughness=0.16, Metallic=1.0)

    def make_cloth(self, n):
        col = n.attr("col")
        a = n.bsdf(Base_Color=col, Roughness=0.8, Sheen_Weight=0.5, Emission_Color=col, Emission_Strength=0.05)
        b = n.shader("ShaderNodeBsdfTranslucent", Color=col)
        n.done(n.mix_shader(0.3, a, b))

    def make_wood(self, n):
        self._simple(n, Roughness=0.45, Coat_Weight=0.3)

    def make_line(self, n):
        n.done(n.bsdf(Base_Color=(0.8, 0.8, 0.8, 1), Roughness=0.3, Emission_Color=(1, 0.9, 0.75, 1), Emission_Strength=0.35))

    def make_fish(self, n):
        col = n.attr("col")
        n.done(n.bsdf(Base_Color=col, Roughness=0.24, Metallic=0.55, Coat_Weight=0.5, Emission_Color=col, Emission_Strength=0.05))

    def make_whale(self, n):
        col = n.attr("col")
        p = n.attr("rest", "Vector")
        bumps = n.node("ShaderNodeBump")
        n.feed(bumps.inputs["Height"], n.noise(p, 3.2, 4.0))
        bumps.inputs["Strength"].default_value = 0.35
        bumps.inputs["Distance"].default_value = 0.12
        mottled = n.mix(n.maprange(n.noise(p, 1.3, 5.0, 0.65), 0.52, 0.68, 0.0, 0.55), col, (0.20, 0.22, 0.24, 1))
        n.done(n.bsdf(Base_Color=mottled, Roughness=0.27, Normal=bumps.outputs[0], Coat_Weight=0.35, Coat_Roughness=0.08))

    def make_drop(self, n):
        a = n.bsdf(Base_Color=(0.90, 0.94, 0.97, 1), Roughness=0.14, Emission_Color=(1.0, 0.86, 0.74, 1), Emission_Strength=0.31)
        b = n.shader("ShaderNodeBsdfTranslucent", Color=(0.9, 0.9, 0.95, 1))
        c = n.mix_shader(0.35, a, b)
        n.done(n.mix_shader(0.12, c, n.shader("ShaderNodeBsdfTransparent")))

    def make_mist(self, n):
        lw = n.node("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.5
        soft = n.math("POWER", n.math("SUBTRACT", 1.0, lw.outputs["Facing"], True), 2.2)
        puff = n.noise(n.node("ShaderNodeNewGeometry").outputs["Position"], 8.0, 4.0, 0.65)
        alpha = n.math("MULTIPLY", n.math("MULTIPLY", soft, n.maprange(puff, 0.40, 0.68, 0.0, 1.0)), n.attr("fade", "Fac"), True)
        glow = n.shader("ShaderNodeEmission", Color=(1.0, 0.89, 0.85, 1), Strength=0.84)
        n.done(n.mix_shader(n.math("MULTIPLY", alpha, 0.38), n.shader("ShaderNodeBsdfTransparent"), glow))

    def make_water(self, n):
        wco = n.attr("wco", "Vector")
        cam = n.node("ShaderNodeCameraData").outputs["View Distance"]
        h = n.math("ADD", n.math("MULTIPLY", n.noise(wco, 1.7, 3.0, 0.55), 0.150),
                   n.math("MULTIPLY", n.noise(wco, 6.5, 2.0, 0.5), 0.030))
        bump = n.node("ShaderNodeBump")
        n.feed(bump.inputs["Height"], h)
        bump.inputs["Distance"].default_value = 1.0
        n.feed(bump.inputs["Strength"], n.maprange(cam, 12.0, 220.0, 1.0, 0.30))
        crest = n.attr("crest", "Fac")
        body = n.mix(crest, (0.0006, 0.0100, 0.0170, 1), (0.000, 0.150, 0.125, 1))
        water = n.bsdf(Base_Color=(0.001, 0.012, 0.020, 1), IOR=1.333,
                       Roughness=n.maprange(cam, 10.0, 600.0, 0.055, 0.32),
                       Normal=bump.outputs[0], Emission_Color=body, Emission_Strength=0.62)
        foam = n.attr("foam", "Fac")
        lace = n.noise(wco, 5.2, 5.0, 0.68)
        cover = n.math("ADD", n.math("MULTIPLY", foam, 0.55), n.math("MULTIPLY", n.math("SUBTRACT", lace, 0.5), 1.9))
        mask = n.math("MULTIPLY", n.maprange(cover, 0.10, 0.42), n.maprange(foam, 0.02, 0.30), True)
        white = n.bsdf(Base_Color=(0.74, 0.76, 0.78, 1), Roughness=0.75, Emission_Color=(0.55, 0.55, 0.65, 1), Emission_Strength=0.08)
        surf = n.mix_shader(mask, water, white)
        # aerial haze that matches the horizon of the baked sky
        sun = n.node("ShaderNodeCombineXYZ")
        sun.inputs[0].default_value = 1.0
        self.sun_inputs.append(sun)
        view = n.vmath("MULTIPLY", n.node("ShaderNodeNewGeometry").outputs["Incoming"], (-1.0, -1.0, 0.0))
        side = n.math("POWER", n.math("ADD", n.math("MULTIPLY", n.vmath("DOT_PRODUCT", n.vmath("NORMALIZE", view), sun.outputs[0]), 0.5), 0.5, True), 2.6)
        haze_col = n.mix(side, (0.50, 0.31, 0.43, 1), (1.35, 0.54, 0.16, 1))
        haze = n.shader("ShaderNodeEmission", Color=haze_col, Strength=1.0)
        f = n.math("SUBTRACT", 1.0, n.math("POWER", 2.718, n.math("MULTIPLY", n.math("POWER", n.math("DIVIDE", cam, 520.0), 1.35), -1.0)), True)
        n.done(n.mix_shader(f, surf, haze))


class Mesh:
    def __init__(self, name, faces, nverts, material, attrs):
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.zeros((nverts, 3), np.float32), [], faces)
        me.shade_smooth()
        me.materials.append(material)
        self.me = me
        self.ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(self.ob)
        me.attributes.new("velocity", "FLOAT_VECTOR", "POINT")
        for key, (kind, data) in attrs.items():
            me.attributes.new(key, kind, "POINT")
            self.put(key, data)

    def put(self, key, data):
        a = self.me.attributes[key]
        field = {"FLOAT": "value", "FLOAT_VECTOR": "vector", "FLOAT_COLOR": "color"}[a.data_type]
        a.data.foreach_set(field, np.ascontiguousarray(data, np.float32).ravel())

    def set(self, P, V):
        self.put("position", P)
        self.put("velocity", V)
        self.me.update()


class RigMeshes:
    """One mesh per material for a Rig; parts are written into their slices."""

    def __init__(self, rig, mats, tag, extra=None):
        groups = {}
        for part in rig.parts:
            groups.setdefault(part[1], []).append(part)
        self.groups = []
        for mat, parts in groups.items():
            faces, cols, names, base = [], [], [], 0
            for name, _, f, nv, col in parts:
                faces += [tuple(i + base for i in face) for face in f]
                cols.append(col)
                names.append((name, nv))
                base += nv
            col = np.concatenate(cols)
            attrs = {"col": ("FLOAT_COLOR", np.concatenate([col, np.ones((len(col), 1))], 1))}
            for key, (kind, per_part) in (extra or {}).items():
                attrs[key] = (kind, np.concatenate([per_part[nm] for nm, _ in names]))
            self.groups.append((Mesh(tag + "_" + mat, faces, base, mats.get(mat), attrs), names))

    def set(self, before, now, after, h):
        for mesh, names in self.groups:
            P = np.concatenate([now[n] for n, _ in names]).astype(np.float32)
            V = ((np.concatenate([after[n] for n, _ in names]) - np.concatenate([before[n] for n, _ in names])) / (2 * h)).astype(np.float32)
            V[np.linalg.norm(V, axis=1) > 60.0] = 0.0
            for n, nv in names:
                assert len(now[n]) == nv, (n, len(now[n]), nv)
            mesh.set(P, V)


class Studio:
    def __init__(self, width, height, samples):
        for o in list(bpy.data.objects):
            bpy.data.objects.remove(o)
        sc = bpy.context.scene
        self.sc = sc
        sc.render.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "OPTIX"
        c = sc.cycles
        c.device = "GPU"
        c.samples = samples
        c.use_adaptive_sampling = True
        c.adaptive_threshold = 0.018
        c.use_denoising = True
        c.denoiser = "OPENIMAGEDENOISE"
        c.denoising_use_gpu = True
        c.max_bounces = 6
        c.diffuse_bounces = 3
        c.glossy_bounces = 3
        c.transmission_bounces = 4
        c.transparent_max_bounces = 48
        c.sample_clamp_indirect = 6.0
        c.caustics_reflective = False
        c.caustics_refractive = False
        sc.render.use_persistent_data = True
        sc.render.use_motion_blur = True
        sc.render.motion_blur_shutter = 0.38
        sc.render.fps = FPS
        sc.render.resolution_x, sc.render.resolution_y = width, height
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGB"
        sc.view_settings.view_transform = "Khronos PBR Neutral"
        sc.view_settings.exposure = 0.0
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
        self.mats = Materials()

        world = bpy.data.worlds.new("sky")
        sc.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()
        tc = nt.nodes.new("ShaderNodeTexCoord")
        self.mapping = nt.nodes.new("ShaderNodeMapping")
        env = nt.nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(os.path.join(HERE, "out", "sky.exr"))
        self.bg = nt.nodes.new("ShaderNodeBackground")
        out = nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(tc.outputs["Generated"], self.mapping.inputs["Vector"])
        nt.links.new(self.mapping.outputs["Vector"], env.inputs["Vector"])
        nt.links.new(env.outputs["Color"], self.bg.inputs["Color"])
        nt.links.new(self.bg.outputs[0], out.inputs["Surface"])

        def sun(name, colour, energy, angle):
            li = bpy.data.lights.new(name, "SUN")
            li.color = colour
            li.energy = energy
            li.angle = math.radians(angle)
            ob = bpy.data.objects.new(name, li)
            sc.collection.objects.link(ob)
            return ob

        self.sun = sun("sun", (1.0, 0.58, 0.30), 4.2, 1.6)
        self.fill = sun("fill", (1.0, 0.82, 0.74), 0.8, 30)
        self.rim = sun("rim", (1.0, 0.55, 0.28), 0.0, 4)
        self.glint = sun("glint", (1.0, 0.55, 0.24), 0.0, 5)
        self.cast = bpy.data.collections.new("cast")
        self.water = bpy.data.collections.new("water")
        self.fill.light_linking.receiver_collection = self.cast
        self.rim.light_linking.receiver_collection = self.cast
        self.glint.light_linking.receiver_collection = self.water

        cam = bpy.data.cameras.new("cam")
        cam.sensor_fit = "VERTICAL"
        cam.sensor_height = 36.0
        cam.clip_end = 8000
        self.cam = bpy.data.objects.new("cam", cam)
        sc.collection.objects.link(self.cam)
        sc.camera = self.cam

    @staticmethod
    def aim(light, direction):
        d = norm(direction)
        z = d
        x = norm(np.cross((0, 0, 1) if abs(z[2]) < 0.95 else (0, 1, 0), z))
        y = np.cross(z, x)
        light.rotation_euler = Matrix(np.stack([x, y, z], 1).tolist()).to_euler()

    def light(self, sun_az, sun_el, fill_dir, fill=0.8, sun=4.2, rim=0.0, rim_dir=(0, 1, 0.3), sky=1.0, exposure=0.0,
              glint=0.0, glint_az=0.0, glint_el=10.0):
        a = math.radians(sun_az)
        self.mapping.inputs["Rotation"].default_value = (0.0, 0.0, -a)
        for s in self.mats.sun_inputs:
            s.inputs[0].default_value = math.cos(a)
            s.inputs[1].default_value = math.sin(a)
        e = math.radians(sun_el)
        self.aim(self.sun, (math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
        self.sun.data.energy = sun
        self.aim(self.fill, fill_dir)
        self.fill.data.energy = fill
        self.aim(self.rim, rim_dir)
        self.rim.data.energy = rim
        ga, ge = math.radians(glint_az), math.radians(glint_el)
        self.aim(self.glint, (math.cos(ge) * math.cos(ga), math.cos(ge) * math.sin(ga), math.sin(ge)))
        self.glint.data.energy = glint
        self.bg.inputs["Strength"].default_value = sky
        self.sc.view_settings.exposure = exposure

    def camera(self, cams, lens, focus, fstop):
        """cams = three (position, target, roll) at t-1 frame, t, t+1 frame."""
        c = self.cam
        c.animation_data_clear()
        last = None
        for frame, (pos, tgt, roll) in zip((1, 2, 3), cams):
            f = norm(np.asarray(tgt, float) - pos)
            r = norm(np.cross(f, (0, 0, 1)))
            u = np.cross(r, f)
            r, u = r * math.cos(roll) + u * math.sin(roll), u * math.cos(roll) - r * math.sin(roll)
            M = Matrix(np.stack([r, u, -f], 1).tolist())
            e = M.to_euler("XYZ", last) if last is not None else M.to_euler("XYZ")
            last = e
            c.location = tuple(pos)
            c.rotation_euler = e
            c.keyframe_insert("location", frame=frame)
            c.keyframe_insert("rotation_euler", frame=frame)
        c.data.lens = lens
        c.data.dof.use_dof = fstop > 0
        c.data.dof.focus_distance = focus
        c.data.dof.aperture_fstop = max(fstop, 0.1)
        self.sc.frame_set(2)

    def render(self, path):
        self.sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
