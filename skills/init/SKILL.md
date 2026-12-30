---
name: init
description: Set up the repository of a new port of an old game - the game-file guard before anything else, then the rules, the board with its phases, the checks, the license, the authors and first docs - and later, with --stack, the start of a program that builds. Use when the user types /ngpk:init <folder> or /ngpk:init --stack, wants to start porting another game, or asks to bring an existing folder with a game's files into the ports' form.
argument-hint: "<folder> | --stack [<stack>] [<folder>]"
---

# Set up a new port

Usage: `/ngpk:init <folder>` makes a folder ready for the port of a game; `/ngpk:init --stack` adds the start of a program to it, once discovery has shown what the port is best written with. Without a folder it means the current one.

`init.py`, beside this file, does what is the same for every port: it copies templates and fills in names. It never overwrites, deletes, stages or commits anything, and it copies the player's files, never moves them. This skill does the rest: look, ask, run it, and write down what was found.

It is two steps on purpose. A port's language and libraries depend on how the original works, which nobody knows on the first day. The guard, the board and the discovery phase don't.

## Set up the folder

### 1. Look, changing nothing

- **The folder:** is it there, is it a repository, what does it hold, does it have a remote? `git ls-files` must show nothing of the game. If git already holds game files, say so and stop: they have to come out of the history, and that is the user's decision.
- **The player's copy:** which files are the original (an installer, a disc image, a folder), where are they, and are they already unpacked? A program can say a lot in a second: `file`, its size, its date, what it imports.
- **Other ports beside it** (`ls` the parent folder): their `AGENTS.local.md` describes the machines this one will use too.
- **Is it legal to have?** The player needs a copy of their own. When the game is still sold, name the shop: that edition is the one others can get too, so it is the one to port.

### 2. Ask once

One `AskUserQuestion` call, each question with a recommended answer taken from what you saw. Ask only what the folder didn't answer:

- the game's title as it writes it, the program's name (`TheGame`), and a short name for namespaces (`tg`): propose all three, and ask only when they aren't obvious;
- the platforms, the most important first: who will play it, and on what?
- the license of our own code: MIT, or none for a port that stays private;
- which edition, when there are several.

Don't ask what the port should be written with. That is task 1.10.

### 3. Run it

```sh
python3 -I <this skill's folder>/init.py <folder> --title "The Game!" --name TheGame --short tg \
  --platforms "macOS, Linux" --original <file> --types spr,lvl --dry-run
```

- First with `--dry-run`, then without.
- `--original` copies a file into `originals/`; repeat it for more. What is there already is found by itself.
- `--types` are the endings of the game's own files, which the guard then refuses anywhere in the repository. Take them from the unpacked files, and leave out those our own files have (`txt`, `ini`, `json`).
- `--license none` leaves the LICENSE file out.
- `.port.json` keeps the names for `--stack`; it is committed with the rest.
- A file it calls KEPT was there before and differs from the template. Read both, and settle each one with the user's words in mind: usually the old text goes into the new form.

Then in the folder:

```sh
scripts/setup.sh
scripts/check.sh --lint
```

### 4. Prove the guard

Before the first commit, see it refuse something: put a small copy of a game file under another folder, `git add` it, run `scripts/guard.sh --staged`, and take it out again (`git restore --staged`, delete your copy). Then `git status --short --ignored` must show `originals/` and `extracted/` as ignored.

### 5. Fill in what is known

Only facts you saw, each with how: the program's kind, date, size and imports go to `docs/original.md`, "Not yet checked", for tasks 1.1 and 1.2 to confirm. Change a task's line on the board where this game needs another question, and add what is special about it (a disc check, a wrapper by the shop, a video codec). Copy from another port's `AGENTS.local.md` only what is still true of the machines, after asking.

### 6. Stop

Show what is there, what was KEPT, and the next task (1.1). Don't commit, and don't make a GitHub repository or push: the user says when. A new repository is private.

## Add the stack

After the discovery report (1.10), when the user has decided what the port is written with:

```sh
python3 -I <this skill's folder>/init.py <folder> --stack cpp-sdl3 --id-prefix com.somebody --dry-run
```

- `--id-prefix` starts the identifier by which the systems tell the program from others (`com.somebody.tg`): a domain of the user's, turned around. Ask for it. Without it the identifier starts with `com.example`, which has to change before anyone gets the program, because to the systems a new identifier is another program.

- **`cpp-sdl3`:** C++20 and SDL3 with CMake. A window that draws with SDL's 2D renderer, a fixed-tick clock with its tests, builds for macOS, Windows (also from a Mac) and Linux (also from a container), sanitizers and clang-tidy in the full check. It comes from a finished port.

- **`go-ebitengine`:** Go and Ebitengine, for a game of flat pictures. A window with a loop of fixed steps, a test harness that plays the game without a window (updates, clicks, pictures), sound on Oto with a mixer of its own, because Ebitengine's ends the game when the computer has no sound device, and a check that keeps the rules free of decimals, clocks and files. Windows and Linux programs are built on any system without a C compiler, the Mac's app on a Mac; the full check also runs the tests in Wine and in a Linux container, names what it couldn't run, and refuses an outdated list of licenses. It comes from a port that is under way.

- **`csharp-sdl3`:** C# on .NET with SDL3, for a game of flat pictures that shall also run on phones. One code for macOS, Windows, Linux, iPhone, iPad and Android, with a window (all of the screen on a phone) and a clock of fixed steps that stands still while a phone shows something else. Tests draw in memory, without a window and the same to the point on every system, and measure the sound. A check reads the compiled rules and keeps them free of decimals, clocks, files and threads. On a Mac the full check builds for all six systems and runs the tests in Wine and in Linux containers too; another script plays on simulated phones. It comes from a port that is under way.

How to choose, when the user hasn't:

- **What does the game draw?** Models and a camera need SDL's GPU API: `cpp-sdl3`. Flat pictures, texts and sprites need neither shaders nor a third dimension: all three can do it, `go-ebitengine` with the least code.
- **How do its rules count?** In whole numbers they give the same game everywhere in any of the languages. With decimals the original's rounding has to be kept, and Go rounds differently on arm64 and amd64 (the `simulation-tests` skill): that speaks for `cpp-sdl3`. The other two refuse decimals in the rules by a check, which would have to go first.
- **Where shall it run, and who builds it?** Go builds for macOS, Windows and Linux from any of them with nothing but Go (the Mac's app on a Mac). C# builds for all of them from a Mac, phones included, with Xcode, Java 21, Google's Android tools and about 6 GB of .NET's own. C++ needs a compiler for each. Of the three, `csharp-sdl3` is the only one that starts on phones from the first day; a port has taken the C++ stack there too, by hand.
- **Who will read the code?** A port is read more often than written. When the choice is open, write the same small piece of the game in each candidate, compare it with the original, and let the user read them.

Run it without `--dry-run`. With `csharp-sdl3`, when no platform is a phone, first delete what the new `docs/dev.md` names ("A port that never goes to phones"): otherwise the next step fetches 6 GB for them. Then `scripts/setup.sh` again for the new tools, with `csharp-sdl3` `scripts/format.sh` once (the game's name stands in the code, and its length and first letter decide how lines break and sort), `scripts/check.sh` in full, and start the program once: with `cpp-sdl3` a blue window whose color changes, with the others colored bars and a white marker that moves, and a tone for a click. Put each library into `THIRD-PARTY-LICENSES.md` with its license's text (with `csharp-sdl3` they are there; with `go-ebitengine`, before the full check: `go -C tools build -o ../build/ ./licenses && build/licenses write THIRD-PARTY-LICENSES.md src ./cmd/game`), fill in the "not yet" parts of `docs/dev.md`, "For the shared skills", and add the decision to `docs/decisions.md`.

What `cpp-sdl3` doesn't bring, because a port needs it only in a later phase: the player's build scripts (`build.sh`, `build.ps1`), iPhone and iPad, Android, SDL's GPU API with shaders, the comparison of builds, and the changes to SDL itself.

For another language, write the port's own files by hand, following `scripts/check.sh`'s hooks (`scripts/stack.sh` with `stackLint` and `stackFull`), and bring them into the kit as `stacks/<name>` once they have proven themselves.

## Changing the templates

- `core/` is for every port, `stacks/<name>/files/` for one stack, `stacks/<name>/snippets/` replaces the `port:stack` line of the file with the same name.
- `dot-` at the start of a name stands for the dot, and `.in` at the end marks a file whose `@NAMES@` are filled in: under their real names, git and the agents would take the templates for the kit's own files.
- `python3 -I test_init.py` tests the script. After a change to a template, also set up a folder of its own and run its full check.
- A lesson from one port that holds for every new one goes into the templates. The ports that exist keep their own copies, and nothing updates them by itself.
