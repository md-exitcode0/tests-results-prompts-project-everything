"""Blender side: Cycles set-up, the voxel material, a day/night sky, lights, camera and asset instancing."""
import math
import os

import bpy
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30


def norm(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def mesh_from_asset(name, a, split=False):
    """Quads with per-face colour (fc) and glow (fg). split: faces that glow get material slot 1 (the only emitters)."""
    P = a["P"]
    n = len(P)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n * 4)
    me.vertices.foreach_set("co", P.reshape(-1))
    me.loops.add(n * 4)
    me.loops.foreach_set("vertex_index", np.arange(n * 4, dtype=np.int32))
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, n * 4, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(n, 4, np.int32))
    me.update(calc_edges=False)
    c = me.attributes.new("fc", "FLOAT_COLOR", "FACE")
    c.data.foreach_set("color", np.ascontiguousarray(a["fc"], np.float32).reshape(-1))
    g = me.attributes.new("fg", "FLOAT", "FACE")
    g.data.foreach_set("value", np.ascontiguousarray(a["fg"], np.float32))
    if split:
        me.polygons.foreach_set("material_index", (np.asarray(a["fg"]) > 0).astype(np.int32))
    return me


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
        c.adaptive_threshold = 0.02
        c.use_denoising = True
        c.denoiser = "OPTIX"
        c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        c.denoising_use_gpu = True
        c.max_bounces = 5
        c.diffuse_bounces = 3
        c.glossy_bounces = 2
        c.transmission_bounces = 2
        c.transparent_max_bounces = 16
        c.sample_clamp_indirect = 5.0
        c.sample_clamp_direct = 30.0
        c.caustics_reflective = False
        c.caustics_refractive = False
        c.light_sampling_threshold = 0.01
        sc.render.use_persistent_data = True
        sc.render.use_motion_blur = True
        sc.render.motion_blur_shutter = float(os.environ.get("SKY_SHUTTER", 0.30))
        sc.render.fps = FPS
        sc.render.resolution_x, sc.render.resolution_y = width, height
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGB"
        sc.view_settings.view_transform = "Khronos PBR Neutral"
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
        self.assets = {}
        self.night = None
        self._materials()
        self._world()
        self._lights()
        cam = bpy.data.cameras.new("cam")
        cam.sensor_fit = "VERTICAL"
        cam.sensor_height = 36.0
        cam.clip_start = 0.5
        cam.clip_end = 40000
        self.cam = bpy.data.objects.new("cam", cam)
        sc.collection.objects.link(self.cam)
        sc.camera = self.cam

    # ------------------------------------------------------------ materials
    def _materials(self):
        m = bpy.data.materials.new("vox")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        fc = nt.nodes.new("ShaderNodeAttribute")
        fc.attribute_name = "fc"
        fg = nt.nodes.new("ShaderNodeAttribute")
        fg.attribute_name = "fg"
        # night and time reach the shaders through each object's colour, so nothing in the node trees changes per frame
        # (changing a node value makes Cycles rebuild every mesh's BVH: two seconds a frame)
        oi = nt.nodes.new("ShaderNodeObjectInfo")
        sepc = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(oi.outputs["Color"], sepc.inputs["Color"])
        # emission = glow * (floor + (1 - floor) * night)
        fl = nt.nodes.new("ShaderNodeMath")
        fl.operation = "MULTIPLY_ADD"
        nt.links.new(fc.outputs["Alpha"], fl.inputs[0])
        fl.inputs[0].default_value = 0.0
        # (1 - floor) * night + floor
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        nt.links.new(fc.outputs["Alpha"], inv.inputs[1])
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY_ADD"
        nt.links.new(inv.outputs[0], mul.inputs[0])
        nt.links.new(sepc.outputs["Red"], mul.inputs[1])
        nt.links.new(fc.outputs["Alpha"], mul.inputs[2])
        strength = nt.nodes.new("ShaderNodeMath")
        strength.operation = "MULTIPLY"
        nt.links.new(fg.outputs["Fac"], strength.inputs[0])
        nt.links.new(mul.outputs[0], strength.inputs[1])
        nt.links.new(fc.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(fc.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(strength.outputs[0], bsdf.inputs["Emission Strength"])
        bsdf.inputs["Roughness"].default_value = 0.78
        bsdf.inputs["Specular IOR Level"].default_value = 0.25
        nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
        self.vox = m   # the glowing faces
        # everything that does not glow gets a plain material: Cycles treats every triangle of an emissive material as a light
        # (5M of them), which costs seconds a frame in the light tree and drowns the sampling
        p = bpy.data.materials.new("vox_plain")
        p.use_nodes = True
        pt = p.node_tree
        pt.nodes.clear()
        pout = pt.nodes.new("ShaderNodeOutputMaterial")
        pb = pt.nodes.new("ShaderNodeBsdfPrincipled")
        pfc = pt.nodes.new("ShaderNodeAttribute")
        pfc.attribute_name = "fc"
        pt.links.new(pfc.outputs["Color"], pb.inputs["Base Color"])
        pb.inputs["Roughness"].default_value = 0.78
        pb.inputs["Specular IOR Level"].default_value = 0.25
        pt.links.new(pb.outputs[0], pout.inputs["Surface"])
        self.vox_plain = p
        self.time_values = []
        self._water_materials()

    def _water_materials(self):
        def base(name):
            m = bpy.data.materials.new(name)
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
            fc = nt.nodes.new("ShaderNodeAttribute")
            fc.attribute_name = "fc"
            oi = nt.nodes.new("ShaderNodeObjectInfo")
            sepc = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(oi.outputs["Color"], sepc.inputs["Color"])
            tv = nt.nodes.new("ShaderNodeMath")
            tv.operation = "MULTIPLY"
            tv.inputs[1].default_value = 1350.0
            nt.links.new(sepc.outputs["Green"], tv.inputs[0])
            tc = nt.nodes.new("ShaderNodeTexCoord")
            return m, nt, bsdf, fc, tv, tc

        # still water: slow shimmering blocks, glossy so it mirrors the sky
        m, nt, bsdf, fc, tv, tc = base("water")
        vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "SCALE"; vm.inputs["Scale"].default_value = 0.5
        nt.links.new(tc.outputs["Object"], vm.inputs[0])
        fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "FLOOR"
        nt.links.new(vm.outputs[0], fl.inputs[0])
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"; nz.inputs["Scale"].default_value = 0.9; nz.inputs["Detail"].default_value = 1.0
        nt.links.new(fl.outputs[0], nz.inputs["Vector"])
        sc = nt.nodes.new("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = 0.05
        nt.links.new(tv.outputs[0], sc.inputs[0])
        nt.links.new(sc.outputs[0], nz.inputs["W"])
        br = nt.nodes.new("ShaderNodeMath"); br.operation = "MULTIPLY_ADD"; br.inputs[1].default_value = 0.7; br.inputs[2].default_value = 0.72
        nt.links.new(nz.outputs["Fac"], br.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1.0
        nt.links.new(fc.outputs["Color"], mix.inputs["A"])
        nt.links.new(br.outputs[0], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.10
        bsdf.inputs["Specular IOR Level"].default_value = 0.9
        self.water = m

        # falls: voxel streaks that descend three voxels a frame
        m, nt, bsdf, fc, tv, tc = base("falls")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs[0])
        zf = nt.nodes.new("ShaderNodeMath"); zf.operation = "MULTIPLY_ADD"; zf.inputs[1].default_value = 3.0
        nt.links.new(tv.outputs[0], zf.inputs[0])
        nt.links.new(sep.outputs["Z"], zf.inputs[2])
        zs = nt.nodes.new("ShaderNodeMath"); zs.operation = "DIVIDE"; zs.inputs[1].default_value = 3.0
        nt.links.new(zf.outputs[0], zs.inputs[0])
        zfl = nt.nodes.new("ShaderNodeMath"); zfl.operation = "FLOOR"
        nt.links.new(zs.outputs[0], zfl.inputs[0])
        xf = nt.nodes.new("ShaderNodeMath"); xf.operation = "FLOOR"
        nt.links.new(sep.outputs["X"], xf.inputs[0])
        yf = nt.nodes.new("ShaderNodeMath"); yf.operation = "FLOOR"
        nt.links.new(sep.outputs["Y"], yf.inputs[0])
        com = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(xf.outputs[0], com.inputs["X"]); nt.links.new(yf.outputs[0], com.inputs["Y"]); nt.links.new(zfl.outputs[0], com.inputs["Z"])
        wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"
        nt.links.new(com.outputs[0], wn.inputs["Vector"])
        br = nt.nodes.new("ShaderNodeMath"); br.operation = "MULTIPLY_ADD"; br.inputs[1].default_value = 0.95; br.inputs[2].default_value = 0.62
        nt.links.new(wn.outputs["Value"], br.inputs[0])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs["Factor"].default_value = 1.0
        nt.links.new(fc.outputs["Color"], mix.inputs["A"])
        nt.links.new(br.outputs[0], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.35
        bsdf.inputs["Roughness"].default_value = 0.35
        self.falls = m

    # ------------------------------------------------------------ sky
    def _world(self):
        world = bpy.data.worlds.new("sky")
        self.sc.world = world
        world.use_nodes = True
        nt = world.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputWorld")
        bg = nt.nodes.new("ShaderNodeBackground")
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "MULTIPLE_SCATTERING"
        sky.sun_disc = False
        sky.air_density = 1.4
        sky.aerosol_density = 2.4
        sky.ozone_density = 1.0
        sky.altitude = 400.0
        sky.ground_albedo = 0.2
        self.sky = sky
        # night sky: deep gradient, stars, a milky band
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.distance = "EUCLIDEAN"
        vor.inputs["Scale"].default_value = 260.0
        vor.inputs["Randomness"].default_value = 1.0
        vec = nt.nodes.new("ShaderNodeVectorMath")
        vec.operation = "MULTIPLY"
        vec.inputs[1].default_value = (2.0, 2.0, 2.0)
        nt.links.new(tc.outputs["Generated"], vec.inputs[0])
        nt.links.new(vec.outputs[0], vor.inputs["Vector"])
        stars = nt.nodes.new("ShaderNodeMapRange")
        stars.inputs["From Min"].default_value = 0.075
        stars.inputs["From Max"].default_value = 0.0
        stars.inputs["To Min"].default_value = 0.0
        stars.inputs["To Max"].default_value = 1.0
        stars.clamp = True
        nt.links.new(vor.outputs["Distance"], stars.inputs["Value"])
        stars2 = nt.nodes.new("ShaderNodeMath")
        stars2.operation = "POWER"
        stars2.inputs[1].default_value = 3.0
        nt.links.new(stars.outputs[0], stars2.inputs[0])
        twinkle = nt.nodes.new("ShaderNodeTexNoise")
        twinkle.inputs["Scale"].default_value = 90.0
        nt.links.new(vec.outputs[0], twinkle.inputs["Vector"])
        tw = nt.nodes.new("ShaderNodeMath")
        tw.operation = "MULTIPLY"
        nt.links.new(stars2.outputs[0], tw.inputs[0])
        nt.links.new(twinkle.outputs["Fac"], tw.inputs[1])
        starcol = nt.nodes.new("ShaderNodeMath")
        starcol.operation = "MULTIPLY"
        starcol.inputs[1].default_value = 55.0
        nt.links.new(tw.outputs[0], starcol.inputs[0])
        # milky band (noise stretched along a tilted great circle)
        band = nt.nodes.new("ShaderNodeTexNoise")
        band.inputs["Scale"].default_value = 3.2
        band.inputs["Detail"].default_value = 8.0
        nt.links.new(tc.outputs["Generated"], band.inputs["Vector"])
        tilt = nt.nodes.new("ShaderNodeMath")
        tilt.operation = "ABSOLUTE"
        mix_z = nt.nodes.new("ShaderNodeMath")
        mix_z.operation = "MULTIPLY_ADD"
        mix_z.inputs[1].default_value = 1.0
        nt.links.new(sep.outputs["Y"], mix_z.inputs[0])
        mix_z.inputs[2].default_value = 0.0
        nt.links.new(mix_z.outputs[0], tilt.inputs[0])
        bandmask = nt.nodes.new("ShaderNodeMapRange")
        bandmask.inputs["From Min"].default_value = 0.55
        bandmask.inputs["From Max"].default_value = 0.0
        bandmask.clamp = True
        nt.links.new(tilt.outputs[0], bandmask.inputs["Value"])
        bandf = nt.nodes.new("ShaderNodeMath")
        bandf.operation = "MULTIPLY"
        nt.links.new(bandmask.outputs[0], bandf.inputs[0])
        nt.links.new(band.outputs["Fac"], bandf.inputs[1])
        bandc = nt.nodes.new("ShaderNodeMix")
        bandc.data_type = "RGBA"
        bandc.inputs["A"].default_value = (0.02, 0.03, 0.10, 1.0)
        bandc.inputs["B"].default_value = (0.55, 0.38, 0.85, 1.0)
        nt.links.new(bandf.outputs[0], bandc.inputs["Factor"])
        zgrad = nt.nodes.new("ShaderNodeMapRange")
        zgrad.inputs["From Min"].default_value = -0.1
        zgrad.inputs["From Max"].default_value = 0.8
        nt.links.new(sep.outputs["Z"], zgrad.inputs["Value"])
        zc = nt.nodes.new("ShaderNodeMix")
        zc.data_type = "RGBA"
        zc.inputs["A"].default_value = (0.06, 0.06, 0.22, 1.0)
        zc.inputs["B"].default_value = (0.004, 0.007, 0.045, 1.0)
        nt.links.new(zgrad.outputs[0], zc.inputs["Factor"])
        nightsky = nt.nodes.new("ShaderNodeMix")
        nightsky.data_type = "RGBA"
        nightsky.blend_type = "ADD"
        nightsky.inputs["Factor"].default_value = 1.0
        nt.links.new(zc.outputs["Result"], nightsky.inputs["A"])
        nt.links.new(bandc.outputs["Result"], nightsky.inputs["B"])
        nightsky2 = nt.nodes.new("ShaderNodeMix")
        nightsky2.data_type = "RGBA"
        nightsky2.blend_type = "ADD"
        nightsky2.inputs["Factor"].default_value = 1.0
        nt.links.new(nightsky.outputs["Result"], nightsky2.inputs["A"])
        nt.links.new(starcol.outputs[0], nightsky2.inputs["B"])
        self.night_sky_mix = nt.nodes.new("ShaderNodeMix")
        self.night_sky_mix.data_type = "RGBA"
        self.night_sky_mix.inputs["Factor"].default_value = 0.0
        nt.links.new(sky.outputs["Color"], self.night_sky_mix.inputs["A"])
        nt.links.new(nightsky2.outputs["Result"], self.night_sky_mix.inputs["B"])
        nt.links.new(self.night_sky_mix.outputs["Result"], bg.inputs["Color"])
        nt.links.new(bg.outputs[0], out.inputs["Surface"])
        self.bg = bg
        # a thin haze lets the far world fade the way distance should
        self.haze = nt.nodes.new("ShaderNodeVolumeScatter")
        self.haze.inputs["Density"].default_value = 0.0
        self.haze_color = self.haze.inputs["Color"]
        nt.links.new(self.haze.outputs[0], out.inputs["Volume"])

    def _lights(self):
        def sun(name, colour, energy, angle):
            li = bpy.data.lights.new(name, "SUN")
            li.color = colour
            li.energy = energy
            li.angle = math.radians(angle)
            ob = bpy.data.objects.new(name, li)
            self.sc.collection.objects.link(ob)
            return ob

        self.sun = sun("sun", (1.0, 0.9, 0.8), 4.0, 0.9)
        self.moon = sun("moon", (0.55, 0.65, 1.0), 0.0, 1.5)
        # camera-only discs so the sun and moon are visible but light nothing themselves
        def disc(name, colour, strength, radius):
            me = bpy.data.meshes.new(name)
            bpy.ops.object.select_all(action="DESELECT")
            import bmesh
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=radius)
            bm.to_mesh(me)
            bm.free()
            mat = bpy.data.materials.new(name)
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = colour
            em.inputs["Strength"].default_value = strength
            o = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(em.outputs[0], o.inputs["Surface"])
            me.materials.append(mat)
            ob = bpy.data.objects.new(name, me)
            self.sc.collection.objects.link(ob)
            for attr in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
                setattr(ob, attr, False)
            return ob, em

        self.sun_disc, self.sun_em = disc("sundisc", (1.0, 0.8, 0.5, 1.0), 60.0, 300.0)
        self.moon_disc, self.moon_em = disc("moondisc", (0.85, 0.9, 1.0, 1.0), 6.0, 200.0)

    @staticmethod
    def aim(light, direction):
        d = norm(direction)
        z = d
        x = norm(np.cross((0, 0, 1) if abs(z[2]) < 0.95 else (0, 1, 0), z))
        y = np.cross(z, x)
        light.rotation_euler = Matrix(np.stack([x, y, z], 1).tolist()).to_euler()

    # ------------------------------------------------------------ time of day
    def time_of_day(self, el_deg, az_deg, night, cam_pos, exposure=0.0, haze=0.0, sun_gain=1.0, moon_gain=1.0):
        """el_deg: sun elevation (negative below the horizon), night: 0..1 emission/stars factor."""
        el = math.radians(el_deg)
        az = math.radians(az_deg)
        self.sky.sun_elevation = max(el, math.radians(-16.0))
        self.sky.sun_rotation = az
        # a deeper blue by day, a thicker atmosphere towards the horizon
        dayk = float(np.clip(el_deg / 38.0, 0, 1))
        self.sky.air_density = 1.0 + 0.55 * (1 - dayk)
        self.sky.aerosol_density = 0.12 + 2.4 * (1 - dayk) ** 1.6
        d = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
        # a warm, low sun colour that whitens as it climbs
        k = float(np.clip(el_deg / 40.0, 0, 1))
        col = np.array([1.0, 0.50 + 0.42 * k, 0.24 + 0.62 * k])
        up = float(np.clip((el_deg + 3.0) / 9.0, 0, 1))
        self.aim(self.sun, d)
        self.sun.data.color = tuple(col)
        self.sun.data.energy = 4.0 * up * up * (0.55 + 0.45 * k) * sun_gain
        md = norm((-0.45, -0.5, 0.74))
        self.aim(self.moon, md)
        self.moon.data.energy = 0.75 * night * moon_gain
        cam_pos = np.asarray(cam_pos, float)
        self.sun_disc.location = tuple(cam_pos + d * 9000.0)
        self.sun_disc.hide_render = el_deg < -4
        self.sun_em.inputs["Strength"].default_value = 90.0 * up
        self.moon_disc.location = tuple(cam_pos + md * 9000.0)
        self.moon_disc.hide_render = night < 0.05
        self.moon_em.inputs["Strength"].default_value = 7.0 * night
        nsky = min(max((-el_deg - 4.0) / 14.0, 0.0), 1.0)
        self.night_sky_mix.inputs["Factor"].default_value = nsky * nsky * (3 - 2 * nsky)
        self._night = night
        self._apply()
        self.bg.inputs["Strength"].default_value = 0.62 - 0.12 * night
        self.haze.inputs["Density"].default_value = haze
        self.sc.view_settings.exposure = exposure

    def camera(self, cams, lens, focus=0.0, fstop=0.0):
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
        c.data.dof.focus_distance = max(focus, 1.0)
        c.data.dof.aperture_fstop = max(fstop, 0.1)
        self.sc.frame_set(2)

    def render(self, path):
        self.sc.render.filepath = path
        bpy.ops.render.render(write_still=True)

    def set_time(self, frame):
        self._frame = float(frame)
        self._apply()

    def _apply(self):
        col = (getattr(self, "_night", 0.0), getattr(self, "_frame", 0.0) / 1350.0, 0.0, 1.0)
        for ob in bpy.data.objects:
            if ob.type == "MESH":
                ob.color = col
