#!/usr/bin/env python3
"""Build the chapter player and publish it.

  publish.py <edl.json> <act.json> <outdir> [slug]
"""
import json
import subprocess
import sys

# The whole player fits one screen. A recording is often taller than it is
# wide, so sizing the video by width pushes its own controls below the fold.
# Height is the binding constraint: cap it to the viewport and let width follow.
CSS = """:root{color-scheme:dark;--pad:20px;--vh:100dvh}
@supports not (height:100dvh){:root{--vh:100vh}}
html,body{height:var(--vh)}
body{margin:0;background:#0d0d0f;color:#e7e7ea;font:15px/1.5 system-ui,sans-serif;
display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:20px;padding:var(--pad);
box-sizing:border-box;overflow:hidden}
.stage{min-width:0;display:flex;align-items:center;justify-content:center}
.side{min-height:0;display:flex;flex-direction:column}
/* Sized against the viewport, never against the parent. A percentage height
   here is circular: the grid row sizes to the video, then the video sizes to
   the row, and the overflow it was meant to prevent survives. */
video{max-width:100%;max-height:calc(var(--vh) - var(--pad)*2);
width:auto;height:auto;border-radius:10px;background:#000;display:block}
@media (max-width:900px){
body{grid-template-columns:1fr;grid-template-rows:auto minmax(0,1fr);
overflow:hidden}
video{max-height:calc(var(--vh) - var(--pad)*2 - 190px)}}
h1{font-size:15px;margin:0 0 4px;font-weight:600}
p.meta{margin:0 0 14px;color:#8b8b93;font-size:13px}
ul{list-style:none;margin:0;padding:0;overflow-y:auto;min-height:0;flex:1;
scrollbar-width:thin}
li button{width:100%;text-align:left;background:none;border:0;color:inherit;
cursor:pointer;padding:9px 10px;border-radius:8px;display:grid;
grid-template-columns:52px 1fr;gap:2px 10px;font:inherit}
li button:hover,li button:focus-visible{background:#1c1c21;outline:none}
li button[aria-current=true]{background:#23232a}
.t{color:#9ecbff;font-variant-numeric:tabular-nums;font-size:13px}
.c{font-size:13px}
.m{grid-column:2;color:#7a7a82;font-size:11px;text-transform:uppercase;
letter-spacing:.04em}"""

JS = """const v=document.getElementById('v'),bs=[...document.querySelectorAll('button')];
// A seek never changes whether the video is playing. Jumping to a chapter to
// study a frame must not start playback and carry you off it.
// A seek before metadata arrives is discarded without an error, so a chapter
// clicked during load would do nothing. Hold it until the duration is known.
const seek=t=>{const go=()=>{v.currentTime=t;};
 if(v.readyState>0)go(); else v.addEventListener('loadedmetadata',go,{once:true});};
bs.forEach(b=>b.onclick=()=>seek(+b.dataset.t));
addEventListener('keydown',e=>{
 if(e.key===' '){e.preventDefault();v.paused?v.play():v.pause();return;}
 if(e.key==='ArrowLeft'){e.preventDefault();seek(Math.max(0,v.currentTime-2));}
 if(e.key==='ArrowRight'){e.preventDefault();
  seek(Math.min(v.duration||1e9,v.currentTime+2));}});
let last=null;
// Also on 'seeked': while paused, a jump must still move the highlight.
v.addEventListener('seeked',()=>v.ontimeupdate());
v.ontimeupdate=()=>{let cur=null;
 bs.forEach(b=>{if(v.currentTime>=+b.dataset.t)cur=b;});
 bs.forEach(b=>b.setAttribute('aria-current',b===cur));
 // The list scrolls on its own now, so the current chapter can sit off-screen.
 if(cur&&cur!==last){last=cur;cur.scrollIntoView({block:'nearest'});}};
v.ontimeupdate();"""


def chapters(edl):
    t, out, last = 0.0, [], None
    for it in edl["timeline"]:
        if it["type"] == "clip":
            if it["caption"] != last:
                out.append((t, it["caption"], f"{it['speed']:g}x"))
                last = it["caption"]
            t += (it["end"] - it["start"]) / it["speed"]
        elif it["type"] == "beat":
            # The beat opens a chapter, so the chapter link points at it — a
            # link that landed after the beat would skip the caption.
            if it["caption"] != last:      # a closing beat is not a new chapter
                out.append((t, it["caption"], "still"))
                last = it["caption"]
            t += it["dur"]
        elif it["type"] == "card":
            out.append((t, it["text"], "cut"))
            last = None
            t += it["dur"]
        else:
            out.append((t, it["caption"], "frozen"))
            last = None
            t += it["dur"]
    return out, t


def main():
    edl = json.load(open(sys.argv[1]))
    act = json.load(open(sys.argv[2]))
    out = sys.argv[3]
    slug = sys.argv[4] if len(sys.argv) > 4 else "pwvid"
    chaps, total = chapters(edl)
    name = act["video"].split("/")[-1]
    rows = "\n".join(
        f'<li><button data-t="{c[0]:.2f}"><span class=t>{int(c[0]//60)}:'
        f'{c[0]%60:04.1f}</span><span class=c>{c[1]}</span>'
        f'<span class=m>{c[2]}</span></button></li>' for c in chaps)
    src = act["duration"]
    # The EDL total is what the timeline asked for. The render is what a viewer
    # actually gets, and the two differ by a frame or so per item. Quote the
    # file, never the intent: a burned-in number the clip disproves is the one
    # defect this whole pipeline exists to avoid.
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", f"{out}/demo.mp4"],
        capture_output=True, text=True).stdout.strip()
    shown = float(probe) if probe else total
    # Each rendered item overshoots its nominal length by up to a frame, so the
    # marks drift later and later against the EDL clock. A mark that lands
    # before its own chapter shows the previous caption over the previous
    # picture, which is the one thing a chapter list must never do. Rescale to
    # the real file, then push a frame past the boundary so a seek lands inside.
    if total > 0:
        k = shown / total
        chaps = [(round(c[0] * k + (0.04 if c[0] > 0 else 0.0), 2), c[1], c[2])
                 for c in chaps]
        rows = "\n".join(
            f'<li><button data-t="{c[0]:.2f}"><span class=t>{int(c[0]//60)}:'
            f'{c[0]%60:04.1f}</span><span class=c>{c[1]}</span>'
            f'<span class=m>{c[2]}</span></button></li>' for c in chaps)
    html = f"""<!doctype html><meta charset=utf-8>
<title>{name} — edited</title><style>{CSS}</style>
<div class=stage><video id=v src="demo.mp4" controls autoplay muted playsinline></video></div>
<div class=side><h1>{name}</h1><p class=meta>{src:.1f}s &rarr; {shown:.1f}s &middot;
{src - edl['sourceKept']:.1f}s of source cut, {edl['removedSilent']:.1f}s of it without a badge
&middot; {len(chaps)} chapters</p><ul>{rows}</ul></div>
<script>{JS}</script>"""
    open(f"{out}/player.html", "w").write(html)
    url = subprocess.run(["preview", out, slug], capture_output=True,
                         text=True).stdout.strip()
    print(f"{len(chaps)} chapters, {total:.1f}s")
    print(url.splitlines()[-1] + "player.html" if url else f"{out}/player.html")


if __name__ == "__main__":
    main()
