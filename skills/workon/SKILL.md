---
name: workon
description: Take one task of a port's board from its number to a change that is built, tested, checked and reviewed, waiting for the user to play it and say commit. Splits the task into numbered steps first if the board has none; with --split it only splits. Use when the user types /ngpk:workon <number> or /ngpk:workon --split <number>, or asks in words to work on or split a board task by its number.
argument-hint: "[--split] <number>"
---

# Work on a board task

Usage: `/ngpk:workon <number>` works on a task of the board until it is ready for the user; `/ngpk:workon --split <number>` only splits it into steps. `<number>` is a task (`11.4`) or one of its steps (`11.4.2`); `next` means the task the board names as the next one.

The other skills of this kit each do one kind of work. This one runs a whole task through them: what to read, how to split, which skill each step follows, when to ask the user, and where to stop.

## Read first, every time

- The project's `AGENTS.md`: its rules for work, code and docs, its definition of done, the branch names. Where they differ from this skill, they win.
- The local notes it names (in the ports `AGENTS.local.md`): which machines may be used for what, and how.
- The board (in the ports `TODO.md`): the task's line and its steps, the lines that say where things stand ("Now"), and the decisions and open points that name the task or its subject.
- The project's notes for the shared skills (in the ports `docs/dev.md`, "For the shared skills"): the full check, the builds, the test programs, the references.
- The docs the task touches. In the ports: `docs/original.md` for how the original works, `docs/formats.md` for its files, `docs/decisions.md` for what was decided and why. A task that overturns an earlier decision says so where it records its own.

A task line can be days old. Check what it claims (where the code is, what a function does, a measurement) against the code before building on it.

## Find the task

- No such line on the board: say so and stop.
- Marked done or dropped: say so and stop. A done task isn't reopened without the user.
- Another task still open in the tree (uncommitted work, a task branch not merged): say which, and ask before starting this one.
- A step's number (`11.4.2`): work on that step alone, on its task's branch. Its earlier steps are done, or the board says why they don't need to be.
- Never start a task the user didn't name, and never go on to the next one by yourself.

## Split

A task without steps on the board is split before any code, even when it looks small: the split is where its questions come out. A task that already has steps keeps them. Ladder numbers are never renumbered: a step found missing on the way gets the next free number, and a step no longer needed is marked "dropped", with the reason. With `--split` on a task that is already split, show its steps, say whether any look missing, and stop.

1. **Learn enough to split well,** changing nothing. Read the code the task touches and the docs. Where the task concerns the original, look at the original as the `port-function` skill does; what REA and Ghidra produce stays in the project's git-ignored analysis folder.
2. **Write the steps in the board's form:** indented under the task, one line each, numbered `<number>.1`, `<number>.2`… in the order they will be done. Each step:
   - ends in one result that can be seen or tested: a test that fails first and then passes, a measurement with its numbers, a picture, a decision written down;
   - fits easily within one session;
   - says what it changes and how it will be known to be done;
   - names who must be there when it needs the user (a machine to start, a screen to plug in, a game to play, a license, a choice).
3. **The usual shape,** which the board's finished tasks show:
   - a step that finds out what isn't known yet (how the original does it, how a library behaves), when something isn't;
   - a step for the reference or the failing test;
   - the steps of the change, smallest first, each with its tests;
   - measurements on the platforms the change touches;
   - always a last step, **Close**: the full check, the `review` skill and its fixes, the board, the user plays or looks at the result, and the commit when the user says.
4. **Ask the user only what only the user can answer:** what the player will see or hear, a trade-off between platforms, anything the board's decisions don't settle. Ask all of it at once, each question with a recommended answer. Write the answers on the task's line with the date, in the user's words. Don't ask what the code, the docs or a measurement can answer.
5. **Put the steps on the board** and update the line that says where things stand. With `--split`, stop here. Show the steps in a short list, with the answers to any questions, and change nothing else: no branch, no code.

## Work

1. **Branch.** From `main` with a clean tree, on the branch `AGENTS.md` names (in the ports `task/<number>-<slug>`). After `git fetch`, `main` must not be behind `origin/main`: if it is, fast-forward it (`git merge --ff-only origin/main`). Ahead is fine: it holds a merge the user hasn't asked to push yet, so branch from it and never push it yourself. If the two have parted, ask. A task already under way continues on its own branch.
2. **One step at a time, in order.** For each one:
   - Follow the skill that fits:
     - porting a function of the original: `port-function`;
     - a new behaviour, or a fix outside porting: `tdd` (the test first);
     - a bug, a failing test, a difference from the original: `systematic-debugging` before any fix;
     - shaders, pipelines, anything that talks to SDL3's GPU API: `gpu-shaders` (not for a port that draws with Ebitengine);
     - the simulation's state, whole played games, fingerprints, the same bits on every platform: `simulation-tests`;
     - physics, input, AI, cameras or timing: `feel-check` once the change is in.
   - Prove the step with fresh output (`verification-before-completion`): run the tests it touches, and take the measurement with its numbers.
   - Mark the step done on its own line of the board (one line per step), adding the date and its result: what changed, the numbers, and what was found that later steps need. A later session reads these lines first, so write what it will need, not a diary.
   - When a step turns out wrong or bigger than thought, say so, change the steps on the board (a new number, or one marked dropped) and go on. Ask the user when the change alters what the player gets. The stops in the other skills still hold, such as `systematic-debugging`'s after three failed fixes.
3. **What only the user can do:** starting a machine, plugging in a screen, playing, accepting a license, deciding. Ask with everything else ready, so that the user's part is all that is missing. Meanwhile, do the steps that don't depend on it.
4. **Other machines** are used only as the local notes allow: which ones, which folders, one step at a time where they say so. A fact in the notes that turns out wrong is corrected where it is written.
5. **Lasting facts** go to the docs that `AGENTS.md` names: decisions to `docs/decisions.md`, facts about the original to its docs. Everything else goes on the board.
6. **Long runs** (builds, full checks, measurements) run in the background. Where their parts are independent, split them to run side by side, without overloading the computer.

## Close

The last step follows the definition of done in `AGENTS.md`:

1. Run the full check in the background.
2. At the same time, run the `review` skill on the uncommitted diff. Fix its confirmed findings, each with a test where one can catch it, then run the full check again after the fixes.
3. Write the task's result and what comes next on the board, and update the line that says where things stand.
4. Give the user what to play or look at and where: the built game where the user plays it, pictures, numbers. Say what changed for the player, and what the tests and measurements don't cover.
5. Stop. Don't commit, merge or push until the user says so. `/ngpk:wrapup`, which only the user types, is the word for all three; when the user asks in words, do what the words cover, with the `git-commit` skill.

## Never

- Commit, merge, push or start another task without the user's word.
- Put the game's material, decompiler output or reference data anywhere but the git-ignored folders `AGENTS.md` names, or into a prompt for an outside reviewer.
- Leave the board behind the work. A session that ends in the middle of a task leaves the board saying where it stands and what comes next.
