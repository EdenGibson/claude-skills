---
name: review-e2e
description: "End-to-end review of one change, inline in this session, with Eden's preferred stack: verify, /code-review xhigh (tuned workflow) and a thermo-nuclear pass run side by side, one merged triage, then test-first fixes. Never pushes, never opens or merges a PR. Use when Eden types /review-e2e [PR | branch]; never start it yourself."
user_invocable: true
---

# /review-e2e [PR number | branch]

The plan-executor's review step (`~/code/loop-architecture/docs/plan-executor-spec.md` §6, steps
3 and 4), run inline. Target: a PR number, a branch, or nothing for the current worktree's branch.

**Scope limit.** Fixes stay as local commits in the worktree. Never push, open a PR, mark ready,
merge, deploy or dispatch a workflow. Eden decides what ships after reading the report.

Report one line per step. End with `result:`, `needs input:` or `failed:`.

## Step 0: Pin the change

- **PR:** `gh pr view <N> --json number,title,state,baseRefName,headRefName,headRefOid,changedFiles`.
  Stop with `failed:` unless `state` is OPEN. Record `SHA=headRefOid`, `BASE=origin/<baseRefName>`.
  Use `changedFiles` for the count. The `files` field stops at 100 entries: PR #5171 has 155
  changed files and `files` lists 100, measured 2026-11-27.
- **Branch or no target:** `BASE=origin/main`, `SHA=$(git rev-parse <branch or HEAD>)`. Use the
  short SHA as the label wherever these steps say `<N>`.

```bash
cd ~/code/Derive && git fetch origin main "pull/<N>/head"    # PR; for a branch: git fetch origin
git cat-file -e "$SHA^{commit}"                              # the pinned head must be present
git diff --stat "$(git merge-base $BASE $SHA)" "$SHA"
```

Report the file and line counts. For a PR, the file count must equal `changedFiles`. Stop with
`failed:` if it differs.

## Step 1: Worktree, detached at the pinned head

Always make a fresh detached worktree at `SHA`. Never reuse or switch the PR's own branch name.
A local branch with that name can exist and lag the PR: `prune-tests`, the branch of #4908, exists
locally, measured. Other sessions may hold the branch in a worktree.

```bash
cd ~/code/Derive && git worktree add --detach .claude/worktrees/review-e2e-<N> "$SHA"
cd .claude/worktrees/review-e2e-<N> && git switch -c review-e2e/<N>
```

Stay in this directory for every later step. Never symlink `node_modules` from another checkout:
a `pnpm` install writes through the symlink into that checkout. Never `git stash`, rebase,
force-push or `git branch -D`.

## Step 2: Baseline verify

```bash
cd derive-web && corepack enable && pnpm install --frozen-lockfile && pnpm verify --no-tutor
```

Record the result before any fix, so later fixes do not get blamed for red the change already had.

On this box, tests go to a Depot job, and the job's snapshot can drop test files that the remote
does not have. It does so with exit 0: one run executed 3 of 6 named files, measured 2026-11-19.
Never read the exit code or the total as green. Read the per-file list in the job's `depot.log`
or `depot ci logs <id>`, and check that every test file the change adds or edits appears.
Add `pnpm tutor:gate` only when the diff touches `lib/tutor/` or recognition. That check costs real
model spend.

## Step 3: Two reviews, side by side

The two reviews look for different things, so run both and keep both.

1. **Start `/code-review` xhigh in the background, from the worktree.** The finders read
   surrounding code from the files on disk, and the main checkout lags `origin/main`. Launch the
   workflow only with this session's cwd at the worktree, and name the scope and path in the args:
   `Workflow({ scriptPath: "/home/eden/.claude/workflows/code-review.js",
   args: "xhigh <PR number, or the range $BASE...$SHA for a branch>; source files are under <worktree path>" })`.
   Pass the explicit range for a branch. With no target, the workflow diffs `@{upstream}...HEAD`,
   which on a pushed branch holds only the unpushed commits. The workflow covers correctness:
   finders, a verifier per location, a sweep, at most 15 findings.
2. **While it runs, do the thermo-nuclear pass yourself.** Load
   `/thermo-nuclear-code-quality-review` and follow it exactly. One reviewer holds the whole diff;
   do not split it across agents unless the skill's own size rule allows it. It covers structure:
   abstractions, giant files, condition sprawl, and restructures that keep behaviour the same.
   Skip it only under the skill's own rule, a diff under about 30 changed lines, and say so.

Wait for the workflow's notification. Do not poll it.

## Step 4: One merged triage

Merge both outputs into one list. A finding both reviews raise at the same `file:line` becomes one
row that names both sources. Sort each row:

| Class | Rule | Action |
|---|---|---|
| Blocking | correctness, security, data loss, regression; or thermo's 1000-line presumptive blocker | fix in Step 5 |
| Minor, in scope | a real defect or cleanup inside the diff | fix if cheap |
| Restructure | a thermo move that rewrites beyond the diff | propose only, with the files it touches |
| Out of scope, real | true but outside this change | file to `~/.local/state/derive-plan-exec/followups.md` |

Follow-up lines use `- [ ] (pr <N>) <path>:<line>: <claim>` plus an indented `ctx:` line. Never drop
a real finding. A verifier-rejected finding stays out.

Thermo findings have no verifier, so check each blocking thermo row yourself before you fix it.
Run the claim where a run settles it. Otherwise read the code at `SHA` and quote the lines. A row
that fails the check leaves the list, and the report says why.

## Step 5: Fix

For each blocking and cheap minor row: write a test that fails first, then the fix. Commit each fix
on `review-e2e/<N>`, without `Co-Authored-By`. Then run Step 2's verify again. If verify goes red
because of a fix, revert that fix and list the row as unfixed.

"Fails first" needs proof that the new test ran. Apply Step 2's per-file check to both runs. A new
test file missing from the Depot list did not run, so its pass and its failure both mean nothing.
Mark that row "fix unverified" in the report.

A blocking row you cannot fix stays open in the report. Effort alone never moves a row to "fixed".

## Step 6: Report

```
result: #<N> reviewed at <SHA>; <b> blocking (<f> fixed), <m> minor fixed, <r> restructures proposed, <o> filed
```

Then one table: every row with class, source (`code-review`, `thermo` or both), `file:line`,
and status: fixed with its commit, open, proposed or filed. Then the verify result, before and after.
Last, the worktree path and the local commits on `review-e2e/<N>`. Check whether the PR head moved
during the review: compare `gh pr view <N> --json headRefOid` with `SHA`. If it moved, say so,
because bots push to PR branches and the fixes would need a merge. Eden pushes or ships from there.
