"""Check a rendered constant-frame-rate video against a compiled frame sheet."""
import argparse
import json
import subprocess
from fractions import Fraction
from pathlib import Path


def check(sheet, video, audio):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-count_frames", "-show_streams",
        "-of", "json", str(video)])
    streams = json.loads(raw)["streams"]
    v = next(s for s in streams if s["codec_type"] == "video")
    errors = []
    for prop in ("width", "height"):
        if v[prop] != sheet[prop]:
            errors.append(prop)
    fps = sheet["fps"]
    frames = sheet["durationInFrames"]
    if Fraction(v["avg_frame_rate"]) != fps:
        errors.append("average fps")
    if int(v["nb_read_frames"]) != frames:
        errors.append("decoded frame count")
    if abs(float(v["duration"])*fps-frames) > 1:
        errors.append("video duration")
    if audio:
        a = next((s for s in streams if s["codec_type"] == "audio"), None)
        if a is None:
            errors.append("missing audio")
        else:
            if abs(float(a["duration"])-frames/fps) > max(1/fps, 0.05):
                errors.append("audio duration")
            if abs(float(a.get("start_time", 0))-float(v.get("start_time", 0))) > 1/fps:
                errors.append("audio start")
            pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(video),
                                           "-map", "0:a:0", "-ac", "1", "-ar", "8000",
                                           "-f", "s16le", "-"])
            if not pcm.strip(b"\x00"):
                errors.append("silent mono mix")
    if errors:
        raise ValueError("mismatch: " + ", ".join(errors))
    print(f"OK {v['width']}x{v['height']} | {frames} frames @ {fps} fps | audio checked={audio}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("video", type=Path)
    parser.add_argument("--audio", action="store_true")
    args = parser.parse_args()
    try:
        check(json.loads(args.sheet.read_text(encoding="utf-8")), args.video, args.audio)
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError,
            TypeError, ZeroDivisionError, StopIteration) as exc:
        parser.error(f"cannot verify video: {exc}")
