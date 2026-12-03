# Handoff Plan Template

Every plan is written for an executor model that has **zero context**: it has not seen the advisor session, the audit, the other plans, or any prior conversation. It may be a smaller/cheaper model. Assume it is competent at following explicit instructions and weak at filling gaps, recovering from ambiguity, or knowing when to stop.

Three properties make a plan executable by a weaker model:

1. **Self-contained context** — everything needed is in the file: paths, code excerpts, conventions, commands.
2. **Verification gates** — every step ends with a command and its expected result. The executor never has to *judge* whether it succeeded.
3. **Hard boundaries and escape hatches** — explicit out-of-scope list, and "STOP and report" conditions instead of letting the model improvise when reality doesn't match the plan.

File naming: `plans/NNN-short-slug.md`, numbered in recommended execution order.

---

## Template

```markdown
---
plan: "NNN"
title: "<same title as the heading below, minus the `Plan NNN:` prefix>"
priority: "P1"
effort: "S"
depends_on: "none"
---

# Plan NNN: <Imperative title — what will be true after this plan>

> **Executor instructions**: Follow this plan step by step. Run every
> verification command and confirm the expected result before moving to the
> next step. If anything in the "STOP conditions" section occurs, stop and
> report — do not improvise. When done, update the `## Status` section at the
> top of THIS file. **Do not edit `plans/README.md`** — it is generated from
> each plan's front matter, and a CI check (`not-edited-on-branch`) fails any
> PR that touches it.
>
> **Drift check (run first)**: `git diff --stat <planned-at SHA>..HEAD -- <in-scope paths>`
> If any in-scope file changed since this plan was written, compare the
> "Current state" excerpts against the live code before proceeding; on a
> mismatch, treat it as a STOP condition.

## Status

- **Priority**: P1 | P2 | P3
- **Effort**: S | M | L
- **Risk**: LOW | MED | HIGH
- **Depends on**: plans/NNN-*.md (or "none")
- **Category**: bug | security | perf | tests | tech-debt | migration | dx | docs | direction
- **Planned at**: commit `<short SHA>`, <YYYY-MM-DD>
- **Issue**: <GitHub issue URL — only when published via `--issues`; omit otherwise>
- **State**: TODO — <one line: when authored, against which SHA, and why>

**The YAML front matter and the `- **State**:` bullet are both REQUIRED** — they
are what `pnpm plans:index` reads to generate `plans/README.md`. A plan missing
either does not merely lose its row: the generator **throws** and refuses to
regenerate the index at all, so it breaks the ledger for every other plan too.
`- **State**:` is the only bullet that reaches the index's Status column; the
rest of this section is for humans. Keep it to one line (it becomes a table cell).

## Why this matters

2–5 sentences. The problem, its concrete cost, and what improves when this
lands. Written so the executor (and a human reviewer) understands the intent —
intent is what lets a correct judgment call happen when a detail is off.

## Current state

The facts the executor needs, inlined — never "as discussed" or "see audit":

- The relevant files, each with one line on its role:
  - `src/orders/api.ts` — order-list endpoint; contains the N+1 (lines 130–160)
- Excerpts of the code as it exists today (short, with `file:line` markers),
  enough that the executor can confirm it's looking at the right thing.
- The repo conventions that apply here, with a pointer to one exemplar file:
  "Error handling follows the Result pattern — see `src/lib/result.ts` and its
  use in `src/users/api.ts:40-60`. Match it."

## Design constraints

**Required whenever the change is user-visible** — any new/changed component, stylesheet,
layout, colour, spacing, typography, icon, motion, or copy shown in the product. Exactly one of:

- **The constraints, inlined**, so the executor never has to *choose* a visual value:
  - **Where the design system lives** — the doc path(s) governing this surface, and the one rule
    each imposes, quoted.
  - **The exact tokens to use**, by name, with the file they're defined in ("`--color-accent`,
    `--space-3` — defined in `app/globals.css` `:root`"). Never "the accent colour". If the change
    needs something no token covers, say so and make it a STOP condition.
  - **The exemplar to mirror** — one component that already does this correctly, with `file:line`.
  - **The non-negotiables that apply here** (tokens before values / correct in every theme /
    `prefers-reduced-motion` respected / icons from the project set only) — only the ones this
    change can violate.
- **The literal line** `No visual surface — <reason>` when nothing a user sees changes.

A plan that touches a stylesheet or component and names no tokens is not self-contained: the
executor will invent a value, and an invented value is how hard-coded hex enters the codebase.
If the repo has no design system, write `No design system found — <what you checked>` and name
the closest existing component to imitate. Bind it with a Done criterion — the no-new-hex grep,
the icon-set check, or a per-theme `proof:ui` shot.

## Commands you will need

| Purpose   | Command                  | Expected on success |
|-----------|--------------------------|---------------------|
| Install   | `pnpm install`           | exit 0              |
| Typecheck | `pnpm typecheck`         | exit 0, no errors   |
| Tests     | `pnpm test -- <filter>`  | all pass            |
| Lint      | `pnpm lint`              | exit 0              |

(Exact commands from this repo — verified during recon, not guessed.)

## Suggested executor toolkit

(Optional — include only when relevant skills/tools plausibly exist in the
executor's environment. Skip the section otherwise.)

- Skills the executor should invoke if available, and for what:
  "use `vercel-react-best-practices` when writing the memoization in step 3".
- Reference docs worth reading before starting, by path or URL.

## Scope

**In scope** (the files this change is known to need, a floor, not a ceiling; build it from a grep of the callers of every symbol the Steps change):
- `src/orders/api.ts`
- `src/orders/api.test.ts` (create)

**Out of scope** (do NOT touch, even though they look related):
- `src/orders/legacy-api.ts` — deprecated path, scheduled for deletion;
  changing it wastes effort and risks the v1 clients still pinned to it.
- Any change to the public response shape — clients depend on it.

## Git workflow

(Filled from recon — match the repo's observed conventions.)

- Branch: `advisor/NNN-<slug>` (or the repo's branch-naming convention if one is evident)
- Commit per step or per logical unit; message style: <match repo, e.g. conventional commits — include an example from `git log`>
- Do NOT push or open a PR unless the operator instructed it.

## Steps

### Step 1: <imperative title>

What to do, precisely. Reference exact files/symbols. Include the target code
shape when it's load-bearing (the pattern to produce, not necessarily every
line).

**Verify**: `<command>` → <expected output>

### Step 2: ...

(Each step small enough to verify independently. Order steps so the codebase
is never broken between steps when possible — e.g. add new path, switch
callers, then remove old path.)

## Test plan

- New tests to write, in which file, covering which cases (list them:
  happy path, the specific bug/regression this plan fixes, named edge cases).
- Which existing test to use as the structural pattern:
  "model after `src/users/api.test.ts`".
- Verification: `<test command>` → all pass, including N new tests.

## Done criteria (machine-checkable — ALL must hold)

Each item is **one testable assertion** ending with a proof-class tag, so the plan-executor can bind
each promise to cited evidence: `proof:cmd` (a command runnable verbatim) | `proof:behavior` (a named
test asserts it) | `proof:ui` (provable by a probe screenshot) | `proof:data` (service-client
readback) | `proof:review` (subjective; grader-attested). Prefer mechanical classes; use
`proof:review` only when nothing runnable can prove it. Include at least one `proof:behavior` (or
`proof:ui`/`proof:data`) for the specific behavior this plan changes — not just type/lint/grep gates.
For changes a still screenshot cannot prove — animations/transitions, canvas or stylus interaction,
drag, multi-step flows — add a line `evidence: motion` anywhere in the plan: the executor then
attaches a 25fps GIF + raw webm of the probe run to its draft PR (PR-report spec §3.6).

- [ ] `pnpm typecheck` exits 0 · proof:cmd
- [ ] `pnpm test` exits 0; new tests for <X> exist and pass · proof:cmd
- [ ] <the specific user-visible behavior this plan changes, stated as one assertion> · proof:behavior
- [ ] `grep -rn "<old pattern>" src/` returns no matches · proof:cmd
- [ ] This plan's own `## Status` section updated; `plans/README.md` NOT modified (it is generated — `git status` shows it clean) · proof:cmd

## STOP conditions

Stop and report back (do not improvise) if:

- The code at the locations in "Current state" doesn't match the excerpts
  (the codebase has drifted since this plan was written).
- A step's verification fails twice after a reasonable fix attempt.
- The fix appears to require touching an out-of-scope file.
- You discover the assumption "<key assumption>" is false.

## Maintenance notes

For the human/agent who owns this code after the change lands:

- What future changes will interact with this (e.g. "if pagination is added
  to this endpoint, the batching in step 2 must be revisited").
- What a reviewer should scrutinize in the PR.
- Any follow-up explicitly deferred out of this plan (and why).
```

---

## Index file: `plans/README.md`

Written once by the advisor after all plans, updated by executors:

```markdown
# Implementation Plans

Generated by the improve skill on <date>. Execute in the order below unless
dependencies say otherwise. Each executor: read the plan fully before starting,
honor its STOP conditions, and update your row when done.

## Execution order & status

| Plan | Title | Priority | Effort | Depends on | Status |
|------|-------|----------|--------|------------|--------|
| 001  | ...   | P1       | S      | —          | TODO   |
| 002  | ...   | P1       | M      | 001        | TODO   |

Status values: TODO | IN PROGRESS | DONE | BLOCKED (with one-line reason) | REJECTED (with one-line rationale — finding fixed independently or approach abandoned)

## Dependency notes

- 002 requires 001 because <reason>.

## Findings considered and rejected

- <finding>: not worth doing because <one line>. (So nobody re-audits it.)
```

## Quality bar — check before finishing each plan

- Could a model that has never seen this repo execute this with only the plan file and the repo? If any step requires knowledge from the advisor session, inline that knowledge.
- Is every verification a command with an expected result, not a judgment ("make sure it works")?
- Does every step name exact files and symbols, not "the relevant module"?
- Are the STOP conditions specific to this plan's actual risks, not boilerplate?
- Would a reviewer reading only "Why this matters" + "Done criteria" understand what they're approving?
- No secret values anywhere in the file — locations and credential types only.
- "Planned at" SHA is filled in and the in-scope paths in the drift check match the Scope section.
- Does the plan touch a component, stylesheet, icon, or motion? Then `## Design constraints` names **exact token variables**, an exemplar `file:line` to mirror, and the applicable non-negotiables — and one Done criterion binds them. "Use the accent colour" is a gap, not a constraint.
