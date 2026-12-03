#!/usr/bin/env python3
"""Stage 3: render a timeline to mp4. One ffmpeg pass.

A cut never takes a screen of its own. The removed seconds ride as a small
amber badge in the caption bar of the shot that follows the cut.

Usage: render.py <video> <edl.json> <out.mp4>
"""
import json
import subprocess
import sys

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONTR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FPS = 25
MIN_SHOWN = 1.2   # seconds a clip must be on screen to be readable
MIN_ZOOM_SHOWN = 2.5  # a zoom exists to be read; give it time
BAR = 96          # caption bar height, below the frame — never over content


def esc(t):
    return (t.replace("\\", "\\\\").replace(":", "\\:")
             .replace("'", "’").replace("%", "\\%"))


def bar(H, text, right="", sub="", accent="white", skip=0.0, skip_end=0.0):
    """Pad a strip ABOVE the frame and write into it.

    Above, not below. A player's own controls sit along the bottom edge, so a
    caption there is covered exactly when the viewer pauses to read it. The top
    edge is the only strip nothing else claims.
    """
    f = [f"pad=iw:{H + BAR}:0:{BAR}:color=0x0d0d0f",
         f"drawtext=fontfile={FONT}:text='{esc(text)}':x=28"
         f":y={22 if sub else 32}:fontsize=30:fontcolor={accent}"]
    if sub:
        f.append(f"drawtext=fontfile={FONTR}:text='{esc(sub)}':x=28"
                 f":y=58:fontsize=22:fontcolor=0x9a9aa2")
    if right:
        f.append(f"drawtext=fontfile={FONT}:text='{esc(right)}':x=w-text_w-28"
                 f":y={22 if (skip or skip_end) else 34}:fontsize=24"
                 f":fontcolor=0x9ecbff")
    # A cut is disclosed, not dramatised. One small badge, no screen of its own.
    marks = []
    if skip:
        marks.append(f"\u00bb {skip:.1f}s cut")
    if skip_end:
        marks.append(f"\u00bb {skip_end:.1f}s cut to end")
    if marks:
        f.append(f"drawtext=fontfile={FONTR}:text='{esc(' · '.join(marks))}'"
                 f":x=w-text_w-28:y=58:fontsize=20:fontcolor=0xffd166")
    return f


def fit_crop(crop, W, H):
    """Grow a crop rect to the frame aspect so the zoom fills, then clamp."""
    cw, ch = float(crop["w"]), float(crop["h"])
    ccx, ccy = crop["x"] + cw / 2, crop["y"] + ch / 2
    if cw / ch > W / H:
        ch = cw * H / W
    else:
        cw = ch * W / H
    cw, ch = min(cw, W), min(ch, H)
    cx = max(0, min(W - cw, ccx - cw / 2))
    cy = max(0, min(H - ch, ccy - ch / 2))
    return int(cw), int(ch), int(cx), int(cy)


def build(video, edl, out):
    W, H = edl["width"], edl["height"]
    parts, labels = [], []

    for n, item in enumerate(edl["timeline"]):
        lab = f"v{n}"
        if item["type"] == "clip":
            ch = [f"trim=start={item['start']}:end={item['end']}",
                  "setpts=PTS-STARTPTS"]
            if item["crop"]:
                cw, chh, cx, cy = fit_crop(item["crop"], W, H)
                ch += [f"crop={cw}:{chh}:{cx}:{cy}", f"scale={W}:{H}"]
            ch += [f"setpts=PTS/{item['speed']}", f"fps={FPS}"]
            # Never pad a clip. A padded clip freezes while its badge still
            # claims motion, which is the one lie the viewer cannot detect.
            ch += bar(H, item["caption"],
                      f"{item['speed']:g}x" + (" · zoom" if item["crop"] else ""),
                      item.get("sub", ""),
                      skip=item.get("skip", 0), skip_end=item.get("skipEnd", 0))
            parts.append(f"[0:v]{','.join(ch + ['format=yuv420p', 'setsar=1'])}[{lab}];")

        elif item["type"] in ("card", "dip"):
            ch = [f"trim=start={item['at']}:end={item['at'] + 0.04}",
                  "setpts=PTS-STARTPTS", f"fps={FPS}",
                  f"tpad=stop_mode=clone:stop_duration={item['dur']}",
                  "eq=brightness=-0.42:saturation=0.15", "boxblur=6:1"]
            if item["type"] == "card":
                ch.append(f"drawtext=fontfile={FONT}:text='{esc(item['text'])}'"
                          f":x=(w-text_w)/2:y=(h-text_h)/2:fontsize=42"
                          f":fontcolor=white")
            ch += bar(H, item.get("text", "cut"), "cut")
            parts.append(f"[0:v]{','.join(ch + ['format=yuv420p', 'setsar=1'])}[{lab}];")

        elif item["type"] == "beat":
            # A still opening frame, so the caption can be read before motion
            # starts. Marked `still` — never a speed, because nothing moves.
            ch = [f"trim=start={item['at']}:end={item['at'] + 0.04}",
                  "setpts=PTS-STARTPTS"]
            if item.get("crop"):
                cw, chh, cx, cy = fit_crop(item["crop"], W, H)
                ch += [f"crop={cw}:{chh}:{cx}:{cy}", f"scale={W}:{H}"]
            ch += [f"fps={FPS}",
                   f"tpad=stop_mode=clone:stop_duration={item['dur']}"]
            ch += bar(H, item["caption"],
                      "still" + (" · zoom" if item.get("crop") else ""),
                      skip=item.get("skip", 0),
                      skip_end=item.get("skipEnd", 0))
            parts.append(f"[0:v]{','.join(ch + ['format=yuv420p', 'setsar=1'])}[{lab}];")

        else:  # hold — a frozen tail, shown rather than deleted
            ch = [f"trim=start={item['at']}:end={item['at'] + 0.04}",
                  "setpts=PTS-STARTPTS"]
            if item.get("crop"):
                cw, chh, cx, cy = fit_crop(item["crop"], W, H)
                ch += [f"crop={cw}:{chh}:{cx}:{cy}", f"scale={W}:{H}"]
            ch += [f"fps={FPS}",
                  f"tpad=stop_mode=clone:stop_duration={item['dur']}",
                  "eq=brightness=-0.10"]
            ch += bar(H, item["caption"],
                      f"frozen · {item.get('skipped', 0):.1f}s skipped"
                      + (" · zoom" if item.get("crop") else ""),
                      item.get("sub", ""), accent="0xffd166",
                      skip=item.get("skip", 0),
                      skip_end=item.get("skipEnd", 0))
            parts.append(f"[0:v]{','.join(ch + ['format=yuv420p', 'setsar=1'])}[{lab}];")

        labels.append(f"[{lab}]")

    filt = "".join(parts) + "".join(labels) + f"concat=n={len(labels)}:v=1:a=0[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video,
                    "-filter_complex", filt, "-map", "[out]",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                   check=True)
    dur = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", out], capture_output=True, text=True).stdout.strip()
    return float(dur)


if __name__ == "__main__":
    video, edl_path, out = sys.argv[1:4]
    d = build(video, json.load(open(edl_path)), out)
    print(f"wrote {out}  {d:.1f}s")
