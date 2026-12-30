---
name: verification-before-completion
description: Use when about to claim work is complete, fixed, or passing, before committing, merging or moving to the next task - requires running verification commands and confirming output before making any success claims; evidence before assertions always
license: MIT
---

# Verification Before Completion

## Overview

**Core principle:** Evidence before claims, always.

**Violating the letter of this rule is violating the spirit of this rule.**

## The Iron Law

```text
NO COMPLETION CLAIMS WITHOUT FRESH VERIFICATION EVIDENCE
```

If you haven't run the verification command in this message, you cannot claim it passes.

## In a port

- Read the project's notes for this skill first: `AGENTS.md` says where they are (in the ports, the section "For the shared skills" of `docs/dev.md`). They name the project's own commands, folders and files; where they differ from this skill, they win.
- The gate for a task is the project's full check, not a quick or staged one. Run it and read its last line.
- A task is done only when the definition of done in `AGENTS.md` holds and the task's line on the project's board is met, item by item.
- A behaviour claim needs the behaviour seen: the app run, the test that covers it, or a probe. A build that passes says nothing about how the game plays.
- A claim about the original game needs evidence from the original (REA, a trace, a capture), not memory or a guess from the decompiled code's shape.
- A test run split into parts side by side, to finish sooner, proves something only when every part splits the same order. A test framework that shuffles with a new seed in each process (Catch2 v3 does by default) gives each part its own shuffle, so some tests run twice and others never, and a stale expectation passes. Give every part the same seed (Catch2: `--rng-seed`) or a fixed order, and check that the parts' test lists cover every test once. Go doesn't shuffle by itself; there, split by package.
- An old result is no evidence. `go test` prints `ok ... (cached)` for a test that passed before, and doesn't notice when a file outside the module has changed, such as the player's copy or a recording: use `-count=1`. It also says `ok` when every test was skipped and when `-run` matched none: `-v` shows which ran. xUnit.net says success for both too: read its `Total:` and `Skipped:`.
- A test that checks many things proves something only when it says how many. Compare the number with the one you know, not with "more than none".
- A check in a pipe or before an `echo` has the exit status of the last command. Print the check's own.
- Check a build's exit status before running what it built. A failed build leaves the old test programs in place, and they pass; reading its output for "error" misses that.

## The Gate Function

```text
BEFORE claiming any status or expressing satisfaction:

1. IDENTIFY: What command proves this claim?
2. RUN: Execute the FULL command (fresh, complete)
3. READ: Full output, check exit code, count failures
4. VERIFY: Does output confirm the claim?
   - If NO: State actual status with evidence
   - If YES: State claim WITH evidence
5. ONLY THEN: Make the claim

Skip any step = lying, not verifying
```

## Common Failures

| Claim | Requires | Not Sufficient |
| --- | --- | --- |
| Tests pass | Test command output: 0 failures | Previous run, "should pass" |
| Linter clean | Linter output: 0 errors | Partial check, extrapolation |
| Build succeeds | Build command: exit 0 | Linter passing, logs look good |
| Bug fixed | Test original symptom: passes | Code changed, assumed fixed |
| Regression test works | Red-green cycle verified | Test passes once |
| Agent completed | VCS diff shows changes | Agent reports "success" |
| Requirements met | Line-by-line checklist | Tests passing |

## Red Flags - STOP

- Using "should", "probably", "seems to"
- Expressing satisfaction before verification ("Great!", "Perfect!", "Done!", etc.)
- About to commit, merge or push without verification
- Trusting agent success reports
- Relying on partial verification
- Thinking "just this once"
- Tired and wanting work over
- **ANY wording implying success without having run verification**

## Rationalization Prevention

| Excuse | Reality |
| --- | --- |
| "Should work now" | RUN the verification |
| "I'm confident" | Confidence ≠ evidence |
| "Just this once" | No exceptions |
| "Linter passed" | Linter ≠ compiler |
| "Agent said success" | Verify independently |
| "I'm tired" | Exhaustion ≠ excuse |
| "Partial check is enough" | Partial proves nothing |
| "Different words so rule doesn't apply" | Spirit over letter |

## Key Patterns

Tests:

```text
✅ [Run test command] [See: 34/34 pass] "All tests pass"
❌ "Should pass now" / "Looks correct"
```

Regression tests (TDD Red-Green):

```text
✅ Write → Run (pass) → Revert fix → Run (MUST FAIL) → Restore → Run (pass)
❌ "I've written a regression test" (without red-green verification)
```

Revert the fix by editing its lines back by hand, and restore them the same way. Don't undo it with `git checkout`, `git restore` or `git reset --hard`, which throw away uncommitted work, or with `git stash`, which also hides the new test and every other uncommitted change. Unstaging with `git reset -- <paths>` is fine: it keeps the changes.

Build:

```text
✅ [Run build] [See: exit 0] "Build passes"
❌ "Linter passed" (linter doesn't check compilation)
```

Requirements:

```text
✅ Re-read the board line → Create checklist → Verify each → Report gaps or completion
❌ "Tests pass, phase complete"
```

Agent delegation:

```text
✅ Agent reports success → Check VCS diff → Verify changes → Report actual state
❌ Trust agent report
```

## When To Apply

ALWAYS before:

- ANY variation of success/completion claims
- ANY expression of satisfaction
- ANY positive statement about work state
- Committing, merging, task completion
- Moving to next task
- Delegating to agents

Rule applies to:

- Exact phrases
- Paraphrases and synonyms
- Implications of success
- ANY communication suggesting completion/correctness
