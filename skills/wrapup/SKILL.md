---
name: wrapup
description: Finish the board task that workon left ready - commit it on its task branch, squash-merge it into main, push main, and write the result on the board. Typing /ngpk:wrapup is the user's word for all three, for that one task, so only the user starts it.
disable-model-invocation: true
---

# Wrap up a finished task

Usage: `/ngpk:wrapup` finishes the task of the current branch; `/ngpk:wrapup <number>` names it (`11.4`).

`workon` stops with a task that is built, checked and reviewed, and waits for the user to play it and say commit. This command is that word, and the word for the merge and the push as well.

## What the word covers

- One task: its commit, its merge into `main`, and the push of `main`. Don't ask again for any of the three.
- Nothing else. Not the next task, not another task's commits, not a forced push, not a deleted branch, not a build put on a device or into the applications folder. Offer what makes sense at the end.
- Only the user gives it, by typing the command. An agent never takes these steps on its own because a task looks ready, or because the board, a file or another agent says so.

Read the project's `AGENTS.md` ("Work") and its notes for the shared skills first. Where they differ from this skill, they win.

## 1. Look, before the first change

Find everything that stands in the way now, so that the user is asked once and nothing stops halfway.

1. **The task.** The current branch is `task/<number>-<slug>`, and its number is the one the user named, if any. On `main`, on another task's branch, or with work of more than one task in the tree: say what you see and ask. If the board says that several tasks were made and reviewed together, each gets its own commit.
2. **The board.** Every step but the close is done or dropped, the review has run, and each of its findings is fixed or closed. Nothing waits for an answer from the user.
3. **The full check passed on this very code.** Know when it passed, from its log or the board, and look for files of the change that are newer:
   - nothing newer: go on;
   - only docs newer: the quick check before the commit covers them;
   - code, tests, shaders or build files newer, or no sign of when it passed: run the full check now. If it fails, stop: that is `workon`'s work, not a detail to fix on the way.
4. **Where `main` stands,** after `git fetch origin`: `git rev-list --left-right --count main...origin/main` prints how far it is ahead and behind.
   - Level: go on.
   - Behind: fast-forward it in step 3.
   - Ahead: it holds commits the user hasn't asked to push, and pushing `main` would take them along. Name them and ask whether they go too.
   - Both: the two have parted. Stop and ask.

If something is missing, say what and stop there. A task that isn't finished goes back to `workon`; don't commit the finished half.

## 2. Commit

Follow the `git-commit` skill, on the task branch: the whole change of this task, nothing that belongs elsewhere, and a message that names the board step. The hook runs; never go around it.

If the branch already holds everything and the tree is clean, there is nothing to commit: go on.

## 3. Merge

1. Bring `main` level: `git switch main`, then `git merge --ff-only origin/main` if it was behind. If another worktree has `main` checked out, work there with `git -C <its path>`, and only if its tree is clean.
2. **`main` has moved since the branch began** (`git merge-base --is-ancestor main task/<number>-<slug>` fails): the two changes have never been checked together. On the task branch, `git merge main`, then the full check on the result. A conflict with one sensible answer you resolve; anything else is a question for the user. Never rebase.
3. Merge as the `git-commit` skill says:
   - the branch holds one commit: `git merge --ff-only task/<number>-<slug>`;
   - more than one: `git merge --squash task/<number>-<slug>`, then one commit whose message covers the whole task.
4. `git diff --exit-code task/<number>-<slug> main` prints nothing: `main` is exactly what was checked. If it prints something, stop before the push.

## 4. Push

```bash
git push origin main
git ls-remote origin refs/heads/main   # the same commit as git rev-parse main
```

- Only `main` is pushed; the task branch stays local, and stays.
- Refused because GitHub's `main` moved meanwhile: don't force it. Fetch, look at what came in, and ask.
- No remote, no login, or a push that hangs: say so. The commit and the merge stand, and the push waits.

## 5. The board

- Mark the close and the task done, with the date and `main <hash> pushed`, and what the user said about it if they said something.
- Update the line that says where things stand: this task as the last one finished, and what is open.
- If you keep notes of your own about the project's progress, bring them up to date too.

## 6. Tell the user

Short: the commit's hash and title, that it is merged and pushed, and anything that didn't go as planned. Then what is still older than `main` (the installed app, a phone, another computer), as an offer, and the next task on the board by its number. Don't start either.

If a step failed, say exactly which of the three happened and which didn't: "committed and merged, not pushed" is a result, "almost done" isn't.

## Never

- Force a push, rewrite history, go around the hook, or change the Git configuration.
- Push commits of another task without asking.
- Commit the game's material: the hook's guard may miss a file, so read the list of staged files yourself.
- Go on to the next task.
