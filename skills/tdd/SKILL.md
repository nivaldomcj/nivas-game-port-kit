---
name: tdd
description: Test-driven development. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests. Not for porting a function of the original game, which follows the port-function skill's order.
license: MIT
---

# Test-Driven Development

TDD is the red → green loop. This skill is the reference that makes that loop produce tests worth keeping: what a good test is, where tests go, the anti-patterns, and the rules of the loop. Every section applies on every cycle: consult them before and during the loop, not after.

When exploring the codebase, use the names the project already uses (in a port, the original game's own terms, as its docs write them) so test names and interface vocabulary match, and respect `docs/decisions.md` in the area you're touching.

## In a port

- Read the project's notes for this skill first: `AGENTS.md` says where they are (in the ports, the section "For the shared skills" of `docs/dev.md`). They name the project's own commands, folders and files; where they differ from this skill, they win.
- Tests mirror the source folders, one test file for each source file. Where the build lists its files instead of globbing (CMake can), a new test file goes into that list, or a new test never runs and the red step shows nothing. Where running the tests doesn't build them, build first. Go does both by itself, but reports a run that found no test as a success: see the new test's name in the output of `go test -v` once. In C# `dotnet run --project tests` builds first, and a filter that matches nothing is a success there too.
- Keep the game's rules in a library that sees no platform layer (no SDL or Ebitengine, no files, no clock), so they are tested with plain values: frame times, inputs, states.
- What is seen and clicked can be tested too, without a window: start the game in the test, give it a number of updates and clicks, and look at points of its picture. The Go stack brings a package for it (`headless`); the C# one draws in memory (`Canvas.InMemory`). Compare whole pictures by script, and count how many were compared: a loop over files that aren't there passes without having looked at one.
- Tests that need the original game's files read them from the player's git-ignored copy at test time and skip when it is absent. Never commit such files as fixtures; from a capture or trace of the original take only constants, never the data.
- Where the simulation must give the same results on every platform, compare exactly for integers, hand-computed values and golden values recorded from our own simulation (a recording guards against drift between platforms; it is not a recomputation, so it isn't tautological). Use a tolerance for values measured in the original game: the port's numbers may differ from the original's.

## What a good test is

Tests verify behavior through public interfaces, not implementation details. Code can change entirely; tests shouldn't. A good test reads like a specification: "a stalled frame runs at most the tick cap" tells you exactly what capability exists, and it survives refactors because it doesn't care about internal structure.

See [tests.md](tests.md) for examples and [mocking.md](mocking.md) for mocking guidelines.

## Seams: where tests go

A **seam** is the public boundary you test at: the interface where you observe behavior without reaching inside. Tests live at seams, never against internals.

**Test only at pre-agreed seams.** Before writing any test, write down the seams under test and confirm them with the user. No test is written at an unconfirmed seam. You can't test everything, so agreeing the seams up front is how testing effort lands on the critical paths and complex logic instead of every edge case. This is for new interfaces: a regression test at an existing public function, or a test the task's board line already names, needs no confirmation.

Ask: "What's the public interface, and which seams should we test?" Give each proposed seam a one-line note on what it catches and what it misses.

## Anti-patterns

- **Implementation-coupled**: mocks internal collaborators, tests private members, or verifies through a side channel (reading a file's bytes instead of loading it back through the interface). The tell: the test breaks when you refactor but behavior hasn't changed.
- **Tautological**: the assertion recomputes the expected value the way the code does (`Add(a, b) == a + b`, a table derived by hand the same way, a constant asserted equal to itself), so it passes by construction and can never disagree with the code. Expected values must come from an independent source of truth: a known-good literal, a worked example, the spec, or a value measured in the original game.
- **Mock drift**: a boundary fake returns, throws or writes something the real dependency never would, so the test passes against behaviour that doesn't exist. Take the fake's behaviour from an independent source of truth too: constants taken from a capture of the original (never the capture itself), the dependency's documentation, a contract test.
- **Horizontal slicing**: writing all tests first, then all implementation. Bulk tests verify _imagined_ behavior: you test the _shape_ of things rather than user-facing behavior, the tests go insensitive to real changes, and you commit to test structure before understanding the implementation. Work in **vertical slices** instead: one test → one implementation → repeat, each test a **tracer bullet** that responds to what the last cycle taught you.

## Rules of the loop

- **Red before green.** Write the failing test first, see it fail, then write only enough code to pass it. Don't anticipate future tests or add speculative features.
- **One slice at a time.** One seam, one test, one minimal implementation per cycle.
- **Refactor while green.** Clean up after a slice passes, with the tests still passing. The agent review (the `review` skill) runs once per task, not per cycle.
