---
name: feel-check
description: Compare how a port plays with the original, item by item on the project's measured feel list (speeds, timings, handling, opponents, camera, menu timing). Use after changing physics, input, AI, camera or timing, and at the end of a game-core phase.
---

# Check the port's feel against the original

The goal is a game that feels like the original, responsive and never sluggish, not one with identical numbers. Read the project's notes for this skill first: `AGENTS.md` says where they are (in the ports, the section "For the shared skills" of `docs/dev.md`). They say where the feel list is, with how each item was measured in the original and its tolerance, and which tests measure the port.

1. Read the feel list, the measuring method and the tolerances. If the project has none yet, the check can't run: say so and stop. A feel list comes from measuring the running original first.
2. Run the port's feel tests. They measure each item the same way as in the original, without a window, and print item, original, port and difference; a row out of tolerance says so. Rows that need the player's copy or local recordings skip without them. A new item gets its row there.
3. Run them on every platform at hand: the platforms must not drift apart from each other.
4. A length that is off by a little, always to the same side, often comes from the loop. Choose the updates a second so that the original's step is a whole number of them: a step of 40 ms is 4 updates of 100 a second, but 2.4 of 60. Then no rest is carried along, and a test counts steps exactly. In a loop that turns real time into steps (`cpp-sdl3`, `csharp-sdl3`), the step itself has the original's length.
5. For an item out of tolerance, find the cause in the ported logic before touching numbers. A tuning factor that exists only to hit a number needs the user's OK.
6. Write the results on the board. The user's own play is the final judge: ask for it at the end of a phase.
