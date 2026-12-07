"""Bake the sky to out/sky.exr.   blender -b --factory-startup --python sky.py"""
import os
import sys

import numpy as np

import bpy
import gpu
from gpu_extras.batch import batch_for_shader

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from timeline import SUN_ELEVATION  # noqa: E402

W, H, BANDS = 4096, 2048, 32


def main():
    gpu.init()
    info = gpu.types.GPUShaderCreateInfo()
    iface = gpu.types.GPUStageInterfaceInfo("io")
    iface.smooth("VEC2", "uv")
    info.vertex_in(0, "VEC2", "pos")
    info.vertex_out(iface)
    info.push_constant("VEC4", "uT")
    info.fragment_out(0, "VEC4", "fragColor")
    info.vertex_source("void main(){ gl_Position = vec4(pos, 0.0, 1.0); uv = pos * 0.5 + 0.5; }")
    with open(os.path.join(HERE, "shaders", "sky.glsl")) as fh:
        info.fragment_source(fh.read())
    sh = gpu.shader.create_from_info(info)
    batch = batch_for_shader(sh, "TRIS", {"pos": [(-1, -1), (3, -1), (-1, 3)]})
    band = H // BANDS
    target = gpu.types.GPUOffScreen(W, band, format="RGBA32F")
    rows = []
    for i in range(BANDS):
        with target.bind():
            gpu.state.blend_set("NONE")
            sh.bind()
            sh.uniform_float("uT", (i / BANDS, (i + 1) / BANDS, SUN_ELEVATION, 0.0))
            batch.draw(sh)
            buf = gpu.state.active_framebuffer_get().read_color(0, 0, W, band, 4, 0, "FLOAT")
        buf.dimensions = W * band * 4
        rows.append(np.array(buf, np.float32).reshape(band, W, 4))
    img = np.concatenate(rows, 0)
    out = bpy.data.images.new("sky", W, H, alpha=True, float_buffer=True)
    out.pixels.foreach_set(img.ravel())
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    out.filepath_raw = os.path.join(HERE, "out", "sky.exr")
    out.file_format = "OPEN_EXR"
    out.save()
    print("sky ok", img[..., :3].mean(), img[..., :3].max())


main()
