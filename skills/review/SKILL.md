---
name: review
description: Review a port's change with three reviewers at once, OpenAI Codex, Kimi and a Claude sub-agent, verify every finding against the code and the original, fix what holds and ask the user only what they must decide. Use when a port's task is ready for its review (the project's definition of done asks for one), before its commit, or when the user says "review this" in a port.
---

# Review a port's change with three reviewers

Usage: `/ngpk:review [--base <ref>] [--tool codex|kimi|claude]`. Without `--base` it reviews the uncommitted work, which is where a port's task stands until the user says commit. `--tool` (repeatable) narrows the reviewers; by default all three run, because they miss different things.

The reviewers find candidate defects; you decide whether they are real. A finding is a claim from someone who saw the diff but not the project's history, the original game or the board. Verifying each one against the code, the project's docs and the original is the point of this skill, and that holds for the Claude sub-agent's findings too.

Read the project's notes for this skill first: `AGENTS.md` says where they are (in the ports, the section "For the shared skills" of `docs/dev.md`). They name the full check, the folders that hold the game's material, the board and the reference files. Where they differ from this skill, they win.

## Keep the game and your notes out of the reviewers' reach

- Codex and Kimi are outside services, and what they read may leave the computer. The diff never holds the game's material (the project's guard keeps it out of commits), but a reviewer that explores the repository could open the git-ignored folders where it lives: the original's files, extracted data, decompiler output, traces, captures, saves, and the build folders, which hold the game's unpacked data and the built apps. Kimi's agent file and the Claude sub-agent's brief forbid those folders by name.
- Codex takes no prompt and follows the project's `AGENTS.md`, which in a port tells every agent to read the board and the local notes before any work. Before running Codex, check that `AGENTS.md` makes a reviewing agent the exception: it reads neither the board nor the local notes and opens none of the git-ignored folders. Without that rule, don't run Codex. Seen in one port before the rule existed: Codex read the local notes about the user's machines in nearly every review, and Kimi, before its agent file forbade it, read decompiled functions of the original.
- Never paste reference data, decompiler output or anything taken from the game into a prompt. Addresses in the diff's comments are fine; they are part of the code.
- Keep the reviewers cold. The board (`TODO.md`), the local notes (`AGENTS.local.md`) and the scratchpad hold your own analysis and earlier rounds: forbid them in the briefs. Seen: Kimi read the board's notes on the task it was reviewing. If a reviewer's explanation mentions them anyway, say so in its gameplan.
- Never hand one reviewer another's findings.

## Steps

1. **Before the review.** The task's code is done, its new behaviour has tests, and the tests the change touches pass. Run the project's full check in the background now, alongside the review: it only builds and reads, so it doesn't move the tree, and its failures are fixed together with the findings. Seen: a first full check run only after the review failed on the same crash two reviewers had found.
2. **Preflight.** `which codex`, `which kimi` and `kimi doctor` (if Codex or Kimi is missing, skip it and say so; if Kimi's login failed, the user runs `! kimi login`). Check that nothing is editing the tree: `find <the source and test folders> -type f -mmin -3` (`src tests` with the kit's C++ stack, `src tools` with the Go one, `src tests tools` with the C# one) lists only your own finished edits.
3. **Resolve the scope once,** the same for all reviewers, and print it.
   - Uncommitted (the default): Codex `--uncommitted`. Kimi and the Claude sub-agent get `git diff HEAD -M` and `git status --short` for the new files. Not plain `git diff`: it misses what is staged, and `git mv` stages its renames.
   - Committed on the task branch: a port's task branches from `main`, so the base is `main` unless the user names another. Make sure it is current (`git rev-list --count main..origin/main` is 0; otherwise use `origin/main`). Codex `--base <base>`; the others get `git log <base>..HEAD --oneline` and `git diff <base>...HEAD -M`.
   - Empty scope: say so and stop.
4. **Launch all of them in one response:** Codex and Kimi as background commands, each with its log in the scratchpad, and the Claude sub-agent as a background agent. Don't read the logs while they run; the notifications come. Don't edit the tree until every reviewer is back: Codex reads the working tree as it goes, and a moving tree spoils its run.
5. **Take each one's findings out** as it lands (below), and confirm the tree is still what you launched with (`git status --short`, the same entries). A reviewer that changed the tree makes every check after it a lie: restore it by hand, rerun the tests, and say which reviewer did it.
6. **Verify every finding inline,** in the main loop. Dedup first: when two or more reviewers flag the same defect, verify it once and say how many flagged it, the strongest signal this process gives. Land each finding in a bucket (below).
7. **Write one gameplan per reviewer and round** in the scratchpad, then ask only the decisions that are the user's (below). When they have asked for the whole task without stopping, a confirmed finding with one sensible fix is fixed without asking.
8. **Fix, prove, check.** Each fix gets a test that fails without it: undo the fix's lines by hand, see the test fail, restore them (the `verification-before-completion` skill). Format only the files you changed, by name. Run the full check again. Update the gameplans with what happened, and the board's line for the task with the round's result: each reviewer's count and verdict, which findings more than one flagged, what was fixed and what was closed, with the reason.
9. **Another round?** Offer one to confirm the findings are gone; don't run it. But when the code changed beyond the fixes during the review (the user changed the design, a step was redone), the new diff hasn't been reviewed: run the next round on it.

## Running Codex

```bash
codex review --uncommitted -c sandbox_mode="read-only" \
  -c model="gpt-6-luna" -c model_reasoning_effort="xhigh" \
  > <scratchpad>/codex-review-task-<number>[-<round>].log 2>&1
```

- `--base <base>` instead of `--uncommitted` for committed work. Neither takes a prompt: the CLI refuses one with either flag. That is why the project's `AGENTS.md` has to carry the rules Codex needs.
- `-c sandbox_mode="read-only"` is not optional: without it the review runs with write access and no approval.
- The model and the effort are pinned so that a change of the CLI's defaults doesn't change the reviewer. Change them only if the user asks.
- It takes minutes. To abandon it: `pkill -f "codex.*review --"`, confirm with `pgrep -fl "codex.*review"`. Never a bare `pkill codex`: other agents run Codex servers.

## Running Kimi

Kimi has no review command and no shell in this mode, so its diff goes in a file, in a new folder of its own for each run: it explores the folder its diff lives in, and a folder shared with earlier rounds would show it their gameplans.

```bash
KIMI_IN=<scratchpad>/kimi-input-task-<number>-<n>; mkdir "$KIMI_IN"   # fails if it exists: bump <n>
{ git diff HEAD -M; git status --short; } > "$KIMI_IN/diff.patch"   # committed: git log and git diff <base>...HEAD -M

KIMI_MODEL_THINKING_EFFORT=high kimi --agent-file <this skill's folder>/port-reviewer.md \
  -m kimi-code/kimi-for-coding \
  -p "Review the diff in $KIMI_IN/diff.patch. Read that file and the repository only; do not open anything else under <scratchpad>, nor TODO.md, AGENTS.local.md or the folders where AGENTS.md keeps the game's files. Repo standards: AGENTS.md. Untracked files listed under git status are new files: read them from disk. Return the JSON block described in your instructions." \
  > <scratchpad>/kimi-review-task-<number>-<n>.log 2>&1
```

- `--agent-file` is not optional: plain `kimi -p` has every tool and no approval. `port-reviewer.md` allows `Read`, `Grep` and `Glob` only; never add `Bash`, never pass `--yolo` or `--auto`. `--plan` can't be combined with `-p`.
- `-m` pins the model, and `KIMI_MODEL_THINKING_EFFORT` the effort (`low`, `high` or `max`). Change them only if the user asks.
- To abandon it: `pkill -f "kimi.*port-reviewer"`. Never a bare `pkill kimi`: the user may have Kimi open.

## Running the Claude sub-agent

One `Plan` agent (it has no `Edit` or `Write`; never `general-purpose`, which once rewrote the file under review to test a theory), with `model: "opus"` and `effort: "xhigh"`, started cold: not a fork. `Plan` still has `Bash`, so the brief forbids changes in words too. Its brief gives:

- the repository's path and the commands for the diff and the new files (step 3), and the task in two or three sentences: what the change is meant to do, and which reference from the original guards what must not change;
- the rules to review against: `AGENTS.md`, and where useful `docs/original.md` and `docs/decisions.md`;
- the same review axes as `port-reviewer.md`, which you can point it to;
- this, word for word:

> **This review is strictly read-only. Do not modify, create, delete or move any file, and do not use `Bash` to write, patch, stash, checkout or revert anything. Do not build, run tests or run the game. Do not run a mutation experiment to test whether a test catches a change: reason about it and report what you conclude. Another agent is working in this tree; an edit corrupts its state. Do not open TODO.md, AGENTS.local.md, the scratchpad or the folders where AGENTS.md keeps the game's files.**
>
> Take your time and reason carefully before answering: this is a thorough, high-effort review pass, not a quick skim.

- and the JSON shape of `port-reviewer.md` as its only answer.

## Getting the findings out

- **Codex:** `python3 <this skill's folder>/extract-findings-codex.py --after-file <the run's log>`, from the worktree the review ran in. It reads the session's final JSON instead of the long log; `--after-file` keeps an earlier review of the same worktree out. Exit 1: no session newer than the log; exit 2: the session's last message isn't a review (interrupted). If it comes up empty, `tail -n 150 <log>`. Never read a session file directly: they are megabytes. Quote Codex's `overall_correctness` as it is.
- **Kimi:** the first ```` ```json ```` fence in the last lines of its log. No fence: the run failed; say so and ask whether to run it again.
- **Claude:** the agent's answer is the JSON; take the first fence if it added prose.

A reviewer that finds nothing is a result: report it and go on with the others.

## Verifying a finding

For each one, from any reviewer:

- Read the lines it means, not the lines at its number: they drift as the tree changes. Confirm they are in this diff; findings on code the change didn't touch are the commonest false positive.
- Grep for the same pattern elsewhere, and look for a decision that settles it: `AGENTS.md`, `docs/original.md`, `docs/decisions.md`, the task's line on the board.
- Prove it where the code can: run the test, write a probe in the scratchpad, or undo a line by hand and see what fails. Reasoning is for what can't be run.
- Re-rate the severity yourself; the reviewers' ratings and Codex's confidence are self-reports.

Buckets: **Should Fix** (a real bug, wrong logic, an error path that matters, a rule of `AGENTS.md` broken), **Should Consider** (valid, not critical), **Can Close** (false positive, not in the diff, settled by a decision, a pattern the project uses on purpose), **Need Clarification** (only the user can say).

False positives typical of a port:

- **A quirk of the original kept on purpose,** flagged as a bug. If a comment or `docs/original.md` names it, close the finding and cite the original. If you don't know whether the original does it, check the original (REA, the references) before deciding; never change how the game plays on a reviewer's word (the `port-function` skill).
- **A suggestion against the simulation's rules:** a library function, a standard random distribution or a cleverer float expression where the project keeps to exact operations. Close it and name the rule.
- **Test fixtures held to production standards:** a made-up level or a fake device that models only what its test needs.

Findings worth extra care in a port:

- **Player files:** a change that can lose a save, a replay or a setting, also when one file is written and the other fails. Trace the error paths.
- **A changed expectation of a test against the original's data,** or a recorded fingerprint that changed without a reason the change gives (the `simulation-tests` skill).
- **A test helper that drives the game with a script** made for the old behaviour: it can pass while walking the wrong way, or hang. Seen: a helper that walked the menu from a choice the menu no longer started on.

## Gameplans

One file per reviewer and round, in the scratchpad (never in the repository): `codex-gameplan-task-<number>[-<round>].md`, and the same for `kimi` and `claude`. Each has the date, the verdict as the reviewer gave it, the number of findings, and three tables: **Will Fix** (#, verdict, severity, file:line, finding, fix), **Will NOT Fix** (#, verdict, severity, file:line, finding, why not) and **Need Clarification** (#, file:line, finding, question). Every finding lands in exactly one table; one that more than one reviewer flagged is verified once and cross-referenced ("same as Kimi #1"). After the fixes, add what happened. Tell the user where the files are.

## Asking the user

Ask only what changes the work and only the user can decide; a plain bug with one sensible fix is not a question. Their decisions in a port:

- whether to keep the original's behaviour or improve on it, and how the game feels or sounds;
- whether a change may break what players have (saves, replays, settings);
- a fix whose scope is a choice (the smallest change, or the one that stops the kind of bug);
- a finding that isn't wrong but is out of the task's scope, and anything in Need Clarification.

Ask everything in one `AskUserQuestion` call (up to four questions, two to four options each, the recommended one first and marked so), after all requested reviewers are verified, never one reviewer's questions at a time. Say in each description who flagged it ("Codex + Claude", "Kimi only") and the number that decides it. Above the call, two or three lines: the count per reviewer, how many were flagged by more than one, how many you fixed or closed without asking. Then stop until they answer.

## Lessons from the ports

- Run the full check before claiming the review's fixes work, not only the tests you touched (seen: a crash at the start of a game that the touched tests didn't reach).
- After the fixes, a test run split into parts needs one shuffle for all parts, and a build's exit status needs checking before its programs run (the `verification-before-completion` skill).
- The reviewers' best findings in a port came from error paths around player files and from test helpers built for the old behaviour; their weakest from smells in test code and from wishes against the simulation's rules.
