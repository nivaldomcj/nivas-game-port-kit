"""Tests of init.py: python3 -I test_init.py

What it must never do comes first: lose, move or overwrite a file, or let
git see the game.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "init.py"
GAME = b"MZ this stands for a game"
USUAL = [
    "--title=The Game: Part Two!",
    "--name=TheGame",
    "--short=tg",
    "--platforms=macOS, Linux, Windows",
    "--owner=Somebody",
    "--email=somebody@example.com",
]


def run(folder: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), str(folder), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )


def git(folder: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-C", str(folder), *arguments],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def files_of(folder: Path) -> set[str]:
    return {
        str(p.relative_to(folder))
        for p in folder.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(folder).parts
    }


class InitTest(unittest.TestCase):
    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.home = Path(holder.name).resolve()
        self.port = self.home / "the-game"
        self.original = self.home / "SETUP.EXE"
        self.original.write_bytes(GAME)

    def check_works(self, *arguments: str) -> str:
        result = run(self.port, *arguments)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        return result.stdout

    def check_refused(self, reason: str, *arguments: str) -> None:
        result = run(self.port, *arguments)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(reason, result.stderr)

    def check_all_filled_in(self) -> None:
        for name in files_of(self.port):
            if name.startswith("originals/"):
                continue
            text = (self.port / name).read_text(encoding="utf-8")
            self.assertNotRegex(text, r"@[A-Z][A-Z_]*@", name)

    def test_git_sees_the_port_but_never_the_game(self) -> None:
        self.check_works(*USUAL, f"--original={self.original}")
        (self.port / "extracted").mkdir()
        (self.port / "extracted/PICTURES.SPR").write_bytes(GAME)
        git(self.port, "add", "-A")
        staged = git(self.port, "diff", "--cached", "--name-only").split()
        self.assertIn("AGENTS.md", staged)
        self.assertIn("scripts/guard.sh", staged)
        for name in staged:
            self.assertFalse(
                name.startswith(("originals", "extracted", "TODO", "AGENTS.l")),
                name,
            )

    def test_the_players_copy_stays_and_its_hash_is_written_down(self) -> None:
        self.check_works(*USUAL, f"--original={self.original}")
        self.assertEqual(self.original.read_bytes(), GAME)
        copy = self.port / "originals/SETUP.EXE"
        self.assertEqual(copy.read_bytes(), GAME)
        facts = (self.port / "docs/original.md").read_text(encoding="utf-8")
        self.assertIn(hashlib.sha256(GAME).hexdigest(), facts)

    def test_another_file_of_the_same_name_is_not_replaced(self) -> None:
        there = self.port / "originals/SETUP.EXE"
        there.parent.mkdir(parents=True)
        there.write_bytes(b"another")
        self.check_refused("already", *USUAL, f"--original={self.original}")
        self.assertEqual(there.read_bytes(), b"another")

    def test_a_file_that_was_there_is_kept_and_named(self) -> None:
        self.port.mkdir()
        (self.port / "README.md").write_text("mine\n", encoding="utf-8")
        said = self.check_works(*USUAL)
        self.assertRegex(said, r"KEPT +README\.md")
        self.assertEqual(
            (self.port / "README.md").read_text(encoding="utf-8"), "mine\n"
        )

    def test_a_gitignore_with_a_gap_stops_it_before_the_game(self) -> None:
        self.port.mkdir()
        (self.port / ".gitignore").write_text("originals/\n", encoding="utf-8")
        self.check_refused("extracted/", *USUAL, f"--original={self.original}")
        self.assertEqual(files_of(self.port), {".gitignore"})

    def test_a_repository_that_holds_the_game_already_is_refused(self) -> None:
        there = self.port / "originals/SETUP.EXE"
        there.parent.mkdir(parents=True)
        there.write_bytes(GAME)
        git(self.home, "init", "-q", str(self.port))
        git(self.port, "add", "-f", "originals/SETUP.EXE")
        self.check_refused("git already holds 1 files", *USUAL)

    def test_a_folder_inside_another_repository_is_refused(self) -> None:
        git(self.home, "init", "-q")
        self.port.mkdir()
        self.check_refused("inside the repository", *USUAL)

    def test_a_dry_run_writes_nothing(self) -> None:
        said = self.check_works(
            *USUAL, f"--original={self.original}", "--dry-run"
        )
        self.assertIn("originals/SETUP.EXE", said)
        self.assertFalse(self.port.exists())

    def test_it_runs_once(self) -> None:
        self.check_works(*USUAL)
        before = files_of(self.port)
        self.check_refused("set up already", *USUAL)
        self.assertEqual(files_of(self.port), before)

    def test_every_name_is_filled_in(self) -> None:
        self.check_works(*USUAL, "--types=SPR,.lvl")
        self.check_all_filled_in()
        board = (self.port / "TODO.md").read_text(encoding="utf-8")
        self.assertEqual(
            re.findall(r"### (Phase [5-9]: .*)", board),
            [
                "Phase 5: first playable on macOS",
                "Phase 6: Linux",
                "Phase 7: Windows",
                "Phase 8: improvements (once the game is playable)",
            ],
        )
        readme = (self.port / "README.md").read_text(encoding="utf-8")
        self.assertIn("**The Game: Part Two!**", readme)
        self.assertIn("macOS, Linux and Windows", readme)

    def test_without_a_license_nothing_speaks_of_one(self) -> None:
        self.check_works(*USUAL, "--license=none")
        self.assertFalse((self.port / "LICENSE").exists())
        for name in ("README.md", "AUTHORS", "docs/decisions.md"):
            text = (self.port / name).read_text(encoding="utf-8")
            self.assertNotIn("MIT", text, name)

    def test_names_that_would_break_the_code_are_refused(self) -> None:
        for wrong, reason in {
            '--title=The "Game"': "--title",
            "--name=the game": "--name",
            "--short=TG": "--short",
            "--platforms=,": "--platforms",
            "--types=d*f": "--types",
        }.items():
            with self.subTest(wrong):
                self.check_refused(reason, *USUAL, wrong)

    def guard(self) -> subprocess.CompletedProcess[str]:
        # It looks at the repository it is started in.
        return subprocess.run(
            ["scripts/guard.sh", "--all"],
            cwd=self.port,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_the_guard_refuses_the_games_files_anywhere(self) -> None:
        self.check_works(*USUAL, "--types=spr")
        self.assertEqual(self.guard().returncode, 0)
        for name in (
            "src/PICTURES.SPR",
            "docs/intro.avi",
            "tool.exe",
            # As a CD's file system writes a name, and as its setup packs one.
            "src/README.TXT;1",
            "src/GAME.EX_",
        ):
            with self.subTest(name):
                bad = self.port / name
                bad.parent.mkdir(exist_ok=True)
                bad.write_bytes(GAME)
                result = self.guard()
                self.assertEqual(result.returncode, 1)
                self.assertIn(name, result.stderr)
                bad.unlink()

    def link_the_players_copy(self) -> None:
        """As when the files lie on another disk."""
        self.port.mkdir()
        for name in ("originals", "extracted", "build"):
            place = self.home / "elsewhere" / name
            place.mkdir(parents=True)
            (place / "game.exe").write_bytes(GAME)
            (self.port / name).symlink_to(place)

    def test_the_players_copy_can_be_a_link(self) -> None:
        self.link_the_players_copy()
        self.check_works(*USUAL)
        self.check_works("--stack=cpp-sdl3")

    def test_a_link_to_the_players_copy_is_never_taken(self) -> None:
        self.link_the_players_copy()
        self.check_works(*USUAL)
        git(self.port, "add", "-A")
        for name in ("originals", "extracted", "build"):
            self.assertNotIn(name, git(self.port, "ls-files").split("\n"))
        git(self.port, "add", "-f", "originals")
        result = self.guard()
        self.assertEqual(result.returncode, 1)
        self.assertIn("originals", result.stderr)

    def test_the_stack_comes_after_the_rest_and_once(self) -> None:
        self.check_refused("isn't set up yet", "--stack=cpp-sdl3")
        self.check_works(*USUAL)
        self.check_refused("there is cpp-sdl3", "--stack=basic")
        self.check_works("--stack=cpp-sdl3")
        self.check_all_filled_in()
        self.assertTrue((self.port / "CMakeLists.txt").is_file())
        for name in ("AGENTS.md", "docs/dev.md", "pyproject.toml"):
            text = (self.port / name).read_text(encoding="utf-8")
            self.assertNotIn("port:stack", text, name)
        self.assertIn(
            "clang-tidy==",
            (self.port / "pyproject.toml").read_text(encoding="utf-8"),
        )
        self.check_refused("has a stack already", "--stack=cpp-sdl3")

    def test_the_go_stack_is_filled_in_too(self) -> None:
        self.check_works(*USUAL)
        said = self.check_works("--stack=go-ebitengine")
        self.assertNotIn("KEPT", said)
        self.check_all_filled_in()
        for name in (
            "AGENTS.md",
            "THIRD-PARTY-LICENSES.md",
            "docs/dev.md",
            "pyproject.toml",
        ):
            text = (self.port / name).read_text(encoding="utf-8")
            self.assertNotIn("port:stack", text, name)
        self.assertIn(
            "module tg\n",
            (self.port / "src/go.mod").read_text(encoding="utf-8"),
        )
        # All source of the game is in src/, that of the tools in tools/.
        for name in files_of(self.port):
            if name.endswith((".go", "go.mod", "go.sum")):
                self.assertRegex(name, r"^(src|tools)/")
        self.assertIn(
            "com.example.tg",
            (self.port / "scripts/build.sh").read_text(encoding="utf-8"),
        )

    def test_the_csharp_stack_is_filled_in_too(self) -> None:
        self.check_works(*USUAL)
        said = self.check_works(
            "--stack=csharp-sdl3", "--id-prefix=org.somebody"
        )
        self.assertNotIn("KEPT", said)
        self.check_all_filled_in()
        for name in (
            "AGENTS.md",
            "THIRD-PARTY-LICENSES.md",
            "docs/dev.md",
            "pyproject.toml",
        ):
            text = (self.port / name).read_text(encoding="utf-8")
            self.assertNotIn("port:stack", text, name)
        for name in files_of(self.port):
            if name.endswith((".cs", ".csproj", ".swift", ".plist")):
                self.assertRegex(name, r"^(src|tests|tools)/")
        # The systems tell programs apart by these: all have to be the same.
        for name in (
            "scripts/build.sh",
            "scripts/phones.sh",
            "src/iOS/iOS.csproj",
            "src/Android/Android.csproj",
            "tests/iOS/Tap/Tap.swift",
        ):
            text = (self.port / name).read_text(encoding="utf-8")
            self.assertIn("org.somebody.tg", text, name)
            self.assertNotIn("com.example", text, name)

    def test_the_programs_identifier_is_the_players_own(self) -> None:
        self.check_works(*USUAL)
        for wrong in ("Com.Somebody", "com.some-body", "com..somebody", ""):
            with self.subTest(wrong):
                self.check_refused(
                    "--id-prefix", "--stack=cpp-sdl3", f"--id-prefix={wrong}"
                )
        self.check_works("--stack=cpp-sdl3", "--id-prefix=org.somebody")
        title = self.port / "src/app/Title.hpp"
        self.assertIn('"org.somebody.tg"', title.read_text(encoding="utf-8"))

    def test_an_identifier_nobody_chose_belongs_to_nobody(self) -> None:
        self.check_works(*USUAL)
        self.check_works("--stack=cpp-sdl3")
        title = self.port / "src/app/Title.hpp"
        self.assertIn('"com.example.tg"', title.read_text(encoding="utf-8"))

    def test_the_scripts_can_be_started(self) -> None:
        for stack in ("cpp-sdl3", "go-ebitengine", "csharp-sdl3"):
            with self.subTest(stack):
                self.port = self.home / stack
                self.check_works(*USUAL)
                self.check_works(f"--stack={stack}")
                for script in (self.port / "scripts").rglob("*"):
                    # Only read by the other scripts, never started.
                    if script.is_file() and script.name != "stack.sh":
                        self.assertTrue(script.stat().st_mode & 0o100, script)

    def test_a_text_without_the_mark_is_left_alone(self) -> None:
        self.check_works(*USUAL)
        (self.port / "AGENTS.md").write_text("ours\n", encoding="utf-8")
        said = self.check_works("--stack=cpp-sdl3")
        self.assertRegex(said, r"KEPT +AGENTS\.md")
        self.assertEqual(
            (self.port / "AGENTS.md").read_text(encoding="utf-8"), "ours\n"
        )


if __name__ == "__main__":
    unittest.main()
