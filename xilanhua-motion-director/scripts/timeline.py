"""Compile absolute cue times to a Remotion frame sheet and optional mono WAV."""
import argparse
import json
import math
import random
import sys
import wave
from array import array
from pathlib import Path

RATE = 48000


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def compile_plan(plan):
    fps = plan["fps"]
    require(type(fps) is int and 1 <= fps <= 240, "expected integer fps 1..240")
    for key in ("width", "height"):
        n = plan[key]
        require(type(n) is int and n > 0 and n % 2 == 0, key + " must be positive and even")
    require(type(plan["audio"]) is bool, "audio must be boolean")
    require(isinstance(plan["idea"], str) and plan["idea"].strip(), "missing idea")
    shots = plan["shots"]
    require(isinstance(shots, list) and shots, "shots must be a nonempty array")
    result = []
    ids = set()
    start = 0
    previous = 0
    for shot in shots:
        name = shot["id"]
        require(isinstance(name, str) and name.strip() and name not in ids, "missing or duplicate id")
        ids.add(name)
        end = shot["end"]
        require(type(end) in (int, float) and math.isfinite(end) and previous < end,
                name + ": invalid end time")
        stop = math.floor(end * fps + 0.5)
        require(stop > start, name + ": empty shot")
        for key in ("visual", "anchor", "exit"):
            require(isinstance(shot[key], str) and shot[key].strip(), name + ": missing " + key)
        cues = []
        for event in shot["events"]:
            hit = event["time"]
            require(type(hit) in (int, float) and math.isfinite(hit) and previous <= hit < end,
                    name + ": event outside shot")
            cue = math.floor(hit * fps + 0.5)
            require(start <= cue < stop, name + ": event rounds past cut")
            require(not cues or cue > cues[-1]["frame"], name + ": unordered or merged events")
            sound = event.get("sound", "none")
            require(sound in ("none", "chime", "thump", "brush"), name + ": unknown sound")
            require(isinstance(event["action"], str) and event["action"].strip(), name + ": missing action")
            require(plan["audio"] or sound == "none", name + ": sound in silent film")
            cues.append(dict(frame=cue, localFrame=cue-start, action=event["action"], sound=sound))
        result.append(dict(id=name, start=start, durationInFrames=stop-start,
                           end=stop, visual=shot["visual"], focus=shot["anchor"], exit=shot["exit"],
                           hits=[e["frame"] for e in cues], events=cues,
                           action=" / ".join(e["action"] for e in cues) or "保持",
                           sound=" / ".join(e["sound"] for e in cues if e["sound"] != "none")
                           or ("沿用混音" if plan["audio"] else "静音")))
        start, previous = stop, end
    sheet = dict(fps=fps, width=plan["width"], height=plan["height"],
                frames=start, idea=plan["idea"], audio=plan["audio"], durationInFrames=start, shots=result)

    if 'music' in plan:
        require(plan['audio'] and plan['music'] in ('thu-v4','custom'), 'invalid music mode')
        sheet['music'] = plan['music']
    return sheet


def write_sound(sheet, path):
    require(sheet.get("music") == "custom" and sheet["audio"],
            '--wav requires explicit music: custom and audio: true')
    require(any(e["sound"] != "none" for s in sheet["shots"] for e in s["events"]), "no point sounds")
    require(not path.exists(), "choose a new WAV path")
    fps = sheet["fps"]
    total = round(sheet["durationInFrames"] * RATE / fps)
    rng = random.Random(17)
    voices = {}
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        for event in (e for shot in sheet["shots"] for e in shot["events"]):
            offset = round(event["frame"] * RATE / fps)
            kind = event["sound"]
            if kind == "none":
                continue
            # Accumulate short voices only, even for long timelines.
            size = min(total-offset, RATE)
            for i in range(size):
                t = i / RATE
                if kind == "chime":
                    v = (math.sin(math.tau*1175*t) + 0.32*math.sin(math.tau*2637*t))*math.exp(-7*t)
                elif kind == "thump":
                    v = math.sin(math.tau*(62*t + 2.5*(1-math.exp(-50*t))))*math.exp(-15*t)
                else:
                    v = rng.uniform(-1, 1)*math.exp(-25*t)*0.55
                envelope = min(1, i/64, (size-1-i)/480)
                voices[offset+i] = voices.get(offset+i, 0) + v*envelope
        for begin in range(0, total, RATE):
            pcm = array("h", (round(27000*math.tanh(0.52*voices.pop(i, 0)))
                              for i in range(begin, min(total, begin+RATE))))
            if sys.byteorder != "little":
                pcm.byteswap()
            out.writeframesraw(pcm.tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--wav", type=Path)
    args = parser.parse_args()
    try:
        sheet = compile_plan(json.loads(args.plan.read_text(encoding="utf-8")))
        if args.wav:
            write_sound(sheet, args.wav)
        print(json.dumps(sheet, indent=2, ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
        parser.error(str(exc))
