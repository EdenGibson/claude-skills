---
name: followups
description: Give a close-session verdict and a short, paste-ready handoff in chat. Use for /followups, /skill:followups, "wrap up", "finish up", "what's left", "where did we land", "recap", "what should we do next", "where does this go from here", or before ending or clearing a session. An explicit request to stop or hand off includes unfinished work. If "finish up" clearly means finish an active task, do the work instead. Do not use to write a plan or when asked to edit this skill.
user_invocable: true
---

# /followups

A forward-facing handoff, not a recap. Opens with a **Close session?** verdict, then a short **Done / Left to do / Directions / Worth knowing** briefing and a paste-ready prompt for the next session, **printed in chat only**. Write no files.

The recap half is the cheap half. The value is in what is left, where the work should go, and what a future session would otherwise rediscover the hard way.

**Write it like `/bro`.** Plain human language, no jargon, the way one person tells another where things stand. The reader should understand every line without opening the code. See "Write each line so it lands" in Step 5.

**Core principle: two halves, two standards of proof.**

- **Backward half** (Done, the state part of Left to do) is evidence only. Ground every line in git, todos, or output you saw this session.
- **Forward half** (the action part of Left to do, Directions, Worth knowing) is where you think ahead. Every item still names the thing in this session that prompted it. A direction with no trigger is slop.

**Assume the next session cannot see this chat.** Verify that important unfinished steps and hard-won facts live in a place it can reopen, such as a plan, PR, commit, migration header or memory note. A transcript or the handoff you are about to print is not a verified copy. Report missing copies without writing them yourself.

## When to use

- Closing out a session: "wrap up", "what's left", "where did we land"
- Handing off to the next session or before `/clear`
- The user asks where the work goes from here
- The user types `/followups`

**Do NOT use** to interrupt active work without a wrap-up request, or to write a durable plan. If the user explicitly asks to stop or hand off mid-task, report the in-progress work and how to resume it. The briefing itself is read-only.

## Step 1 - Gather evidence (batch these in parallel)

Backward:

- `git log --oneline` for commits made this session, `git status` for uncommitted and untracked changes
- The current todo list if available, and explicit deferrals in the conversation
- Verification that actually ran and its result. A timeout is not a pass, and a passing check is not evidence that a deploy, merge or push happened.
- **The last actual briefing**, whether triggered by a slash command or ordinary words. On a repeat, recheck the current verdict and keep any unresolved blocker. Only show new Done items and changed handoff details. Omit an unchanged section rather than renaming it. If the earlier briefing is unavailable, do not invent a delta.

Forward, so the directions rest on something real:

- TODO / FIXME comments in the code this session touched
- Open plan files in `plans/` or `docs/` that this work advances, blocks, or invalidates
- The next obvious consumer of what you built: who calls it, what is still stubbed, what is half-migrated
- Adjacent problems the session bumped into and walked past
- Anything measured this session that changes a prior assumption

Close-session check. Use the tools of the current harness. Mark a check as not applicable if the session did no work of that kind, or unchecked if it matters and you could not verify it.

- **Jobs and schedules.** Check this session's actual shells, agents, workflows, and wakeups. In Pi or Deck, use the task state or process evidence available to you. In Claude, check its background tasks and cron or loop tools if used. For each needed job, verify what owns it and whether it survives closing, not merely whether the PID is alive. `nohup` or `&` alone is not proof. A needed job or follow-up with no verified independent owner blocks a close. An independent job with a confirmed watcher and next check time can go under `Later:`.
- **Temporary files.** Check session-managed temp locations the work used (including `$CLAUDE_JOB_DIR/tmp` in Claude if set). Name any necessary script, log, result or resume state that would disappear and where to copy it. Don't assume every `/tmp` file has the same lifetime.
- **Git.** Run `git status --short --branch` and check commits ahead of upstream in the worktrees this session used, not just the current directory. If there is no upstream, check where the commits landed; a failed `@{u}` lookup proves nothing. Separate this session's work from unrelated changes on a shared branch. Never suggest a blanket push that would publish someone else's commits.
- **Rollouts and approvals.** Check what actually landed and what still depends on a migration, backfill, deploy or decision. If closing would leave someone able to take an unsafe next step, name the dependency and the guard. A pending decision alone is not a close blocker if the question, owner and any required guard are already recorded.
- **Handoff copies.** Open the exact plan section, PR description/comment, commit, memory note or other durable source before claiming it covers a pending step or finding. A file existing is not enough. Check that the source contains the necessary instruction or reason and will still be accessible from a new session. Name missing material once under the verdict; preserve the substance if it would be hard to recover.
- **Non-blocking cleanup.** List a leftover only if someone needs to act. A clean worktree or an idle dev server does not by itself make closing unsafe.

## Step 2 - Decide the close-session verdict

Pick exactly one:

| Verdict | When |
|---|---|
| **Safe to close** | This session's work is published, deliberately discarded, or explicitly parked in a verified place the user chose to keep. No needed job, schedule, file or handoff detail depends on this session staying open. All relevant checks passed. |
| **Close after one step** | One small action actually clears all blockers and every other relevant check passed. A single save can cover several chat-only facts. Permission to save or deploy does not itself perform that action. |
| **Don't close** | Multiple actions are needed, one blocker needs substantial work, or a required check is still unknown. Name the evidence or the missing check. |

Rules for the verdict:

- **A Safe verdict is one line.** Name the checks you ran in that line, for example "git clean and pushed in 2 worktrees, no background jobs, Worth knowing saved to memory". Do not give each passed check its own bullet.
- **Bullets under the verdict are for blockers and leftovers only.** A blocker gets one bullet with its evidence and its fix. A leftover or a thing to watch gets one bullet starting with "Later:". Keep at most 2 "Later:" bullets; a leftover that needs no action from anyone gets none.
- **Name each blocker with its evidence.** "3 unpushed commits on `fix/x` (`git log @{u}..`)", never "some work may be lost".
- **Name what would stop or disappear.** Distinguish confirmed loss from an unverified lifetime. Say whether anything else will pick up the work.
- **Give the fix for each blocker**, one line, with the command when it is safe and exact. Combine symptoms that one action resolves. Label any required approval. Don't turn an optional experiment or harmless process into a blocker.
- **Do not fix blockers from this skill.** Pushing, committing or saving memory are separate asks. Offer them; wait for a yes.
- **Clean worktree left on disk is not a blocker.** Mention it only if the user asked for cleanup.
- If you could not check something, such as a worktree path you lost, say so. An unchecked item cannot count toward "Safe to close".
- **Reserve space for every close blocker before optional sections.** Do not make the verdict sound safer to fit the word limit.

## Step 3 - Classify

| Section | Goes here | Standard |
|---|---|---|
| **Done** | Up to three new results that matter to the handoff. Report behavior, not a file list. | a commit SHA or an observed result; name missing verification if it changes what the reader can trust |
| **Left to do** | Material unfinished work not already listed as a blocker. | state, action, owner, and the verified plan, issue or other source to resume from |
| **Directions** | Upgrade and feature moves the work now points at, bigger than one sitting | each names its trigger from this session |
| **Worth knowing** | Durable facts a future session would pay to rediscover | a number, a constraint, a dead end, a decision and its reason |
| **Next session** | One paste-ready prompt for the next session's first action. | required if a next session can act on any blocker or open item, even if Left to do is empty |

A commit proves a change was recorded, not that it works. Label a recorded change with missing evidence `(unverified)` and name the missing check. Put work still being implemented under a blocker or Left to do, not Done.

### Left to do: one line per item, never two

Write each item once, in this order:

- **The state**, one short clause: "PR #5092 conflicts with main, so CI has not run."
- **The action**: "Rebase `design/golden-textfield` onto main."
- **Who does it and where to pick it up**: Eden, the next session or another named owner, plus a verified source.

A blocker already named under the verdict does not repeat in Left to do. A fact stated in Left to do does not repeat in Worth knowing. A decision for Eden should say what choice he needs to make, not just "needs approval".

### Directions: the bar

A direction is a product or architecture move, not a chore. "Add tests", "improve performance", "clean up the module" are not directions.

Each direction carries three things:

1. **The move.** One sentence, concrete enough to argue with.
2. **The trigger.** What in this session makes it worth raising now. A measurement, a constraint you hit, a duplicated shape, a user-visible gap the work exposed.
3. **The size**, labelled as an estimate. Rough is fine, "one edge function" or "needs a new corpus" beats silence.

Rules:

- **Max 3.** Rank by leverage and cut the rest. A fourth idea dilutes the first three.
- **Check before proposing.** If the codebase already does it, or a plan file already covers it, name the plan and drop the idea.
- **Zero directions is a valid answer.** Some sessions point nowhere. Say nothing rather than manufacture a roadmap.
- Do not repackage the user's own stated goals back at them.
- A decision Eden still has to make is a Left to do item, not a direction.

### Worth knowing: the bar

Prefer facts that are expensive to re-derive and invisible in the diff:

- A measured number, with its units and its n
- A refuted approach and why it failed. Dead ends are the most valuable and the most often lost
- A constraint discovered the hard way: an API limit, an ordering requirement, a footgun in a tool
- A decision and the reason behind it, where the code shows the what but not the why
- A stale claim in a doc or comment that you found to be wrong

End each durable fact with its verified location, for example `(in PR #n, rollout notes)`. Put an important unsaved fact in the blocker bullet itself, labelled `(chat only)`, with what to save and where. Do not repeat it in Worth knowing, hide it to get a Safe verdict, or let it downgrade a stronger blocker.

## Step 4 - Cut everything that is not useful

A line earns its place only if the next session acts differently for having read it. Apply this to every section. When in doubt, cut.

| Cut | Why |
|---|---|
| Anything `git log`, `git status`, or the diff already shows plainly | The next session reads git anyway |
| Routine green checks (lint passed, build passed) | Expected state, not information |
| Passed close-session checks as separate bullets | One verdict line names them all |
| Which files you touched | Report behaviour, not mechanism |
| Restated user instructions or the task premise | The next session gets the same prompt |
| The same fact in two sections | Say it once, in the section where it changes an action |
| Done items from an earlier briefing in this session | Report new results only; keep unresolved close blockers |
| Vague Left to do items ("improve tests", "clean up") | Not actionable alone |
| Work already captured in a `plans/` file or an issue | Name the plan, drop the detail |
| A direction with no trigger from this session | That is a guess wearing a suit |
| Generic best practice with no local hook | The next session already knows |

Keep only:

- A result the next session would otherwise get wrong or redo
- A surprise: a failure, a wrong assumption, a number that contradicts the plan
- A blocker, with what unblocks it
- A deliberate deferral, with the reason
- A move the evidence now argues for
- A fact that cost real time to learn

If there are no blockers, leftovers or handoff items, print the verdict, `Nothing worth carrying forward.`, and the `result:` line. Otherwise show the relevant bullets or sections. Never say nothing is worth carrying forward while a blocker remains.

## Step 5 - Print the briefing (in chat, no files)

### The template, fixed

Use the exact verdict spellings shown below. Keep section names and order fixed, with plain headings: no bold, no `#`. Skip empty sections. `Paths:` is an optional trailing line, not a heading. The last nonempty line is plain ASCII `result:`, followed by the same verdict in lowercase and one specific reason. No sign-off after it.

```
Close session? <verdict>. <checks run or key reason, one line>
- <blocker: evidence. Fix: command>
- Later: <leftover or thing to watch, with its stop command or who checks it>

Done
- <behaviour, with SHA>

Left to do
- <state>. <action>. <owner and source>.

Directions
- <move>. <trigger>. Estimate: <size>.

Worth knowing
- <fact> (in <verified source>)

Next session
> <one paste-ready prompt>

Paths: <path>, <path>
result: <safe to close | close after one step | don't close>, <one clause>
```

### Length

- **Draft for 200 words, with a hard cap of 300** including headings, prompt and footer. Count the actual draft, not an estimate. If needed, use `wc -w` on the draft via stdin, with no file writes. If you cannot count, aim well below 200.
- **Budget the verdict, blocker fixes and prompt first.** Add optional sections only if they change the next action. If over budget, cut Directions, `Later:` and routine Done lines first. Done has at most three bullets. Use one bullet per action, finding or direction.

### The next-session prompt

Write one prompt when the next session has work it can start. Name the exact worktree, branch, PR, plan or artifact needed to find the work, then give the first action, any permission boundary, and a success check. Never rely on "the proposed branch", "as discussed" or the `Paths:` line for essential context. The prompt may restate the chosen action so it can be pasted alone. If only Eden can act, name his action under the verdict or Left to do; don't hand it to another agent.

### Write each line so it lands

Terse and clear are different goals. Where the two fight, clear wins. Cut a whole line rather than compress two lines into one.

- **Each line stands alone.** The reader may read one bullet and skip the rest. No line may borrow its subject from the line above it.
- **Name the thing again.** Never open a line with a bare "it", "this", "that", "these". After a section break the reader has no antecedent to attach a pronoun to.
- **Same thing, same word, every time.** If it is the decode budget, call it the decode budget in every line. A synonym makes the reader stop and ask whether you mean something new.
- **Known first, new second.** Open with the thing the reader already holds, then attach the new fact to it. "The fixture holds 54 images" comes before "the 54 images decode to 316MB".
- **One idea per line.** Two clauses carrying new information are two lines.
- **Measurements carry units and context.** Give the baseline and sample size when known. Label estimates and their basis. Don't invent a sample size or label identifiers like PR numbers as measurements.
- **Expand an unfamiliar name on first use**, inline, in four words or fewer. Skip this for vocabulary the reader uses daily.
- **Say what happened, not what it resembles.** Drop the metaphor and name the plain verb.
- **Keep essential paths with the action.** A blocker command, durable source or paste-ready prompt can contain a path. Use `Paths:` only for extra references worth keeping.
- **Say it the way you would say it out loud.** Read the line back to yourself. If you would not say it to a colleague standing next to you, rewrite it. "The cap runs before paint now" beats "the budget is enforced upstream of the paint boundary".
- **No jargon. Say what the term means instead.** Write "the test set has no correct answers in it", not "no `ok` slice in the corpus". Write "the model thinks longer", not "higher reasoning effort". Internal names, variable names, provider plumbing and acronyms the reader would have to look up all get translated.
- **Keep an identifier only when the reader has to type, search or click it.** A commit SHA, a command, a path, a flag or a product name the reader will look for stays exactly as written. Put it at the end of the line, after the plain sentence that explains it.
- **Cut the filler words too.** The words no person says out loud: leverage, surface, seam, regime, holistic, robust, comprehensive, nuanced, foster, harness.

| Unclear | Clear |
|---|---|
| "It is much better now" | "steady state 840MB to 390MB (measured, n=3, simulator)" |
| "That approach did not work" | "culling frees no memory; WKWebView holds the decoded bitmap regardless" |
| "Fixed the perf issue and refactored the loader too" | two lines, one idea each |
| "the checker is green", after calling it the linter | call it the linter in both lines |
| "the cap kicks in downstream of paint" | "the cap applies after first paint, so hydration still allocates all 54 images" |
| "the budget is enforced upstream of the paint boundary" | "the cap runs before paint now" |
| "this unlocks a more holistic approach to memory" | "one budget now covers images and strokes together" |
| "errorPerCase == statusPerCase hides false positives" | "the test set has only wrong answers in it, so it can't catch the reader flagging correct work" |
| "pinned recognition to glm-5.3-flash via Relace" | "the handwriting reader now always uses one model through one provider (c38541df7)" |

### Examples

An unresolved blocker stays visible on a repeat, even if Done and Left to do are empty:

```
Close session? Don't close. The scoring job still depends on this shell.
- The scoring run will stop on close. Fix: preserve its checkpoint, then resume under an independent job owner.
- Resuming with a changed input list skips cases (chat only). Fix: add the warning to the scoring runbook.

Next session
> In the reader repo on `fix/reader-pin`, use the resume section of `docs/scoring.md` to restart the score from the preserved checkpoint with the same input list. Verify the resumed case count increases without gaps.

result: don't close, the run and its resume warning are not yet safe.
```

One save clears the only blocker:

```
Close session? Close after one step. Git is published and no job depends on this session.
- The scanner silently skips pages with no index (chat only). Fix: save that constraint in the scanner runbook.

result: close after one step, save the scanner constraint.
```

Recorded follow-up work does not keep a session open:

```
Close session? Safe to close. The branch is clean and published, no jobs are running, and PR #42 records the iPad check.

Left to do
- The new import path still needs a device check. Run the large-file probe. Next session, using PR #42's test plan.

Worth knowing
- The browser probe cannot exercise the system file picker (in PR #42, test plan)

Next session
> On PR #42's `fix/reader-import` branch, run the large-file probe in the PR test plan on a physical iPad. Record whether the import completes without restarting the app. Do not merge the PR.

result: safe to close, the iPad check can resume from PR #42.
```

## Rules

- **Write no files.** The deliverable is the chat message. Do not save it to `FOLLOWUPS.md`, a plan, or memory. The user chose in-chat output deliberately. If they later want it persisted, that is a separate ask.
- **No padding.** Never manufacture Left to do or Directions items.
- **Each Left to do item stands alone**, actionable by a fresh session without re-reading this one.
- **Label estimates as estimates.** A confident guess is not a finding.
- **End with the `result:` line**, every time. Eden's background sessions require it.

## Before you print: self-check

Run these on the finished draft. Fix each failure before printing.

1. Verdict comes from today's checks, including on a repeat. Any unknown required check or chat-only blocker rules out Safe.
2. All blocker fixes are present. Only one small action with no unknown checks qualifies for Close after one step.
3. Done contains only new, evidenced results. No result is counted twice or reported as verified without proof.
4. A fresh session can paste the prompt and start without reading the briefing. If no agent-actionable work is left, omit it.
5. Count the whole draft: 300 words or fewer. Use only the fixed headings and end with the exact `result:` verdict, matching the opening.
