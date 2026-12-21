"""Render the complete piece, part of a shot, or a single finished frame."""

import argparse
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory

import cv2 as cv
import numpy as np

if __name__ == "__main__":
    for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[key] = "1"

cv.setNumThreads(1)
FPS = 60
FRAMES = 927
SHOTS = ((232, "burst"), (477, "prism"), (682, "phase"), (927, "echo"))


def frame(f):
    if not 0 <= f < FRAMES:
        raise ValueError("Frame must be in 0..926")
    shot = next(name for end, name in SHOTS if f < end)
    rgb = import_module(shot).render(f)
    if rgb.shape != (1080, 1920, 3) or rgb.dtype != np.uint8:
        raise ValueError(f"Invalid {shot} output at frame {f}")
    # Optical misregistration. The large offsets happen inside the shots.
    r, g, b = cv.split(rgb)
    r[:, 1:] = r[:, :-1].copy()
    b[:, :-1] = b[:, 1:].copy()
    out = cv.GaussianBlur(cv.merge([r, g, b]), (5, 5), 0.87)
    noise = np.random.default_rng(1911 + f).integers(
        -3, 4, (1080, 1920), dtype=np.int16
    )
    return cv.add(out, cv.merge([noise] * 3), dtype=cv.CV_8U)


def sequence(first, stop, jobs):
    # Limit in-flight frames: full HD RGB frames take ~6 MB each.
    if jobs == 1:
        for f in range(first, stop):
            yield frame(f)
        return
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        window = jobs * 2
        queue = [pool.submit(frame, f) for f in range(first, min(stop, first + window))]
        for f in range(first, stop):
            img = queue.pop(0).result()
            if f + window < stop:
                queue.append(pool.submit(frame, f + window))
            yield img


def movie(out, first, stop, jobs):
    with TemporaryDirectory(dir=out.parent) as tmp:
        audio = Path(tmp) / "score.wav"
        video = Path(tmp) / "take.mp4"
        subprocess.run(
            [sys.executable, str(Path(__file__).with_name("score.py")), str(audio)],
            check=True,
        )
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1920x1080",
            "-r",
            str(FPS),
            "-i",
            "pipe:0",
            "-i",
            str(audio),
            "-vf",
            "scale=out_color_matrix=bt709:flags=bicubic+accurate_rnd,format=yuv420p",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-threads",
            "6",
            "-crf",
            "16",
            "-af",
            f"atrim=start_sample={first * 800}:end_sample={stop * 800},asetpts=PTS-STARTPTS,volume=-8dB",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-movflags",
            "+faststart",
            str(video),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
            for f, picture in enumerate(sequence(first, stop, jobs), first):
                enc.stdin.write(picture)
                if f % 60 == 0:
                    print(f"{f} / {stop}", flush=True)
            enc.stdin.close()
            if enc.wait():
                raise RuntimeError("FFmpeg encode failed")
        video.replace(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path, nargs="?", default=Path("Its-Okay.mp4"))
    p.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    p.add_argument("--frame", type=int, help="Save a PNG instead of a movie")
    p.add_argument("--start", type=int, default=0, help="First frame (inclusive)")
    p.add_argument("--stop", type=int, default=FRAMES, help="Stop frame (exclusive)")
    a = p.parse_args()
    if not 0 <= a.start < a.stop <= FRAMES or a.jobs < 1:
        p.error("Invalid interval or worker count")
    ext = ".mp4" if a.frame is None else ".png"
    if a.output.suffix.lower() != ext:
        p.error(f"Expected {ext} output")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    if a.frame is None:
        movie(a.output, a.start, a.stop, a.jobs)
    elif not cv.imwrite(str(a.output), frame(a.frame)[:, :, ::-1]):
        raise OSError(a.output)


if __name__ == "__main__":
    main()
