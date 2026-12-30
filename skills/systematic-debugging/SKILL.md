---
name: systematic-debugging
description: Use when encountering any bug, test failure, crash, build failure, or behaviour that differs from the original game, before proposing fixes
license: MIT
---

# Systematic Debugging

## Overview

**Core principle:** ALWAYS find root cause before attempting fixes. Symptom fixes are failure.

**Violating the letter of this process is violating the spirit of debugging.**

## The Iron Law

```text
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```

If you haven't completed Phase 1, you cannot propose fixes.

## When to Use

Use for ANY technical issue:

- Test failures
- Crashes, and reports of a sanitizer or the race detector
- Unexpected behavior, including the port playing differently from the original
- Performance problems
- Build failures
- Platform differences (macOS, iOS, Windows, Linux, Android)

**Use this ESPECIALLY when:**

- Under time pressure (emergencies make guessing tempting)
- "Just one quick fix" seems obvious
- You've already tried multiple fixes
- Previous fix didn't work
- You don't fully understand the issue

**Don't skip when:**

- Issue seems simple (simple bugs have root causes too)
- You're in a hurry (rushing guarantees rework)
- Someone wants it fixed NOW (systematic is faster than thrashing)

## The Four Phases

You MUST complete each phase before proceeding to the next.

### Phase 1: Root Cause Investigation

**BEFORE attempting ANY fix:**

1. **Read Error Messages Carefully**
   - Don't skip past errors or warnings
   - They often contain the exact solution
   - Read stack traces completely
   - Note line numbers, file paths, error codes

2. **Reproduce Consistently**
   - Can you trigger it reliably?
   - What are the exact steps?
   - Does it happen every time?
   - If not reproducible → gather more data, don't guess

3. **Check Recent Changes**
   - What changed that could cause this?
   - Git diff, recent commits
   - New dependencies, config changes
   - Environmental differences

4. **Gather Evidence in Multi-Component Systems**

   **WHEN system has multiple components (configure → compile flags → link → run, or input → simulation → rendering):**

   **BEFORE proposing fixes, add diagnostic instrumentation:**

   ```text
   For EACH component boundary:
     - Log what data enters component
     - Log what data exits component
     - Verify environment/config propagation
     - Check state at each layer

   Run once to gather evidence showing WHERE it breaks
   THEN analyze evidence to identify failing component
   THEN investigate that specific component
   ```

   **Example (a CMake build that behaves differently than expected; `<build>` is a build folder, `<program>` the game):**

   ```bash
   # Layer 1: configure: which options did CMake keep in the cache?
   cmake -N -LA <build> | grep -E '<PROJECT>_|CMAKE_BUILD_TYPE'

   # Layer 2: compile: which flags reached this one file?
   grep -o '"command": "[^"]*<File>.cpp[^"]*"' <build>/compile_commands.json

   # Layer 3: link: which static libraries and dynamic ones?
   grep -o '[^ ]*\.a' <build>/build.ninja | sort -u
   otool -L <build>/<program>

   # Layer 4: run: what does the program log? (a window stays open: timeout ends it)
   timeout 10 <build>/<program> 2>&1 | head -50
   ```

   In Go the program itself says how it was built, and with which modules: `go version -m <program>`. In C#, `dotnet build -v:diag` shows every setting and command, and `dotnet package list --include-transitive` the packages.

   **This reveals:** Which layer fails (option set → configure ✓, configure → compile flags ✗)

5. **Trace Data Flow**

   **WHEN error is deep in call stack:** see "Tracing Back" below.

   **Quick version:**

   - Where does bad value originate?
   - What called this with bad value?
   - Keep tracing up until you find the source
   - Fix at source, not at symptom

### Phase 2: Pattern Analysis

**Find the pattern before fixing:**

1. **Find Working Examples**
   - Locate similar working code in same codebase
   - What works that's similar to what's broken?

2. **Compare Against References**
   - If implementing pattern, read reference implementation COMPLETELY
   - Don't skim - read every line
   - Understand the pattern fully before applying
   - In a port the main reference is the original game. When the port behaves differently from the original, read the original's function with REA and compare it line by line with ours before changing anything (the `port-function` skill). Its constants and order of operations shape how the game plays.

3. **Identify Differences**
   - What's different between working and broken?
   - List every difference, however small
   - Don't assume "that can't matter"

4. **Understand Dependencies**
   - What other components does this need?
   - What settings, config, environment?
   - What assumptions does it make?

### Phase 3: Hypothesis and Testing

**Scientific method:**

1. **Form Single Hypothesis**
   - State clearly: "I think X is the root cause because Y"
   - Write it down
   - Be specific, not vague

2. **Test Minimally**
   - Make the SMALLEST possible change to test hypothesis
   - One variable at a time
   - Don't fix multiple things at once

3. **Verify Before Continuing**
   - Did it work? Yes → Phase 4
   - Didn't work? Form NEW hypothesis
   - DON'T add more fixes on top
   - Undo a failed attempt by editing it back by hand. The task's work is usually uncommitted, so never undo with `git checkout`, `git restore`, `git reset --hard` or `git stash`

4. **When You Don't Know**
   - Say "I don't understand X"
   - Don't pretend to know
   - Ask for help
   - Research more

### Phase 4: Implementation

**Fix the root cause, not the symptom:**

1. **Create Failing Test Case**
   - Simplest possible reproduction
   - A test in the project's test suite if the code can be tested there; a probe script in the session scratchpad if not
   - MUST have before fixing
   - Fixing a ported function is still a fix: the failing test comes first, with its expected value taken from the original (REA, a measurement, constants from a trace), not from our code. `port-function`'s order (rewrite, then test) is for porting new code
   - A regression test at an existing public function needs no confirmation of its seam; `tdd`'s seam rule is for new interfaces
   - The `tdd` skill describes writing a test that fails first

2. **Implement Single Fix**
   - Address the root cause identified
   - ONE change at a time
   - No "while I'm here" improvements
   - No bundled refactoring

3. **Verify Fix**
   - Test passes now?
   - No other tests broken? Run the project's full check
   - Issue actually resolved?
   - Use the `verification-before-completion` skill before claiming success

4. **If Fix Doesn't Work**
   - STOP
   - Count: How many fixes have you tried?
   - If < 3: Return to Phase 1, re-analyze with new information
   - **If ≥ 3: STOP and question the architecture (step 5 below)**
   - DON'T attempt Fix #4 without architectural discussion

5. **If 3+ Fixes Failed: Question Architecture**

   **Pattern indicating architectural problem:**

   - Each fix reveals new shared state/coupling/problem in different place
   - Fixes require "massive refactoring" to implement
   - Each fix creates new symptoms elsewhere

   **STOP and question fundamentals:**

   - Is this pattern fundamentally sound?
   - Are we "sticking with it through sheer inertia"?
   - Should we refactor architecture vs. continue fixing symptoms?

   **Discuss with the user before attempting more fixes.**

   This is NOT a failed hypothesis - this is a wrong architecture.

## Tracing Back

Trace backward through the call chain until you find the original trigger, then fix it there. Read the project's notes for this skill first: `AGENTS.md` says where they are (in the ports, the section "For the shared skills" of `docs/dev.md`). They name the project's own commands, folders and files; where they differ from this skill, they win.

In C++:

- **Crash or bad access:** build and run with AddressSanitizer and UBSan, where the project has such a build. Its report has the stack of the bad access and of the allocation; read both. A program started by hand needs `UBSAN_OPTIONS=print_stacktrace=1` (without it UBSan prints only the file and line) and `ASAN_OPTIONS=detect_stack_use_after_return=1` (without it a pointer to a local variable of a function that has returned goes unnoticed on macOS).
- **Leak:** LeakSanitizer does not work on Apple Silicon: `ASAN_OPTIONS=detect_leaks=1` stops the program at once. Run a debug build under Apple's tool instead: `leaks --atExit -- <program>`.
- **Wrong value:** run under LLDB in batch mode, which works from a shell. `-o` commands run in order, also after a breakpoint stop: `lldb --batch -o 'breakpoint set -f <File>.cpp -l 16' -o run -o 'bt 5' -o 'frame variable' -o kill -o quit -- <tests>`. For a crash, `-k` commands run only if the program crashes: `lldb --batch -o run -k 'bt all' -k quit -- <program>`. On Apple Silicon the registers are `pc`, `sp`, `x0`..., not x86 names.

In Go:

- **Crash:** a panic prints the stack of the goroutine it happened in, with file and line; read down to the first line of our own code. `GOTRACEBACK=all` adds the other goroutines.
- **It hangs:** `kill -QUIT <pid>` ends the program and prints what every goroutine was doing. In a test, `-timeout 10s` does the same.
- **It goes wrong only sometimes:** run the tests with `-race`. It finds what two goroutines do to the same value without a lock, such as the game and the sound device's own goroutine, but only in code that ran. Then `-count=20`, and `-shuffle=on` for a test that leans on an earlier one.
- **It fails only after other tests:** run it alone, then after each of the others by turns (`-run 'TestThat|TestThis'`), before believing in chance.
- **Wrong value:** a test with the inputs that matter and `t.Logf` is usually quicker than a debugger. Go's own debugger is Delve (`dlv test`).

With Ebitengine, all seen in one port:

- **The game ends by itself** on a computer without a sound device: Ebitengine's `audio` returns the error from the game's loop. The kit's Go stack plays on Oto with a mixer of its own instead.
- **Colors are too strong on a Mac:** ask for sRGB (`RunGameOptions.ColorSpace`).
- **The picture stands still although the game goes on:** macOS gives a window that is covered no new pictures. Look at the state or the log before looking for a hang.
- **No window in Wine on a Mac:** Wine has no Direct3D there that Ebitengine can use. Let the tests on the Mac drive the Windows program and draw for it (`headless`), and look at the window on a real Windows.
- **A panic, "cannot be called before the game starts":** a test read a point of an image before its hidden window was there.

In C#:

- **Crash:** an exception that nobody catches prints its stack, with file and line where the program holds its debug information (`DebugType` `embedded`). One that leaves a function called by SDL ends the program at once.
- **It hangs:** `dotnet tool exec -y dotnet-stack -- report -p <pid>` prints what every thread is doing, without installing anything.
- **The build changed nothing:** `dotnet <file>.dll` starts what was built last; only `dotnet run` builds first.
- **It works here, but the built app ends at its start:** what nobody seems to use is cut away (`PublishTrimmed`, and always on a real iPhone). Try the app as it is built for the player, not only `dotnet run`. Seen in one port: the code named nothing of iOS, so .NET's library for it was cut away, and the app ended before its first line, though the build said nothing.
- **Slow on an iPhone:** without `-c Release` the code is read line by line there.

With SDL3 on phones, seen in one port:

- **The game goes on while a phone shows something else:** `SDL_EVENT_WILL_ENTER_BACKGROUND` and its like never come into the queue. SDL only calls those who watch for them (`SDL_AddEventWatch`). A test that pushes them into the queue by hand proves nothing, and SDL's event log shows them all the same.

In all of them:

- **No debugger at hand:** log at the boundary (with `SDL_Log` in an SDL program, `log` in Go, `Console.Error` in C#) or with the test framework's own (Catch2's `INFO`/`CAPTURE`, `t.Logf`), before the operation that fails, with the inputs that matter. A Windows program built without a console writes its log nowhere. Remove the logging before the commit.
- **Port differs from the original:** find the first value that differs. Compare the same function's inputs and outputs in the port and in the original (a trace or a capture, the board says which exist), then walk back from there.

## Red Flags - STOP and Follow Process

If you catch yourself thinking:

- "Quick fix for now, investigate later"
- "Just try changing X and see if it works"
- "Add multiple changes, run tests"
- "Skip the test, I'll manually verify"
- "It's probably X, let me fix that"
- "I don't fully understand but this might work"
- "Pattern says X but I'll adapt it differently"
- "Here are the main problems: [lists fixes without investigation]"
- Proposing solutions before tracing data flow
- **"One more fix attempt" (when already tried 2+)**
- **Each fix reveals new problem in different place**

**ALL of these mean: STOP. Return to Phase 1.**

**If 3+ fixes failed:** Question the architecture (see Phase 4, step 5)

## The User's Signals You're Doing It Wrong

**Watch for these redirections:**

- "Is that not happening?" - You assumed without verifying
- "Will it show us...?" - You should have added evidence gathering
- "Stop guessing" - You're proposing fixes without understanding
- "Ultra-think this" - Question fundamentals, not just symptoms
- "We're stuck?" (frustrated) - Your approach isn't working

**When you see these:** STOP. Return to Phase 1.

## Common Rationalizations

| Excuse | Reality |
| --- | --- |
| "Issue is simple, don't need process" | Simple issues have root causes too. Process is fast for simple bugs. |
| "Emergency, no time for process" | Systematic debugging is FASTER than guess-and-check thrashing. |
| "Just try this first, then investigate" | First fix sets the pattern. Do it right from the start. |
| "I'll write test after confirming fix works" | Untested fixes don't stick. Test first proves it. |
| "Multiple fixes at once saves time" | Can't isolate what worked. Causes new bugs. |
| "Reference too long, I'll adapt the pattern" | Partial understanding guarantees bugs. Read it completely. |
| "I see the problem, let me fix it" | Seeing symptoms ≠ understanding root cause. |
| "One more fix attempt" (after 2+ failures) | 3+ failures = architectural problem. Question pattern, don't fix again. |

## Quick Reference

| Phase | Key Activities | Success Criteria |
| --- | --- | --- |
| **1. Root Cause** | Read errors, reproduce, check changes, gather evidence | Understand WHAT and WHY |
| **2. Pattern** | Find working examples, compare with the original | Identify differences |
| **3. Hypothesis** | Form theory, test minimally | Confirmed or new hypothesis |
| **4. Implementation** | Create test, fix, verify | Bug resolved, tests pass |

## When Process Reveals "No Root Cause"

If systematic investigation reveals issue is truly environmental, timing-dependent, or external:

1. You've completed the process
2. Document what you investigated
3. Implement appropriate handling (retry, timeout, error message)
4. Add logging for future investigation

**But:** 95% of "no root cause" cases are incomplete investigation.
