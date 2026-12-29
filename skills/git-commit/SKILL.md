---
name: git-commit
description: 'Use this skill when the user asks for a Git commit, or to split changes into more than one commit. Also use it when the user types "/commit" or asks for a conventional commit. The skill examines the diff, stages the related files, writes a Conventional Commits message, and runs git commit. Do not use it when only a commit message is wanted and no commit. Do not use it to push, rebase, or change the commit history.'
license: MIT
compatibility: 'Requires Git. The `--resolved` option of `git add` requires Git 2.56 or later. Older versions use the fallback in step 3.'
---

# Git Commit with Conventional Commits

Make Git commits that follow the [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/) specification. Get the type, the scope, and the summary from the diff. The commit messages are the project's changelog, so every commit says what changed and why.

## When to commit

- Commit only when the user says so. Never commit on your own initiative, even at the end of a task. `/ngpk:wrapup`, typed by the user, says so for one task, and for its merge and the push of `main` too.
- Commit on the task's branch, `task/<number>-<slug>`. If the current branch is not a task branch, stop and ask.
- The one commit made on `main` is a task's squash commit, when the user asks for the merge: on `main`, `git merge --squash task/<number>-<slug>`, then a commit whose message follows the same rules and covers the whole task. A branch that holds exactly one commit is merged with `git merge --ff-only` instead.

## Message Format

```text
<type>(<scope>): <summary>

<body>

<footer>
```

- The scope is optional. Without a scope, write `<type>: <summary>`.
- Write the summary in the imperative mood ("add", not "added" or "adds"), starting in lowercase. Keep the first line at 72 characters or less. Do not put a period at the end.
- The body is required. In one to three short paragraphs, say what changed and why, for a reader who sees only the log. Name the board step at the end (`Board step 4.2.`). Wrap the body at 72 columns, like the earlier commits. Put code names, paths and commands in backticks only when they would be unclear without them.
- Footers: the `Co-Authored-By:` trailer that names the agent's model, as in the recent commits, and `BREAKING-CHANGE:` when it applies. Write it with the hyphen: Git reads only a token without spaces as a trailer, and a `BREAKING CHANGE:` line would also hide the `Co-Authored-By:` trailer in the same paragraph. No issue references (`Closes`, `Fixes`, `Refs`): the project has no issue tracker.
- Write `@` only before a real GitHub login you mean to notify; GitHub notifies the owner of any `@name` in a pushed message.

## Types

Conventional Commits defines only `feat` and `fix`. The other types come from the Angular convention ([`@commitlint/config-conventional`](https://github.com/conventional-changelog/commitlint/tree/master/%40commitlint/config-conventional)).

| Type       | Use it for                                     |
| ---------- | ---------------------------------------------- |
| `feat`     | A new feature                                  |
| `fix`      | A bug fix                                      |
| `docs`     | Documentation only                             |
| `style`    | Formatting only, with no change to the logic   |
| `refactor` | A code change that is not a feature or a fix   |
| `perf`     | A performance improvement                      |
| `test`     | New or changed tests                           |
| `build`    | The build system or the dependencies           |
| `ci`       | The CI configuration                           |
| `chore`    | Other maintenance                              |
| `revert`   | A revert of an earlier commit                  |

## Breaking Changes

Put `!` before the colon, and add a `BREAKING-CHANGE:` footer that says what breaks. Write the token in uppercase, with the hyphen (see Message Format). A breaking change is one that invalidates something a player or developer already has: save files, replays, settings, build presets.

```text
feat(save)!: store the settings in a new format

The old binary layout could not grow. The settings are now a small
text file, read and written by SaveFile. Board step 5.3.

BREAKING-CHANGE: settings saved by earlier builds are not read.
Co-Authored-By: <the agent's model and address, as in the recent commits>
```

## Workflow

### 1. Read the repository rules

Read the "Work" section of `AGENTS.md` and the recent messages with their bodies: `git log -5`. If a repository rule is different from this skill, use the repository rule.

### 2. Examine the changes

```bash
git status --porcelain
git diff --staged
git diff
```

If there are no changes, run the checks at the start of step 3. If they find `MERGE_HEAD`, continue. If not, tell the user what `git status --long` shows. Do not make an empty commit.

### 3. Stage the files

First, check for an operation in progress. Run each command alone. Do not chain them with `&&`. In a subdirectory, run every command in this step as `git -C <root> ...`. `git rev-parse --show-toplevel` prints the root.

```bash
git rev-parse -q --verify --symbolic-full-name MERGE_HEAD
git rev-parse -q --verify --symbolic-full-name CHERRY_PICK_HEAD
git rev-parse -q --verify --symbolic-full-name REVERT_HEAD
git diff --name-only --diff-filter=U --no-relative
git status --long
```

A `rev-parse` command prints a ref name if its operation is in progress. If not, the command prints nothing and exits with status 1. The `git diff` command lists unmerged files. It finds conflicts that have no ref, for example from `git stash pop`. `git status --long` shows the other cases.

**If an operation is in progress or there are unmerged files**, do not unstage files. Do not split the commit. The index holds the result of the operation. If you unstage a file, Git drops the changes of the other side or removes a conflict entry.

- Stop and tell the user if `git status --long` shows "rebase in progress", "You are in the middle of an am session", "Cherry-pick currently in progress", or "Revert currently in progress".
- Run `git status --porcelain=v2`. A line that starts with `u` shows an unmerged file. You can resolve the file only if all these conditions are true:
  - The line starts with `u UU N...` or `u AA N...`.
  - Each mode on the line is `100644`, `100755`, or `000000`.
  - `git diff --no-relative` does not show `Binary files differ` for the file.
- Ask the user how to resolve all other unmerged files. Git cannot find conflict markers in these files. `git add --resolved` and the checks below stage these files without a warning. Stage each of these files only after the user resolves it: `git add -- <path>`.
- With Git 2.56 or later, stage the files that you can resolve with `git add --resolved -- <paths>`.
- With older Git, check those files and stage them:

```bash
git diff --check -- path/to/file1 path/to/file2
git add -- path/to/file1 path/to/file2
```

- Stage the files only if `git diff --check` finds no "leftover conflict marker" line. Ignore whitespace warnings from the other branch.
- Then, with any Git version, run `git diff --name-only --no-relative` and `git ls-files --others --exclude-standard`. They list edits in other files. Skip the files that are still unmerged.
- Show these paths to the user. Ask if they belong to the commit. Stage only the approved paths with `git add -- <paths>`.
- Git quotes some paths, for example paths with non-ASCII characters. `git add` fails for a quoted path. Ask the user about these files.

**If there is no operation and no unmerged file**, put one logical change in each commit. If the staged files contain more than one change, first unstage the files of the other changes. Then stage the files for this change:

```bash
git reset -q -- path/to/other-file1 path/to/other-file2
git add -- path/to/file1 path/to/file2
git add -- src/game/ tests/game/
git add -- '*Test.cpp'   # or '*_test.go'
```

- Put a glob in quotes. Without quotes, the shell expands the glob and does not find the files in subdirectories.
- Do not use `git add -p` or `git add -i`. These commands wait for input from a person.
- Examine the list of staged files with `git diff --staged --name-only`. Never stage what `AGENTS.md` keeps out of the repository (in a port: the original game's files and anything made from them), secrets, or files that only matter on this machine. A pre-commit hook may refuse such material, but don't rely on it.

### 4. Write the message

Get each part from the diff:

- **Type**: The kind of change.
- **Scope**: The module or the area that the change affects (`game`, `app`, `build`, `checks`), or none.
- **Summary**: What changed, in one line.
- **Body**: What changed and why, and the board step.

### 5. Commit

When step 3 finds `MERGE_HEAD`, `CHERRY_PICK_HEAD`, or `REVERT_HEAD`, run `git commit --no-edit` with no paths and no `--cleanup` option. This keeps the message that Git prepared. Do not write a new `-m` message. The message can keep the `Conflicts:` comment lines from Git. Do not remove them.

In all other cases, pass the whole message on standard input:

```bash
git commit -F - <<'EOF'
fix(game): drop the tick backlog after a long stall

A frame that took longer than the tick cap left its whole backlog
pending, so the next frames ran extra ticks and the game jumped
forward. When the cap is hit, only the part that did not make a
whole tick is kept now. Board step 4.1.

Co-Authored-By: <the agent's model and address, as in the recent commits>
EOF
```

Where the project has a pre-commit hook, it runs the project's staged check (the project's notes name it): typically a guard against the original's files, the formatters and the linters. If it fails, Git does not make the commit. Fix the problem, stage the files again, and run the same `git commit` command again.

### 6. Make sure that the commit is correct

```bash
git log -1 --stat --format='%h %G? %s%n%n%b' --first-parent
git status --porcelain
```

`%G?` prints `G` for a good signature. When `git config --get commit.gpgsign` prints `true`, every commit must show `G`: if it shows anything else, or the commit fails because signing fails, stop and tell the user instead of working around it. Where signing isn't configured, `%G?` prints `N`, and that is fine.

## Safety Rules

- Do not change the Git configuration, and do not pass `-S`, `--gpg-sign` or `--no-gpg-sign`: each machine's Git configuration decides the signing.
- Never use `--no-verify`, `-n`, or `-c core.hooksPath=...` to get around the hook. It keeps game material and unformatted files out of the history.
- Do not use `--amend` after a failed hook, because it changes the previous commit. Amend your own unpushed commit on the task branch only when the user asks, for example to fold review fixes into it.
- Do not change the commit history unless the user tells you to. Do not use `git reset --hard`, `git rebase`, or the experimental `git history` command.
- Do not push unless the user tells you to. Force-push only when the user asks, and then with `--force-with-lease`.
