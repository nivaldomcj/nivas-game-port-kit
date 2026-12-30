---
name: simulation-tests
description: Test a port's game simulation as a whole: played games, recorded fingerprints and the same bits on every platform. Use when adding or changing the simulation's state, when a played game goes differently on two platforms or builds, or when a test needs a whole game.
---

# Test the simulation as a whole

Where the simulation gives the same bits on every platform (`AGENTS.md`), a whole game can be boiled down to one number and compared exactly. Unit tests say what a rule does; these say that nothing else changed and that no build differs. Read the project's notes for this skill first: `AGENTS.md` says where they are (in the ports, the section "For the shared skills" of `docs/dev.md`). They name the parts below in that project.

## The parts

- The game runs without the platform layer, files or real time: advanced once for each tick with the controls held, given the data it asks for.
- A fingerprint of its state stands for everything that decides how the game goes on. Each class with state adds its fields to it.
- A runner turns real time into ticks, controls and loaded data. The app and the tests share it.
- A script of controls, tick by tick, played through the runner at a given frame length, returns one fingerprint of the state before every tick and the screens it came to. A recorded game keeps the expected fingerprints.
- A script that compares builds plays the same games on other processors and systems (another architecture, a simulator, Wine, a container, a virtual phone) and compares their fingerprints. The full check runs it.

## When you add state

1. Add every new field to its class's fingerprint, one by one. Never add raw memory: the gaps between fields hold anything. Leave out only what merely shows (nothing the simulation reads). A field forgotten here is a difference nobody sees.
2. Put tests of simulation code in the test program that builds without the platform layer: it is the one that every other build can run quickly.
3. Extend the recorded game's script so that the new logic runs in it, and check that it does. A recording that never reaches the new code proves nothing.

## When the recorded fingerprint changes

1. Say why before touching the number. Expected: the game's logic, the state or the script changed. Anything else (a refactoring, a compiler update) is a bug: find the first tick that differs by printing the fingerprint at every tick in both versions, then the field.
2. If it is expected, compare the builds first, then record the new number. Never record a number that only one build gives.
3. Never record from a build with a failing unit test.

A recording guards against drift; it doesn't say the game is right. What is right comes from the original: use its measured values with their tolerances (the `feel-check` skill).

## When two builds disagree

In C++ the usual causes are, most likely first: a math function whose result differs between C libraries (`std::sin`, `std::pow`, `std::hypot`: the project's rules say which are allowed), a `<random>` distribution, an uninitialized field, the order of an unordered container or of two calls in one expression, a conversion from a float too large for the integer, a fused multiply-add. Compare tick by tick as above.

In Go they are others, and the first needs no mistake in the code:

- **Decimals.** On arm64 the compiler joins `x*y + z` into one operation that rounds once, on amd64 it doesn't by default. An explicit conversion keeps them apart: `float64(x*y) + z`. Of the `math` package's functions, `Sin`, `Cos`, `Tan`, `Atan`, `Exp`, `Log`, `Pow` and `Hypot` all gave other bits on arm64 than on amd64 (Go 1.27). `Sqrt`, `FMA` and those that only cut, round or compare (`Floor`, `Trunc`, `Round`, `Abs`, `Mod`) gave the same. So look first whether the original's rules can be counted in whole numbers. Many old games do so themselves, and then nothing can differ.
- **The order of a map.** `range` over a map starts somewhere else each time, even in one program on one computer. Keep the state in slices. Sorted keys do too, but `tools/pure` (below) refuses any `range` over a map.
- **A conversion of a decimal that is too large** for the whole number: for an `int32`, arm64 gives the largest value and amd64 the smallest.
- **Goroutines, the clock, `math/rand` without a seed of ours.** The rules use none of them: random numbers are handed in.

In C#, tried with .NET 11 on macOS, Linux and Windows (Wine), ARM and Intel:

- **Functions of `Math`.** `Sin`, `Cos`, `Tan`, `Atan`, `Exp`, `Log` and `Pow` give other bits on macOS, Linux and Windows, because each has its own C library, and on a Mac most of them differ between ARM and Intel too. `x*y + z`, `Sqrt`, `FusedMultiplyAdd`, `Floor`, `Round` and `%` gave the same bits everywhere.
- **Hashes.** `GetHashCode` of a text and `HashCode.Combine` give another number each time the program runs. Nothing that is saved, compared or put in order may come from them.
- **Order.** A `Dictionary` gives its keys in the order they were put in only until one is taken out; then new ones fill the gaps. It was the same everywhere, but nobody promises it. `List.Sort` doesn't keep the order of equal elements, `OrderBy` does.
- **`new Random(seed)`** gave the same numbers everywhere, but the documentation leaves it free to change with a version of .NET. Use the original's generator, or one of your own.

A small program can refuse all of this in the rules' package (`tools/pure` in the kit's Go stack, `tools/Pure` in the C# one, which reads the compiled rules and works with a list of what is allowed), which is better than looking for it afterwards. Rosetta runs a Mac's amd64 tests on Apple's processors: `GOARCH=amd64 go -C src test ./rules`.

## Frame rate

A frame rate must never reach the simulation. The runner turns time into ticks, so anything that depends on real time belongs there and not in the app, where no test sees it. Pictures between two ticks are blended from the last two states, which the drawing only reads. Every tick moves everything that moves, even when it stands still, and a cut (a new camera view, a player put back) jumps instead of blending.

## Test frameworks

Catch2:

- Don't put `SECTION` in a loop: only the first round runs all of them. Use `GENERATE`.
- In a loop, write `CHECK(!x)`, not `CHECK_FALSE(x)`: clang-tidy's analyzer reports Catch2's own code there.
- A test tagged `[.name]` is hidden: it runs only when asked for by its tag. Tests run in random order: give `--order decl` when the order of what they print matters.

Go:

- `go test` runs the tests of a package in the order they are written, and those of several packages at once. `-shuffle=on` finds tests that lean on an earlier one; it prints the seed that repeats the order.
- A played game that needs the player's files calls `t.Skip` without them, and `go test` then says `ok` all the same. Where the full check knows that the files are there, let it say so (an environment variable) and make the skip a failure.
- The race detector makes comparisons with thousands of pictures or ticks ten to twenty times slower and has nothing to find in them. Leave them out under it (a constant in two files, `//go:build race` and `//go:build !race`) and run them once more without it.

xUnit.net (v3, whose tests are a program):

- It ends with success when every test was skipped, and when a filter matched none. `-failSkips` makes a skip a failure, for a check that knows the player's files are there. Read the line with `Total:`.
- Tests of one class run in an order of xUnit's own, the same each time. Classes run side by side unless `xunit.runner.json` says otherwise, which matters for a library that is one for the whole program, such as SDL.
- A thread of your own that throws in a test is reported, and then the program can hang instead of ending: catch on that thread and hand the exception over.

## Next to the original

The strongest reference is the original's own code. Run its functions in a CPU emulator (Unicorn) with stand-ins for what they call, check the emulator against recordings of the running game, and write what it computes into local reference files (never committed: they are made from the game). Tests compare the port with them and skip without them.

- Pairs of ticks, state before and after, make a difference findable: the first pair that differs says where to look. Whole runs show that nothing drifts.
- When a change makes pairs differ, look at the rounding first: which values the original keeps in `double` and which it stores as `float`, and in which order it adds.
- For new code, let the emulator run the original's version and write references for it before porting it.
