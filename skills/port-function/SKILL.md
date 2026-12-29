---
name: port-function
description: Port one function of an original game's program to its port. Use when a task ports game logic from the original binary: decompile it with REA, rewrite it in the port's language and style, test it.
---

# Port a function from the original

Read the project's notes for this skill first: `AGENTS.md` says where they are (in the ports, the section "For the shared skills" of `docs/dev.md`). They name the original program and where the player's copy is unpacked, the git-ignored folder for analysis, where each kind of code goes, the comment that names an address, the check and the board. Everything REA and Ghidra produce stays in that git-ignored folder; decompiler output never goes into the repository, a commit message or a doc.

1. Understand it. Open the program with REA (`open_binary`; a saved Ghidra checkpoint brings back earlier names). Read the function's pseudo-code, and its assembly where the pseudo-code is unclear. Follow callers and callees until you know what it does, when it runs and which state it reads and writes.
2. Name what you learned in Ghidra (functions, globals, struct fields), so the next session starts from it.
3. Place it where the project's notes say: the game's rules apart from files, the screen, the clock and the operating system, so that they can be tested with plain values.
4. Write it as clean code in the project's style (`AGENTS.md`): our own names and structure, not the decompiler's. Keep the original's constants and order of operations where they shape how the game plays; a cleaner structure is fine when the game plays the same. Note the source in a comment, as the project writes it (`// Original: 0x401000, save write`). Note an intended difference from the original in a comment too. Where the language counts differently from the original's compiler, write what the original does:
   - **Widths:** an old program counts in 16 or 32 bits and wraps around. Give the value that type where it can overflow; Go's `int` has 64 bits on today's computers. In C++ a signed overflow is undefined, so wrap in an unsigned type.
   - **Shifts:** an x86 processor uses only the lowest five bits of the count, so shifting by 33 shifts by 1. Go shifts everything out, which leaves 0, or -1 for a negative number shifted to the right, and in C++ it is undefined. Where the count can reach 32, write what the processor does: `x >> (n & 31)`.
   - **Division** of whole numbers cuts towards zero in C, C++ and Go alike, but an arithmetic shift to the right rounds down: the two differ for negative numbers.
   - **Decimals:** first see whether the original uses them at all. Money is often in whole units. Where it does, keep its rounding: which values it stores as `float`, `double` or in the processor's 80 bits.
5. Test it, the test's file mirroring the source's: the normal case and the edge cases the original's code handles. Where a reference from the original exists (a recording, the original's code run in an emulator), compare with it. Tests that need the player's files skip when they are absent.
6. Run the project's full check until it passes.
7. Update the board: what was ported (address, class and function), what is still unclear, the next step. Only a lasting fact about the original goes into the project's docs about the original.
