# Nivas Game Port Kit

Skills for porting games from their original binaries. It is a Claude Code plugin, `ngpk`, and its own marketplace, `nivas-game-port-kit`, so that every project uses one copy.

| Skill | For |
| --- | --- |
| `init` | a new port's repository: the guard before anything else, then the rules, the board with its phases, the checks and first docs; later, with `--stack`, the start of a program that builds |
| `workon` | one task of the board, from its number to a change built, tested, checked and reviewed: split into steps first, or only split with `--split` |
| `wrapup` | the end of a task that `workon` left ready: its commit, the merge into `main`, the push and the board, once the user types it |
| `port-function` | porting one function of the original: decompile it with REA, rewrite it, test it |
| `feel-check` | comparing how the port plays with the original, on a measured feel list |
| `simulation-tests` | whole played games, fingerprints, the same bits on every platform, references from the original's code in an emulator |
| `gpu-shaders` | shaders and pipelines with SDL3's GPU API; a port that draws with Ebitengine doesn't need it |
| `git-commit` | Conventional Commits on a task branch, when the user says |
| `review` | a change reviewed by Codex, Kimi and a Claude sub-agent at once, each finding verified against the code and the original |
| `verification-before-completion` | no claim of done without fresh evidence |
| `systematic-debugging` | the root cause before any fix |
| `tdd` | test-first work outside porting |

## What it needs

- [Claude Code](https://code.claude.com/docs), Git and Python 3.
- [REA](https://github.com/morluto/rea), which reads the original's binary, for `port-function` and wherever a skill looks at the original.
- [uv](https://docs.astral.sh/uv/), for the checks of a port that `init` sets up.
- For `review`, if you have them: [Codex](https://github.com/openai/codex) and Kimi, each with its own account. A missing one is skipped.

And your own copy of the game: nothing here contains or downloads one.

## Install

Once on a computer, in Claude Code:

```text
/plugin marketplace add nivaldomcj/nivas-game-port-kit
/plugin install ngpk@nivas-game-port-kit
```

The skills then work in every project, by their descriptions or as `/ngpk:<skill>`. New versions come with `/plugin marketplace update nivas-game-port-kit`, or by themselves once automatic updates are on for this marketplace (`/plugin`, Marketplaces).

A project can name the plugin in its `.claude/settings.json`, so that a new clone knows it after the folder is trusted (it still installs it once):

```json
{
  "extraKnownMarketplaces": {
    "nivas-game-port-kit": {
      "source": { "source": "github", "repo": "nivaldomcj/nivas-game-port-kit" }
    }
  },
  "enabledPlugins": { "ngpk@nivas-game-port-kit": true }
}
```

Other agents (Codex, Kimi) don't read Claude Code's plugins: they read the `SKILL.md` files here, where `AGENTS.md` points them.

## A new port

`/ngpk:init <folder>` sets up the repository of another game, and `/ngpk:init --stack` adds the start of a program once discovery has shown what it is best written with (so far C++20 with SDL3, Go with Ebitengine, or C# with SDL3, which also reaches phones). Its templates come from ports, a finished one and one under way. Where the skills say "the ports", they mean projects set up this way; another project can use them too, once it provides what the next section lists. The ports that exist keep their own copies of the templates, so a lesson that holds for every new port goes into the templates here too. After a change to them, run `python3 -I skills/init/test_init.py`.

## What a project provides

The skills hold the method; each project's own facts are in its notes. Its `AGENTS.md` says where they are; in the ports, the section "For the shared skills" of `docs/dev.md`, with one part for each skill:

- **All:** the full check and the quick one before a commit, the board and how a task line reads, the build folders and test programs.
- **workon and wrapup:** the definition of done, the task branches and the board's form (in the ports, `AGENTS.md`, "Work"), and the local notes that say which machines may be used.
- **port-function:** the original program and where the player's copy is unpacked, the git-ignored folder for analysis, where each kind of code goes, the comment that names an address, the docs for lasting facts about the original.
- **feel-check:** where the feel list is, with its methods and tolerances, and the command that measures the port.
- **simulation-tests:** the game, the fingerprint, the runner and the script of controls, the recorded game, the script that compares builds, the local references from the original and the tools that make them.
- **gpu-shaders:** the shader folder, the compile script, how to look at a picture and through Vulkan, the game's axes, its own lessons.
- **tdd and systematic-debugging:** the test framework and where a new test file is listed, the sanitizer build or the race detector, the program's logging.

## Licenses

`git-commit`, `verification-before-completion`, `systematic-debugging` and `tdd` are adapted from other projects (GitHub's `awesome-copilot`, `obra/superpowers`, `mattpocock/skills`); each folder keeps its MIT `LICENSE`. In `review`, the list of code smells in `port-reviewer.md` and the two rules after it follow the `code-review` skill of `mattpocock/skills`, under the same license as `tdd` ([its text](skills/tdd/LICENSE)).

The rest is under the [MIT License](LICENSE) too. What the templates put into a new port may be used there without it: a port has its own license.
