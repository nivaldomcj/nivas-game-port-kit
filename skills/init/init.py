#!/usr/bin/env python3
"""Sets up the repository of a new port.

    init.py <folder> --title "The Game!" --name TheGame --short tg \\
        --platforms "macOS, Linux" [--original <file>]... [--types spr,lvl]
    init.py <folder> --stack cpp-sdl3 [--id-prefix com.somebody]

The first form writes what every port needs, whatever it is written in; the
second adds the start of a program once that is chosen. Neither overwrites or
deletes anything, commits, or moves the player's copy. --dry-run only says
what would happen.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = HERE / "core"
STACKS = HERE / "stacks"

# What the first form was given, for the second one.
RECORD = ".port.json"
MARKER = "port:stack"

# Written before anything else: nothing of the game may ever be stageable.
FIRST = [".gitignore", "scripts/guard.sh", "scripts/hooks/pre-commit"]

# Each has to be ignored before the port's files are written.
MUST_BE_IGNORED = [
    "originals/game.exe",
    "extracted/game.exe",
    "analysis/notes.txt",
    "captures/picture.txt",
    "private/notes.txt",
    "build/game",
    "TODO.md",
    "AGENTS.local.md",
]


class Problem(Exception):
    """Something the player of this script has to settle first."""


class Writer:
    """Puts files into the port's folder, but never over another one."""

    def __init__(self, folder: Path, values: dict[str, str], dry: bool):
        self.folder = folder
        self.values = values
        self.dry = dry
        self.kept: list[str] = []

    def put(self, source: Path, name: str) -> None:
        text = source.read_text(encoding="utf-8")
        if source.suffix == ".in":
            text = fill(text, self.values, source)
        self.write(name, text, is_program=source.stat().st_mode & 0o100 != 0)

    def write(self, name: str, text: str, is_program: bool = False) -> None:
        target = self.folder / name
        if target.exists() or target.is_symlink():
            if target.is_file() and same_text(target, text):
                print(f"  same   {name}")
            else:
                print(f"  KEPT   {name}  (it was there and differs)")
                self.kept.append(name)
            return
        print(f"  new    {name}")
        if self.dry:
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        if is_program:
            target.chmod(0o755)

    def put_all(self, root: Path) -> None:
        names = {
            place_of(p, root): p
            for p in sorted(root.rglob("*"))
            if p.is_file() and p.name != ".DS_Store"
        }
        order = [n for n in FIRST if n in names]
        order += [n for n in names if n not in order]
        for name in order:
            self.put(names[name], name)


def same_text(target: Path, text: str) -> bool:
    return target.read_bytes() == text.encode("utf-8")


def place_of(template: Path, root: Path) -> str:
    """dot-gitignore becomes .gitignore, README.md.in README.md.

    Under their real names git, agents and tools would read the templates as
    this kit's own files.
    """
    parts = [
        "." + part[len("dot-") :] if part.startswith("dot-") else part
        for part in template.relative_to(root).parts
    ]
    return "/".join(parts).removesuffix(".in")


def fill(text: str, values: dict[str, str], source: Path) -> str:
    def value(match: re.Match[str]) -> str:
        if match[1] not in values:
            raise Problem(f"{source}: no value for {match[0]}")
        return values[match[1]]

    return re.sub(r"@([A-Z][A-Z_]*)@", value, text)


def git(folder: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(folder), *arguments],
        capture_output=True,
        text=True,
        check=False,
    )


def git_value(folder: Path, name: str) -> str:
    return git(folder, "config", "--get", name).stdout.strip()


def check_repository(folder: Path, dry: bool) -> None:
    """Makes the folder a repository, unless it is part of another one."""
    top = git(folder, "rev-parse", "--show-toplevel")
    if top.returncode == 0:
        if Path(top.stdout.strip()).resolve() != folder:
            raise Problem(f"{folder} is inside the repository {top.stdout}")
        return
    print("  new    a git repository, branch main")
    if not dry and git(folder, "init", "-q", "-b", "main").returncode != 0:
        raise Problem("git init failed")


def check_ignored(folder: Path) -> None:
    """Stops when git would take the player's copy, tracked or ignored not."""
    tracked = git(
        folder, "ls-files", "--cached", "--", "originals", "extracted"
    ).stdout.splitlines()
    if tracked:
        raise Problem(
            f"git already holds {len(tracked)} files of originals/ or "
            f"extracted/, such as {tracked[0]}: take them out of it first"
        )
    open_paths = [
        path for path in MUST_BE_IGNORED if not is_ignored(folder, path)
    ]
    if open_paths:
        raise Problem(
            ".gitignore was there and doesn't cover "
            + ", ".join(open_paths)
            + f": add what is missing from {CORE / 'dot-gitignore'}"
        )


def is_ignored(folder: Path, path: str) -> bool:
    # The player's files can lie elsewhere, behind a link. git refuses to say
    # anything about what is behind one, and would commit the link itself.
    top = path.split("/")[0]
    if (folder / top).is_symlink():
        path = top
    return git(folder, "check-ignore", "-q", path).returncode == 0


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while block := file.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


def originals_of(folder: Path, given: list[Path], dry: bool) -> list[Path]:
    """The player's files in originals/, with copies of those given."""
    place = folder / "originals"
    for source in given:
        if not source.is_file():
            raise Problem(f"no such file: {source}")
        target = place / source.name
        if target.exists():
            if not target.samefile(source) and (
                target.stat().st_size != source.stat().st_size
                or sha256_of(target) != sha256_of(source)
            ):
                raise Problem(f"another file is already at {target}")
            continue
        print(f"  copy   originals/{source.name}")
        if not dry:
            place.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    there = place.rglob("*") if place.is_dir() else []
    files = {p for p in there if p.is_file() and p.name != ".DS_Store"}
    if dry:
        files |= {s for s in given if not (place / s.name).exists()}
    return sorted(files)


def table_of(files: list[Path], folder: Path) -> str:
    if not files:
        return "Not there yet: put the player's copy into `originals/`."
    rows = ["| File | Bytes | SHA-256 |", "| --- | --- | --- |"]
    # A copied CD can hold thousands: then the list belongs to 1.1.
    most = 20
    for path in files[:most]:
        place = folder / "originals"
        name = path.relative_to(place) if place in path.parents else path.name
        rows.append(
            f"| `{name}` | {path.stat().st_size:,} | `{sha256_of(path)}` |"
        )
    if len(files) > most:
        rows.append(f"| and {len(files) - most} more (TODO.md, 1.1) | | |")
    return "\n".join(rows)


def values_of(options: argparse.Namespace, folder: Path) -> dict[str, str]:
    platforms = [p.strip() for p in options.platforms.split(",") if p.strip()]
    if not platforms:
        raise Problem("--platforms names none")
    # In a dry run the folder may not be there yet.
    place = folder if folder.is_dir() else Path.cwd()
    owner = options.owner or git_value(place, "user.name")
    email = options.email or git_value(place, "user.email")
    if not owner or not email:
        raise Problem("git knows no user.name and user.email: --owner, --email")
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", options.name):
        raise Problem("--name is the program's: letters, first a capital one")
    if not re.fullmatch(r"[a-z][a-z0-9]{1,11}", options.short):
        raise Problem("--short is a namespace: 2 to 12 lowercase letters")
    types = [t.strip().lower().lstrip(".") for t in options.types.split(",")]
    types = [t for t in types if t]
    if any(not re.fullmatch(r"[a-z0-9_]+", t) for t in types):
        raise Problem("--types are file endings: spr,lvl")
    title = options.title.strip()
    if not title or re.search(r'["\\@\n]', title):
        raise Problem("--title can't be empty or hold \", \\ or @")
    is_mit = options.license == "mit"
    today = datetime.date.today()
    later = "".join(
        f"### Phase {number}: {platform}\n\n"
        for number, platform in enumerate(platforms[1:], start=6)
    )
    last = 5 + len(platforms)
    later += f"### Phase {last}: improvements (once the game is playable)\n"
    return {
        "TITLE": title,
        "UNDERLINE": "=" * len(f"The {title} port"),
        "NAME": options.name,
        "SHORT": options.short,
        "SHORT_UPPER": options.short.upper(),
        "REPO": re.sub(r"[^a-z0-9]+", "-", folder.name.lower()).strip("-"),
        "PLATFORMS": listing(platforms),
        "FIRST": platforms[0],
        "LATER": later,
        "OWNER": owner,
        "EMAIL": email,
        "DATE": today.isoformat(),
        "YEAR": str(today.year),
        "GAME_TYPES": "".join(f"|{t}" for t in types),
        "LICENSE_README": (
            "Our code is under the [MIT License](LICENSE)."
            if is_mit
            else "Our code has no license: it is for our own use."
        ),
        "LICENSE_AUTHORS": (
            ", the ones the\nLICENSE file means" if is_mit else ""
        ),
        "LICENSE_DECISION": (
            f"- {today}: MIT license for our code; `LICENSE` and `AUTHORS` "
            "instead of header lines in files."
            if is_mit
            else f"- {today}: No license for our code: the port is for our "
            "own use."
        ),
    }


def listing(words: list[str]) -> str:
    if len(words) == 1:
        return words[0]
    return ", ".join(words[:-1]) + " and " + words[-1]


def set_up(options: argparse.Namespace, folder: Path) -> None:
    missing = [
        f"--{name}"
        for name in ("title", "name", "short", "platforms")
        if not getattr(options, name)
    ]
    if missing:
        raise Problem("missing: " + ", ".join(missing))
    if (folder / RECORD).exists():
        raise Problem(f"{folder} is set up already ({RECORD})")
    dry = options.dry_run
    if not dry:
        folder.mkdir(parents=True, exist_ok=True)
    if folder.is_dir():
        check_repository(folder, dry)
    values = values_of(options, folder)
    writer = Writer(folder, values, dry)
    # The protection first, and proven, before the player's copy comes near.
    writer.put(CORE / "dot-gitignore", ".gitignore")
    if not dry:
        check_ignored(folder)
    originals = originals_of(folder, options.original, dry)
    values["ORIGINALS"] = table_of(originals, folder)
    for name, template in core_files(options.license == "mit"):
        if name != ".gitignore":
            writer.put(template, name)
    record = {
        key: values[key]
        for key in ("TITLE", "NAME", "SHORT", "SHORT_UPPER", "REPO")
    }
    writer.write(RECORD, json.dumps(record, indent=2) + "\n")
    report(writer, folder)


def core_files(has_license: bool) -> list[tuple[str, Path]]:
    names = {
        place_of(p, CORE): p
        for p in sorted(CORE.rglob("*"))
        if p.is_file() and p.name != ".DS_Store"
    }
    if not has_license:
        del names["LICENSE"]
    order = [n for n in FIRST if n in names]
    order += [n for n in names if n not in order]
    return [(n, names[n]) for n in order]


def add_stack(options: argparse.Namespace, folder: Path) -> None:
    stack = STACKS / options.stack
    if not stack.is_dir():
        known = ", ".join(sorted(p.name for p in STACKS.iterdir()))
        raise Problem(f"no stack {options.stack}; there is {known}")
    record = folder / RECORD
    if not record.is_file():
        raise Problem(f"{folder} isn't set up yet: no {RECORD}")
    values = json.loads(record.read_text(encoding="utf-8"))
    if "STACK" in values:
        raise Problem(f"{folder} has a stack already: {values['STACK']}")
    # Letters and digits only: Android takes no hyphens, Apple no underscores.
    part = r"[a-z][a-z0-9]*"
    if not re.fullmatch(rf"{part}(\.{part})+", options.id_prefix):
        raise Problem("--id-prefix is a domain turned around: com.somebody")
    values["ID_PREFIX"] = options.id_prefix
    check_ignored(folder)
    writer = Writer(folder, values, options.dry_run)
    writer.put_all(stack / "files")
    for snippet in sorted((stack / "snippets").rglob("*")):
        if snippet.is_file() and snippet.name != ".DS_Store":
            insert(writer, snippet, place_of(snippet, stack / "snippets"))
    if not options.dry_run:
        values["STACK"] = options.stack
        record.write_text(json.dumps(values, indent=2) + "\n", encoding="utf-8")
    report(writer, folder)


def insert(writer: Writer, snippet: Path, name: str) -> None:
    """Puts a text in the place of the marker's line in one of our files."""
    target = writer.folder / name
    lines = []
    if target.is_file():
        lines = target.read_text(encoding="utf-8").split("\n")
    places = [i for i, line in enumerate(lines) if MARKER in line]
    if len(places) != 1:
        print(f"  KEPT   {name}  (its {MARKER} line is gone: see {snippet})")
        writer.kept.append(name)
        return
    text = fill(snippet.read_text(encoding="utf-8"), writer.values, snippet)
    # An empty snippet only takes the marker away.
    lines[places[0] : places[0] + 1] = text.splitlines()
    print(f"  edit   {name}")
    if not writer.dry:
        target.write_text("\n".join(lines), encoding="utf-8")


def report(writer: Writer, folder: Path) -> None:
    if writer.kept:
        print(f"\n{len(writer.kept)} to settle by hand, listed as KEPT above.")
    if writer.dry:
        print("\nNothing was written (--dry-run).")
    else:
        print(f"\nDone. In {folder}: scripts/setup.sh, then")
        print("scripts/check.sh --lint. Nothing is staged or committed.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("folder", type=Path)
    parser.add_argument("--title", help="the game's name, as it writes it")
    parser.add_argument("--name", help="the program's, such as TheGame")
    parser.add_argument("--short", help="for namespaces and CMake, such as tg")
    parser.add_argument("--platforms", help="the most important first")
    parser.add_argument("--original", type=Path, action="append", default=[])
    parser.add_argument("--types", default="", help="the game's file endings")
    parser.add_argument("--license", choices=["mit", "none"], default="mit")
    parser.add_argument("--owner", help="usually git's user.name")
    parser.add_argument("--email", help="usually git's user.email")
    parser.add_argument("--stack", help="add the start of a program")
    parser.add_argument(
        "--id-prefix",
        default="com.example",
        help="the program's identifier up to its short name, for --stack",
    )
    parser.add_argument("--dry-run", action="store_true")
    options = parser.parse_args()
    folder = options.folder.expanduser().resolve()
    try:
        if options.stack:
            add_stack(options, folder)
        else:
            set_up(options, folder)
    except Problem as problem:
        print(f"init: {problem}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
