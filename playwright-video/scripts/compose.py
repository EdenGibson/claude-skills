#!/usr/bin/env python3
"""Stage 2b: turn chosen segments into a timeline that wastes no second.

Two rules drive everything here.

A kept segment is not uniformly interesting. Mean activity over a 10s window
hides 2s of frozen screen inside it, so every segment is re-cut against the
per-sample signal and paced per micro-span.

Every removed second is declared. A cut card states the true duration, and a
frozen tail becomes a held frame rather than a deletion, because a run that
stops changing has usually stalled.

Usage: compose.py <act.json> <choice.json> <out edl.json>
"""
import json
import sys

# Paced for ONE viewing. A shorter clip is not a better one: if the viewer has
# to scrub back, the edit failed. Every number here trades runtime for the
# chance to take something in first time.
CARD = 1.10           # seconds per cut card — long enough to read cold
BEAT = 1.00           # still frame opening each chapter, to read the caption
MIN_CHAPTER = 3.20    # least screen time a chapter may get, beats included
MIN_CARD_CUT = 0.5    # anything actually removed is carded, however small
MIN_SPAN = 0.5        # never emit a clip shorter than this
MIN_SHOWN = 2.2       # a clip must be on screen this long to be readable
JOIN_GAP = 2.5        # a gap under this is kept and compressed, not cut
TARGET_ACT = 0.0008   # activity a 1x span is expected to carry (per frame)
MAX_SPEED = 2.0
STALL_SHOWN = 0.55    # how long a compressed stall stays on screen
MAX_STALL_SPEED = 4.0
# A speed that changes every 0.3s tells the viewer nothing. Snap to a ladder so
# neighbouring spans collapse into one honest label.
LADDER = [1.0, 1.25, 1.5, 2.0, 3.0, 4.0]


def snap(v):
    return min(LADDER, key=lambda x: abs(x - v))
MIN_STILL = 0.40      # a stall must last this long before it is compressed
MIN_ITEM = 0.30       # no clip shorter than this survives on its own
HOLD = 4.5            # seconds to hold a frozen tail frame
ZOOM_PAD = 0.10


def micro_spans(frac, fps, lo, hi, alive):
    """Split [lo,hi] into live sub-spans, dropping internal frozen stretches."""
    i0, i1 = int(lo * fps), min(len(frac) - 1, int(hi * fps))
    # Inside a kept segment the bar is higher. A spinner clears the global
    # threshold forever without ever advancing the story.
    inner = alive * 2.5
    runs, start = [], None
    for i in range(i0, i1 + 1):
        if frac[i] > inner:
            if start is None:
                start = i
        elif start is not None:
            runs.append([start, i - 1])
            start = None
    if start is not None:
        runs.append([start, i1])
    if not runs:
        return [[lo, hi, sum(frac[i0:i1 + 1]) / max(1, i1 - i0 + 1)]]

    spans = []
    for a, b in runs:
        s, e = max(lo, a / fps - 0.2), min(hi, b / fps + 0.2)
        if spans and s - spans[-1][1] < JOIN_GAP:
            spans[-1][1] = e
            spans[-1][2] = max(spans[-1][2], b)
        else:
            spans.append([s, e, b])
    spans[-1][1] = hi   # never trim the end; the settling state is the payoff
    out = []
    for s, e, _ in spans:
        if e - s < MIN_SPAN:
            e = min(hi, s + MIN_SPAN)
        a_i, b_i = int(s * fps), max(int(s * fps) + 1, int(e * fps))
        act = sum(frac[a_i:b_i]) / max(1, b_i - a_i)
        out.append([round(s, 2), round(e, 2), act])
    return out


def sub_spans(frac, fps, lo, hi, thresh):
    """Split a clip into moving and still stretches. Nothing is removed here;
    still stretches are played faster, so the timeline stays whole.

    A still stretch must be continuously quiet for MIN_STILL. Ink arrives as
    isolated frames with quiet between them, and a looser rule would swallow
    the strokes into one fast blur.
    """
    i0 = int(round(lo * fps))
    i1 = max(i0 + 1, min(len(frac), int(round(hi * fps))))
    quiet = [frac[i] <= thresh for i in range(i0, i1)]
    need = max(1, int(MIN_STILL * fps))

    still = [False] * len(quiet)
    run = 0
    for i, q in enumerate(quiet + [False]):
        if q:
            run += 1
        else:
            if run >= need:
                for j in range(i - run, i):
                    still[j] = True
            run = 0

    out, start = [], 0
    for i in range(1, len(still) + 1):
        if i == len(still) or still[i] != still[start]:
            a = lo + start / fps
            b = hi if i == len(still) else lo + i / fps
            out.append((round(a, 2), round(b, 2), still[start]))
            start = i
    return out or [(lo, hi, False)]


def speed_for(act):
    if act <= 0:
        return MAX_SPEED
    return round(min(MAX_SPEED, max(1.0, (TARGET_ACT / act) ** 0.5)), 2)


def build(act, choice):
    fps, frac, alive = act["sampleFps"], act["frac"], act["aliveFrac"]
    W, H, DUR = act["width"], act["height"], act["duration"]
    timeline, prev_end, removed_declared = [], 0.0, 0.0

    pending = [0.0]

    def announce(at, secs, why=""):
        """No cut is silent, but a cut is not worth a screen of its own.

        The removed seconds ride as a small badge on the next thing shown.
        """
        nonlocal removed_declared
        if secs < MIN_CARD_CUT:
            return          # gaps this small are kept in the cut, never dropped
        pending[0] += secs
        removed_declared += secs

    def add(item):
        if pending[0]:
            item["skip"] = round(pending[0], 1)
            pending[0] = 0.0
        timeline.append(item)

    for ci, c in enumerate(choice["segments"]):
        box = act["segments"][c["seg"]]["changeBox"]
        crop = None
        if c.get("zoom") and box:
            px, py = box["w"] * ZOOM_PAD, box["h"] * ZOOM_PAD
            x, y = max(0, box["x"] - px), max(0, box["y"] - py)
            w = min(W - x, box["w"] + 2 * px)
            # Content clipped by the app viewport cannot be recovered, but a
            # crop must not clip further. Run to the frame edge when close.
            if x + w > W * 0.75:
                w = W - x
            crop = {"x": int(x), "y": int(y), "w": int(w),
                    "h": int(min(H - y, box["h"] + 2 * py))}

        spans = micro_spans(frac, fps, c["start"], c["end"], alive)
        announce(spans[0][0], spans[0][0] - prev_end)
        # Open every chapter on a still frame. A caption that arrives at the
        # same moment as the motion it describes gets read after the motion is
        # over. This is a held frame, not a padded clip: it is labelled still,
        # so nothing on screen claims movement that is not there.
        add({"type": "beat", "at": spans[0][0], "dur": BEAT,
                         "caption": c["caption"], "chapter": ci, "crop": crop})
        cursor = spans[0][0]
        for s, e, a in spans:
            announce(s, s - cursor, ", nothing moves")
            # Cap speed so the clip stays on screen long enough to read. A
            # padded clip would freeze while the badge still claimed motion.
            base = min(speed_for(a), max(1.0, (e - s) / MIN_SHOWN))
            base = round(max(1.0, base), 2)
            for ss, se, still in sub_spans(frac, fps, s, e, alive * 2.5):
                if still:
                    # Compress a stall in proportion to its length, so a long
                    # one costs no more screen time than a short one.
                    sp = snap(min(MAX_STALL_SPEED,
                                  max(2.0, (se - ss) / STALL_SHOWN)))
                else:
                    sp = snap(base)
                item = {"type": "clip", "start": ss, "end": se, "speed": sp,
                        "caption": c["caption"], "chapter": ci, "crop": crop}
                if crop and crop["x"] + crop["w"] >= W:
                    item["sub"] = "right-hand columns are clipped in the recording"
                add(item)
            cursor = e

        # A brief chapter can still be the pivotal one. Give it a floor of
        # screen time, paid as a still closing frame rather than by slowing the
        # clip below its true rate or padding it.
        shown = BEAT + sum((i["end"] - i["start"]) / i["speed"]
                           for i in timeline
                           if i["type"] == "clip" and i.get("chapter") == ci)
        if shown < MIN_CHAPTER:
            add({"type": "beat", "at": max(0.0, spans[-1][1] - 0.1),
                             "dur": round(MIN_CHAPTER - shown, 2),
                             "caption": c["caption"], "chapter": ci,
                             "crop": crop})
        prev_end = c["end"]

    tail = act.get("tail", {})
    if tail.get("frozen") and tail.get("seconds", 0) >= 2.0:
        announce(tail["start"], tail["start"] - prev_end)
        at = max(0.0, DUR - 0.2)
        # The badge reads "skipped", so the number is a cut count: source
        # seconds between the last frame the edit shows and the held frame.
        # Read it off the timeline, never off tail["stall"]. A stall and a cut
        # are different quantities, and one number under two labels is how a
        # wrong figure reaches the screen twice.
        last_shown = max((i["end"] if i["type"] == "clip" else i["at"]
                          for i in timeline), default=at)
        stall = tail.get("stall", tail["seconds"])
        add({
            "type": "hold", "at": at, "dur": HOLD,
            "skipped": round(max(0.0, at - last_shown), 1),
            "crop": choice.get("holdCrop"),
            "caption": choice.get("verdict",
                f"screen frozen for the last {stall:.1f}s"),
            "sub": choice.get("verdictSub", "").replace(
                "{stall}", f"{stall:.1f}") or (
                f"nothing changes for the last {stall:.1f}s")})
        removed_declared += tail["seconds"]
    elif DUR - prev_end >= MIN_CARD_CUT and timeline:
        # Nothing follows the last cut, so the badge rides the last item shown.
        timeline[-1]["skipEnd"] = round(DUR - prev_end, 1)
        removed_declared += DUR - prev_end

    # A sliver of a clip is a flicker, not information. Fold it backwards.
    folded = []
    for it in timeline:
        if (it["type"] == "clip" and folded and folded[-1]["type"] == "clip"
                and not it.get("skip") and it["end"] - it["start"] < MIN_ITEM
                and abs(folded[-1]["end"] - it["start"]) < 1e-6):
            folded[-1]["end"] = it["end"]
        else:
            folded.append(it)
    timeline = folded

    # Adjacent clips that play the same way are one clip.
    merged = []
    for it in timeline:
        p = merged[-1] if merged else None
        if (p and p["type"] == "clip" and it["type"] == "clip"
                and abs(p["end"] - it["start"]) < 1e-6
                and p["speed"] == it["speed"] and p["chapter"] == it["chapter"]
                and not it.get("skip")):
            p["end"] = it["end"]
        else:
            merged.append(it)
    timeline = merged

    kept = sum(i["end"] - i["start"] for i in timeline if i["type"] == "clip")
    return {"width": W, "height": H, "sourceDuration": DUR,
            "sourceKept": round(kept, 2),
            "removedDeclared": round(removed_declared, 2),
            "removedSilent": round(DUR - kept - removed_declared, 2),
            "timeline": timeline}


if __name__ == "__main__":
    act = json.load(open(sys.argv[1]))
    choice = json.load(open(sys.argv[2]))
    edl = build(act, choice)
    json.dump(edl, open(sys.argv[3], "w"), indent=1)
    print(f"kept {edl['sourceKept']}s of {edl['sourceDuration']}s | "
          f"declared {edl['removedDeclared']}s | silent {edl['removedSilent']}s")
    for i in edl["timeline"]:
        if i["type"] == "clip":
            print(f"  clip {i['start']:6.2f}-{i['end']:6.2f} {i['speed']}x"
                  f"{' zoom' if i['crop'] else ''}  {i['caption']}")
        else:
            print(f"  {i['type']:4} {i.get('text') or i.get('caption')}")
