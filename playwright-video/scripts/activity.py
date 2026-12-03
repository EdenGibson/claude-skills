#!/usr/bin/env python3
"""Stage 1: find where a screen recording actually changes.

Cuts are change-shaped, not action-shaped. A trace can name a span; only pixels
can prove something happened in it.

Usage: activity.py <video> <out.json> [thumbdir]
"""
import json
import subprocess
import sys

import numpy as np

SAMPLE_FPS = 25.0
GW = 160              # analysis width; height derived from source aspect
PIX_THRESH = 10       # gray levels; below this a pixel counts as unchanged
ALIVE_FRAC = 0.0004   # fraction of persistently-changed pixels to call a sample alive
PERSIST_LAG = 50      # samples (2s) a change must survive to count as content
PAD = 0.4             # seconds kept either side of a live run
MERGE_GAP = 1.0       # runs closer than this join
MIN_RUN = 0.6         # drop anything shorter
MIN_KEEP_FRAC = 0.02  # ignore bbox rows/cols with less than this share of change
MIN_PEAK = 0.0008     # a run needs one sample this lively, or it is residual jitter
NET_CHANGE = 0.0006   # the screen must differ before vs after, or nothing happened
TAIL_W = 640          # tail measured at this width, not GW; see tail_stall
TAIL_LOOKBACK = 20.0  # seconds before the last live segment to search for a change


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height",
         "-show_entries", "format=duration", "-of", "json", path],
        capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    s = j["streams"][0]
    return int(s["width"]), int(s["height"]), float(j["format"]["duration"])


def frames(path, w, h):
    gh = max(2, int(round(GW * h / w / 2)) * 2)
    cmd = ["ffmpeg", "-v", "error", "-i", path,
           "-vf", f"fps={SAMPLE_FPS},scale={GW}:{gh},format=gray",
           "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (GW * gh)
    return np.frombuffer(raw[:n * GW * gh], np.uint8).reshape(n, gh, GW), gh


def settled(a, i):
    """Median of 3 samples around i, to ignore one-frame flicker."""
    lo, hi = max(0, i - 1), min(len(a), i + 2)
    return np.median(a[lo:hi], axis=0)


def net_change(a, idx):
    """How much the screen differs once the run is over, versus before it began."""
    before = settled(a, max(0, idx[0] - 2))
    after = settled(a, min(len(a) - 1, idx[1] + 2 + PERSIST_LAG))
    return float((np.abs(after - before) > PIX_THRESH).mean())


def tail_stall(path, w, h, dur, after):
    """How long the last frames are pixel-identical, counted backwards from the end.

    The segment detector runs at GW=160, where a spinner or a caret covers well
    under a pixel. Anything it cannot see ends the last segment early, so a stall
    derived from that end is inflated by however long the animation ran. Decode
    the tail again at TAIL_W and ask the only question that needs no threshold
    tuning: which frame last differed from the one before it.

    Counts frames from the end, so no timestamp anchor is needed. Never seeks:
    `ffmpeg -ss <t> -i <file>` shifts absolute timestamps by up to a keyframe.

    Returns (seconds, clamped). Clamped means no change was found in the window,
    so the number is a lower bound rather than the answer.
    """
    start = max(0.0, min(after, dur) - TAIL_LOOKBACK)
    th = max(2, int(round(TAIL_W * h / w / 2)) * 2)
    cmd = ["ffmpeg", "-v", "error", "-i", path,
           "-vf", f"fps={SAMPLE_FPS},select='gte(t\\,{start:.3f})',"
                  f"scale={TAIL_W}:{th},format=gray",
           "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    size = TAIL_W * th
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    prev, i, last = None, -1, None
    while True:
        buf = proc.stdout.read(size)
        if len(buf) < size:
            break
        cur = np.frombuffer(buf, np.uint8).reshape(th, TAIL_W).astype(np.int16)
        i += 1
        # One pixel is enough. Under-counting change over-reports the stall,
        # which is the exact failure this function exists to stop.
        if prev is not None and int((np.abs(cur - prev) > PIX_THRESH).sum()):
            last = i
        prev = cur
    proc.stdout.close()
    proc.wait()
    if i < 1:
        return round(dur - after, 2), True
    if last is None:
        return round(i / SAMPLE_FPS, 2), True
    return round((i - last) / SAMPLE_FPS, 2), False


def analyse(path):
    W, H, DUR = probe(path)
    f, gh = frames(path, W, H)
    a_frames = f.astype(np.int16)
    a = a_frames
    prev = a[:-1]
    changed = np.abs(a[1:] - prev) > PIX_THRESH
    # A blinking cursor changes a frame and then changes it back. Ink does not.
    # Keep only pixels still different from the pre-change frame PERSIST_LAG
    # samples later, so reverting flicker scores zero however bright it is.
    later = np.empty_like(prev)
    n = len(prev)
    for i in range(n):
        later[i] = a[min(i + 1 + PERSIST_LAG, len(a) - 1)]
    mask = changed & (np.abs(later - prev) > PIX_THRESH)
    frac = mask.mean(axis=(1, 2))                 # per-sample persistent change
    alive = frac > ALIVE_FRAC
    times = (np.arange(1, len(f)) / SAMPLE_FPS)

    runs, start = [], None
    for i, a in enumerate(alive):
        if a and start is None:
            start = i
        elif not a and start is not None:
            runs.append((start, i - 1))
            start = None
    if start is not None:
        runs.append((start, len(alive) - 1))

    segs = []
    for a, b in runs:
        s = max(0.0, times[a] - PAD)
        e = min(DUR, times[b] + PAD)
        if segs and s - segs[-1]["end"] < MERGE_GAP:
            segs[-1]["end"] = e
            segs[-1]["idx"][1] = b
        else:
            segs.append({"start": s, "end": e, "idx": [a, b]})

    out = []
    for s in segs:
        if s["end"] - s["start"] < MIN_RUN:
            continue
        if float(frac[s["idx"][0]:s["idx"][1] + 1].max()) < MIN_PEAK:
            continue  # residual jitter
        if net_change(a_frames, s["idx"]) < NET_CHANGE:
            continue  # a spinner rotates forever and leaves the screen unchanged
        a, b = s["idx"]
        sub = mask[a:b + 1]
        rows = sub.sum(axis=(0, 2)).astype(float)
        cols = sub.sum(axis=(0, 1)).astype(float)
        bbox = None
        if rows.sum() > 0:
            rk = np.where(rows > rows.max() * MIN_KEEP_FRAC)[0]
            ck = np.where(cols > cols.max() * MIN_KEEP_FRAC)[0]
            sx, sy = W / GW, H / gh
            bbox = {"x": int(ck[0] * sx), "y": int(rk[0] * sy),
                    "w": int((ck[-1] - ck[0] + 1) * sx),
                    "h": int((rk[-1] - rk[0] + 1) * sy)}
        out.append({
            "start": round(float(s["start"]), 2),
            "end": round(float(s["end"]), 2),
            "activity": round(float(frac[a:b + 1].mean()), 5),
            "peak": round(float(frac[a:b + 1].max()), 5),
            "changeBox": bbox,
        })

    kept = sum(s["end"] - s["start"] for s in out)
    # Trailing stillness is not filler. A test that stops changing has often
    # stalled, and the stall is the thing the viewer came to see.
    # Two numbers, deliberately different. `seconds` accounts for footage the
    # edit removes, measured from the padded end so nothing double-counts.
    # `stall` is evidence, so it comes from pixels at TAIL_W and never from
    # this detector's own end. Deriving it here read 3.2s on plan 690 where the
    # screen was pixel-identical for 0.9s, and the clip shipped that number.
    after = out[-1]["end"] if out else 0.0
    stall, clamped = tail_stall(path, W, H, DUR, after)
    tail = {"start": round(after, 2), "seconds": round(DUR - after, 2),
            "stall": stall, "stallClamped": clamped, "stallWidth": TAIL_W,
            "frozen": bool(len(frac) and float(
                frac[int(after * SAMPLE_FPS):].max(initial=0)) < ALIVE_FRAC)}
    return {"video": path, "width": W, "height": H, "duration": round(DUR, 2),
            "liveSpan": round(kept, 2), "deadSpan": round(DUR - kept, 2),
            "sampleFps": SAMPLE_FPS, "aliveFrac": ALIVE_FRAC,
            "frac": [round(float(x), 6) for x in frac],
            "tail": tail, "segments": out}


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    d = analyse(src)
    with open(dst, "w") as fh:
        json.dump(d, fh, indent=1)
    t = d["tail"]
    print(f"{d['duration']}s -> {len(d['segments'])} live segments, "
          f"{d['liveSpan']}s live / {d['deadSpan']}s dead")
    print(f"  tail from {t['start']}s: {t['seconds']}s uncut, "
          f"{t['stall']}s pixel-identical at {t['stallWidth']}px"
          f"{' (lower bound)' if t['stallClamped'] else ''}, "
          f"frozen={t['frozen']}")
    for s in d["segments"]:
        print(f"  {s['start']:6.2f}-{s['end']:6.2f}  act={s['activity']:.4f} "
              f"peak={s['peak']:.4f} box={s['changeBox']}")
