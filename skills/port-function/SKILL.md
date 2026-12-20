---
name: port-function
description: Port one function of an original game's program to its port. Use when a task ports game logic from the original binary: decompile it with REA, rewrite it in the port's language and style, test it.
---

# Port a function from the original

Read the project's notes for this skill first: `AGENTS.md` says where they are (in the ports, the section "For the shared skills" of `docs/dev.md`). They name the original program and where the player's copy is unpacked, the git-ignored folder for analysis, where each kind of code goes, the comment that names an address, the check and the board. Everything REA and Ghidra produce stays in that git-ignored folder; decompiler output never goes into the repository, a commit message or a doc.

1. Understand it. Open the program with REA (`open_binary`; a saved Ghidra checkpoint brings back earlier names). Read the function's pseudo-code, and its assembly where the pseudo-code is unclear. Follow callers and callees until you know what it does, when it runs and which state it reads and writes.
2. Name what you learned in Ghidra (functions, globals, struct fields), so the next session starts from it.
3. Place it where the project's notes say: the game's rules apart from files, the screen and the operating system, so that they can be tested with plain values.
4. Write it as clean code in the project's style (`AGENTS.md`): our own names and structure, not the decompiler's. Keep the original's constants and order of operations where they shape how the game plays; a cleaner structure is fine when the game plays the same. Note the source in a comment, as the project writes it (`// Original: 0x401000, save write`). Note an intended difference from the original in a comment too.
5. Test it, the test's file mirroring the source's: the normal case and the edge cases the original's code handles. Where a reference from the original exists (a recording, the original's code run in an emulator), compare with it. Tests that need the player's files skip when they are absent.
6. Run the project's full check until it passes.
7. Update the board: what was ported (address, class and function), what is still unclear, the next step. Only a lasting fact about the original goes into the project's docs about the original.
