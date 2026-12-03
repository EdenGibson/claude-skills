---
name: playwright-video
description: Turn a raw Playwright test recording into a short, captioned, watchable clip published as a chapter player. Use when Eden wants to watch what a browser test did — "show me that test video", "what happened in this run", "edit that recording", "why did this test fail", or any time a test-results video.webm needs reviewing. Also use for any screen recording that needs dead air removed and captions added.
---

# playwright-video

A raw Playwright recording is mostly dead air. This turns one into a short clip
where every second carries information, every removal is declared on screen, and
the last frame states what went wrong.

Scripts live in `scripts/` next to this file. Work in a scratch dir, e.g.
`/tmp/pwvid-<name>/`.

## The rule that matters

**Absence of change is a finding, not filler.** A test that stops changing has
usually stalled, and the stall is what the viewer came to see. Never delete a
frozen tail. The pipeline holds it and captions it.

**Paced for one viewing.** A shorter clip is not a better one. If the viewer has
to scrub back, the edit failed. Speed caps out at 2x on live footage and 4x on a
compressed stall, every chapter opens on a still frame so the caption can be read
before the motion it describes, and every chapter gets a floor of screen time
however brief its footage. The brief chapter is often the pivotal one.

Three more, learned by failing review:

- **Cuts are change-shaped, not action-shaped.** A 7s action can be 7s of frozen
  screen. Pixels decide what is kept; a trace only supplies names.
- **Never pad a clip to make it readable.** A padded clip freezes while its speed
  badge still claims motion. That is the one lie a viewer cannot detect. Slow the
  clip or leave it short.
- **A caption must be true for its whole span**, judged only from frames inside
  that span. Never name an event the video does not show.

## Steps

### 1. Find the recording

Newest `test-results/**/video.webm` unless Eden names one.

### 2. Analyse change

```bash
python3 scripts/activity.py <video> act.json
```

Samples at 25fps and reports candidate live segments, a change bounding box per
segment, and whether the tail is frozen. Two filters matter: a change must
**persist** (a blinking cursor reverts, ink does not), and a run must leave the
screen **actually different** before versus after (a spinner rotates forever and
changes nothing).

### 3. Choose what matters

```bash
python3 scripts/thumbs.py candidates act.json .
```

Read every `sN_K.jpg`. Then write `choice.json`:

```json
{"segments":[{"seg":3,"start":44.0,"end":50.6,"zoom":false,"caption":"..."}],
 "verdict":"third line x = 3 never enters the candidate list",
 "verdictSub":"stuck at 2 selected / 0 rejected for {stall}s",
 "holdCrop":{"x":400,"y":700,"w":880,"h":300}}
```

- **Drop every loading splash, spinner and startup segment.** Nobody debugs a
  compile step.
- `{stall}` in `verdictSub` is substituted with `tail.stall`, the seconds of
  pixel-identical tail measured at 640px by `activity.py`. **Never write that
  number yourself** — a wrong number on the one quantitative claim discredits the
  whole clip. Leave `{stall}` out unless a freeze is the finding; hold duration
  is not evidence for a defect about anything else.
- **The hold badge is a different number, on purpose.** `frozen · N.Ns skipped`
  counts source seconds the edit cut between the last frame shown and the held
  frame. A stall and a cut are different quantities, so expect them to differ.
  Before 2026-09-16 both came from one derived figure and plan 690 shipped 3.2s
  where the screen was pixel-identical for 0.9s.
- `holdCrop` frames the evidence in the final held frame. Include enough context
  that captions stay verifiable; a crop that cuts `2x = 6` down to `x = 6` is
  worse than no crop.

To write `verdict`, dispatch a subagent over the late frames asking what should
have happened and did not. Use a strong model — it is the single most important
line in the video.

### 4. Compose and render

```bash
python3 scripts/compose.py act.json choice.json edl.json
python3 scripts/render.py <video> edl.json demo.mp4
```

`compose.py` re-cuts each chosen segment against the per-frame signal, compresses
internal stalls instead of deleting them, paces each span by how much it changes,
and badges every real removal. A cut gets a small amber badge in the caption bar of the next shot, never a screen of its own. It also emits `beat` items — still frames opening
and, where a chapter is short, closing it. A beat is labelled `still`, so unlike a
padded clip it never claims motion that is not there.

Pacing lives in the constants at the top of `compose.py`. To make an edit slower,
lower `MAX_SPEED` and `MAX_STALL_SPEED` and raise `MIN_SHOWN`, `BEAT`,
`MIN_CHAPTER` and `HOLD`. Never reach for clip padding. Check its output line reads `silent 0.0s`. Anything
else means a cut is hidden from the viewer.

`render.py` does one ffmpeg pass. Captions and the speed badge sit in a bar
**above** the frame. Above, not below: a player draws its own controls along the
bottom edge, so a caption there is covered exactly when the viewer pauses to read
it. The top edge is the only strip nothing else claims.

### 5. Caption each clip

```bash
python3 scripts/thumbs.py clips edl.json <video> .
```

Read every `cN_K.jpg`. Caption per chapter when a chapter is one continuous
source span; caption per clip when it is not. Under 58 characters, lowercase,
present tense, describing the change from first frame to last. Write them into
`edl.json` and re-render.

### 6. Publish

```bash
python3 scripts/publish.py edl.json act.json <dir> <slug>
```

Prints the URL. Give Eden that link.

## Check before handing over

Measure, do not assume:

- Continuous stalls of 0.5s or more. Only the final hold should qualify.
- Raw static-frame percentage is a **bad** metric — a sparsely painting app can
  sit near 83% static at 25fps with nothing wrong. Judge stalls in output time.
- Every burned-in number against what you measure.
- **Configure your checker differently from the thing it checks.** Match the
  scale or the threshold and it inherits the same blind spot, then agrees. A
  320x180 check of plan 690's 160px-derived 3.2s returned 3.08s and read as
  confirmation; at 640px the answer was 0.92s. Never seek with `-ss` for a timing
  claim either, since `ffmpeg -ss <t> -i <file>` shifts absolute timestamps.

For anything you will hand over, have a subagent with **no context** review the
output against the source and default to FAIL. Cheap, and it catches the defects
listed above every time.

## Cost

Measured on a 78s 1280x1000 recording: analysis 4.7s, render 3s, whole pipeline
about a minute including model calls. Output 10.3s.
