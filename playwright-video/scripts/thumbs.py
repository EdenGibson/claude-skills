#!/usr/bin/env python3
"""Extract thumbnails so a model can caption from pixels, not from assumption.

  thumbs.py candidates <act.json> <outdir>   # 4 per candidate segment -> sN_K.jpg
  thumbs.py clips <edl.json> <video> <outdir>  # 3 per final clip     -> cN_K.jpg
"""
import json
import subprocess
import sys


def grab(video, t, path, width=560):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", video,
                    "-frames:v", "1", "-vf", f"scale={width}:-1", path], check=True)


def main():
    mode = sys.argv[1]
    if mode == "candidates":
        act = json.load(open(sys.argv[2]))
        out, video = sys.argv[3], act["video"]
        for i, s in enumerate(act["segments"]):
            span = s["end"] - s["start"]
            for k in range(4):
                t = s["start"] + span * k / 3
                grab(video, min(max(t, s["start"] + 0.05), s["end"] - 0.05),
                     f"{out}/s{i}_{k}.jpg")
            print(f"s{i} {s['start']}-{s['end']}s act={s['activity']} "
                  f"peak={s['peak']} box={s['changeBox']}")
    else:
        edl = json.load(open(sys.argv[2]))
        video, out = sys.argv[3], sys.argv[4]
        clips = [i for i in edl["timeline"] if i["type"] == "clip"]
        for n, c in enumerate(clips):
            span = c["end"] - c["start"]
            for k in range(3):
                t = c["start"] + span * k / 2
                grab(video, min(max(t, c["start"] + 0.03), c["end"] - 0.03),
                     f"{out}/c{n}_{k}.jpg")
            print(f"c{n} {c['start']}-{c['end']}s speed={c['speed']} "
                  f"chapter={c['chapter']}")


if __name__ == "__main__":
    main()
