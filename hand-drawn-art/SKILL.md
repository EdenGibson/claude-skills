---
name: hand-drawn-art
description: Use when a Derive screen needs a drawing, illustration, sketch, scene, loader, emblem or picture, such as an empty state, error page, onboarding step, paywall or auth page, or when Eden says a drawing looks off, too clean, too rough, clip-art, "powerpoint shapes", amateurish or too busy. Also use before replacing a Phosphor glyph with art.
---

# Hand-drawn art in Derive

Every Derive drawing tells one small story. The student's rough pencil sets the scene. One mark lands last and carries the point: Derive's sage, or the tutor's red `err` in an error drawing. `CrashRestartArt` fades a `fill-tint` wash under its sage afterwards. `RouteErrorArt` draws its retry arrow after the `err` underline. A no-page state may stay all pencil, as `PaneNoPageArt` does. Any other drawing with the point in pencil is wrong.

## Where each kind of drawing lives

A new drawing joins its host's family and uses that family's engine.

| Family | Files | Use it for |
|---|---|---|
| State drawings | `components/ui/sketch/Sketch.tsx`, `art/*`, `lib/sketch/strokeTiming.ts` | Any new empty, no-match, error or not-found state. The default |
| Loaders | `components/ui/loading-scenes/*` | A wait with a known shape. One scene per loader. Reduced motion holds one chosen readable frame, such as the page written and ticked |
| Auth scenes | `components/auth/AuthHandoffScene.tsx`, `SignInNotesPanel.tsx` | The canonical idiom: rough ink on the dot grid, one sage mark landing last. Read before any new scene |
| Handwriting scene | `components/sidebar/PracticePaperScene.tsx` | Anything that writes words. Read its header comment first |
| Onboarding art | `components/onboarding/personalized/artwork/*`, `profiles/*`, its `README.md` | Extend only inside onboarding. Uses `Drawing`, `Ink`, `Paper`, `Wash` and the pen palette |
| Static onboarding files | `public/onboarding/approved/*-light.svg`, `*-dark.svg` | Art loaded as `<img>`. Ship a light and a dark file, picked by theme |
| Tutor marks | `components/canvas/tutor/InkMarkFilter.tsx`, `TutorUnderlineOverlay.tsx` | Tick, cross, underline on the canvas. `InkMarkFilter` roughens tick and cross. The underline overlay has its own, at scale 2 |
| One-off flows | `components/canvas/FingerDrawPictures.tsx`, `components/onboarding/WelcomeDiagrams.tsx` | Examples of porting an approved mockup verbatim and freezing after one play. `components/billing/PaywallIntro.tsx` keeps its drawing slot empty since `OFFER_DIAGRAM` left |

Paths are under `derive-web/`.

## The idiom in `<Sketch>`

New state art uses `<Sketch>` and `<Rough>`. Stroke classes, from `Sketch.module.css`:

| Class | Meaning | Use |
|---|---|---|
| `ink` | the student's pen, full weight | the anchor object: shelf, rim, page edge. 14 of the 15 shipped drawings have one |
| `soft` | the pen at 55% | secondary objects |
| `hair` | thinnest pen | ribs, ruled lines, floor, shading |
| `mark` | Derive's sage | the answer: a check, a plus, an empty set, an outline where something belongs. Drawn last. Inside `<Rough>`, like the pencil |
| `err` | the tutor's red | only where something went wrong |
| `fill-paper`, `fill-board`, `fill-tint` | fills | paper under an outline, card stock, sage tint |
| `hand`, `hand-mark` | `--font-sketch` handwriting | words, sparingly |

Every stroke carries one of `draw`, `write` or `fade`, and `data-o`, its place in the pen order. Every `draw` stroke also carries `pathLength={1}`. `strokeTiming.ts` turns length into time, so never hand-set durations.

Size: 176×112 for a page or palette state, like every shipped no-match drawing. Crop to the ink, 4px clear, centred, only where blank space pushes content down, as 762d975777 did on Home's cloud error cards. A sage dot is a short `mark draw` path, since `fill-tint` is only a faint wash.

Handwriting is a wavy line per word, left to right, back on the baseline after each word.

## The process that gets approval

1. **Pick the story.** Write one sentence: the scene, then what the last mark does to it. "A bare shelf, and Derive pencilling in the first book." The mark must act on the scene. A mark floating beside an object is an icon.
2. **Draft on the design server.** Invoke `html-design`. Build a sheet with 4 to 10 numbered variants, each a different story or composition, never the same drawing nudged. Render each one at 1×, never scaled, in all four themes, inside its real host block with the real copy. Show 2 shipped siblings once, at the bottom. Give each variant one sentence saying what differs. Add a 400% crop of every join to each variant. Drop, never flag, any variant that breaks a rule or matches a common mistake below.
3. **Let Eden pick.** Eden picks by number and often mixes: "les do the positioning/rotation of 26 with the illustration of 29". Run the next round on the mix, newest on top. Mark each card with a verdict: "Awaiting pick", "Picked", "Weak", "Already approved". Do not port before a pick.
4. **Port the geometry exactly.** Copy the approved path data unchanged. Take colour from stroke classes and theme tokens, never a hex from the sheet.
5. **Check it in the app**, the steps below.

When Eden is away, leave the sheet and stop at the pick.

## Rules Eden has given

Quotes fix only spelling.

| Eden said | Rule |
|---|---|
| "not sketchy enough", "powerpoint shapes" | Use cubic paths with slight bows. No straight `L` runs, no `<rect>`. Use `<circle>` only for a small filled dot. Keep the `<Rough>` filter on |
| "the tick is a bit too rough", "too jarring against the background" | Never stack turbulence on the house filter: one `<Rough>` per stroke, never a second filter or extra displacement on sage |
| "what happened to the scratchy style? why do the greens not have it" | Sage takes the same `<Rough>` filter as the pencil. A smooth sage stroke beside rough pencil reads as vector clip art, worst when sage draws a whole object |
| "I want it all to be a render graphic" | No rendered LaTeX, no live widgets, no screenshots inside art |
| "I want to avoid having maths on the page unless it's strictly necessary" | Draw the object, not an equation |
| "make it less visually overwhelming" | Iterate stroke count down. When unsure, delete the ornament |
| "i want the ticks to stop overlapping strokes" | Give the sage mark clear space. A mark never crosses ink |
| "i liked the drawn animations" | Keep the draw-on. Stagger only where the order means something: `docs/design/motion.md` says simultaneous strokes draw in parallel. `planStrokes` draws equal `data-o` strokes in turn, in source order. For a simultaneous set, add parallel ties to `strokeTiming.ts` with a case in `tests/lib/sketch/strokeTiming.test.ts`, or name the gap to Eden on the sheet |
| "make new ones" | One drawing per claim. Never reuse a drawing on a second screen |
| "a little strange around the closed finger to extended finger seam" | Joints carry the defects: hands, hinges, corners |
| "only use ai gen for abstract things" | Never use a generated bitmap for a concrete object. Draw it in paths |

## Checks before calling it done

- Screenshot the real screen in light, dark, sepia and high-contrast. Put the shots in `~/inbox/<slug>/index.html` with captions.
- Sage may rest on `ink`, as in `LibraryEmptyArt`, but never crosses it. Keep sage among `soft` or `hair` strokes, or the answer reads as pencil.
- Sage beats soft pencil in every theme. Extend `tests/styles/sketchMarkInk.test.ts` when new classes appear.
- Check paper fill in dark: `fill-paper` turns dark there.
- Reduced motion shows the finished drawing.
- Keep the draw-on, even for a state shown on every keystroke. `motion="quiet"` breaks motion.md's "Do not render sketches instantly". Offer quiet only as Eden's choice on the sheet.
- A drawing that holds on screen plays once, then stops. `FingerDrawPictures.tsx` and `SignInNotesPanel.tsx` strip their animations after the last stroke.
- Inside a popover or small panel, show Eden `small` beside the full pen.

## Common mistakes

- Porting without a variant sheet.
- A document icon with a magnifier beside it. Both objects must take part in one scene.
- Every stroke in `soft` or `hair`, with no full `ink` anchor.
