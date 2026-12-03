# Plan review dispatch

Step 7 of `write-plan`. One reviewer `Agent`, fresh context, before `ship`. Run it under the
issue-proposer too: that loop's step 6 reviewer refutes the diagnosed cause, and never asks the
three questions below. Proposer plans had weak Done criteria in 23% of runs against 9% for
interactive plans (measured, 2026-12-03). Skip only when the caller's own review asks all three
questions, and say so in the report. Decided: Eden, 2026-12-03.

**Why.** 169 executor PRs from write-plan plans were classified on 2026-12-03. The proposer, which
runs a failing repro plus an independent reviewer, missed a needed file in 17% of plans; interactive
sessions, with neither, missed one in 40% (measured, matched on date; task type not controlled).
The defects a reviewer finds are the ones the writer cannot see from inside the session: code that
was never run, a caller nobody grepped, a Done check that passes on wrong code.

**How.** `Agent` with `subagent_type: "general-purpose"`, no `model` override (judgment work).
Give it the plan path and nothing from this conversation: the plan must stand on its own, and a
reviewer told your reasoning tends to confirm it.

```text
Review the implementation plan at <ABS PATH TO plans/NNN-slug.md> for the repo at <REPO ROOT>.
A zero-context executor will follow it verbatim. Read-only: change no files.

Read the plan, then the code it names on origin/main. Answer three questions, each with file:line
evidence or the command you ran:

1. Does every code block labelled Required, and every Sketch's stated behaviour, actually work
   against the code as it is? Trace callers, async timing, error paths, existing tests that assert
   the old behaviour, and repo guards (tests/design/*, verify-guards bans).
2. Which file does the change reach that Scope does not list? Grep the callers and constructors of
   every symbol the Steps change.
3. Which Done criterion or test would still pass if the change were wrong? Break the change in one
   plausible way (a mutation) and say which criterion catches it, or that none does.

Also flag: a STOP that a Step must trip, a product decision the plan leaves to the executor, a step
a headless Linux executor cannot run.

Reply with at most 8 findings, most severe first, each: severity (blocking | major | minor), the
plan section, the evidence, and the smallest plan edit that fixes it. Say "no findings" if none.
Do not restate what the plan does well.
```

**After.** Fix every blocking and major finding in the plan, rerun `plan-number check`, then ship.
Put a one-line summary in the report: findings count by severity, and what changed. A finding you
reject gets one line in the plan's `## Maintenance notes` saying why.
