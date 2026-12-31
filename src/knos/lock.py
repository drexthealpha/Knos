"""`knos lock`: fix a test, its data and the source of its answer before an AI writes the code, and check them later.

    knos lock tests/test_period.py tests/data.csv --source "Batalha et al. 2011, doi:10.1088/0004-637X/729/1/27" --by "Ada"
    knos lock --check

The lock is one small file, knos.lock.json: the SHA-256 of every locked file, the source of the answer, who chose the
test, the AI model that will write the code (when it is known) and the time. Commit it before any AI code exists.

`--check` compares the files with the lock, and the lock with itself as it was at the commit that first added it (or at
`--base`). So a changed test, a changed data file, a file added to a locked folder, a missing file and a changed lock are
each named, and the exit is 1. Locking again needs `--why`, and the old fingerprint and the reason stay in the file.

It works on files, so the test can be in any language. Line ends of text files are read as \\n, because git may change
them on Windows. Standard library only: no account, no network, no payment library.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

NAME = "knos.lock.json"
KIND, VERSION = "knos.lock", 1
_LEAVE_OUT = {"__pycache__", ".pytest_cache", ".git", ".Rhistory", ".DS_Store"}


class Cannot(Exception):
    """The lock could not be made or read. One sentence."""


def fingerprint(path: Path) -> str:
    data = path.read_bytes()
    if b"\0" not in data:
        data = data.replace(b"\r\n", b"\n")
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _inside(root: Path, given: str | Path) -> str:
    p = Path(given)
    p = p if p.is_absolute() else Path.cwd() / p
    if not p.exists():
        raise Cannot(f"{given} is not there.")
    try:
        name = p.resolve().relative_to(root).as_posix()
    except ValueError:
        raise Cannot(f"{given} is outside {root}.") from None
    if name == NAME:
        raise Cannot(f"{NAME} cannot lock itself: --check compares it with its first commit.")
    return name


def _files(root: Path, folder: str) -> list[str]:
    here = root / folder
    found = (p for p in here.rglob("*") if p.is_file() and not _LEAVE_OUT & set(p.relative_to(root).parts))
    return sorted(n for n in (p.relative_to(root).as_posix() for p in found) if n != NAME)


def root_of(where: Path) -> Path:
    got = subprocess.run(["git", "-C", str(where), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False)
    if got.returncode != 0:
        raise Cannot("This is not a git repository. Run: git init")
    return Path(got.stdout.strip()).resolve()


def parse(text: str) -> dict:
    try:
        lock = json.loads(text)
        ok = lock["kind"] == KIND and lock["v"] == VERSION and isinstance(lock["folders"], list) and all(
            isinstance(n, str) and isinstance(row["sha256"], str) and isinstance(row["history"], list) for n, row in lock["files"].items())
    except (ValueError, KeyError, TypeError, AttributeError):
        ok = False
    if not ok:
        raise Cannot(f"{NAME} is not a lock that this version can read.")
    return lock


def read(root: Path) -> dict | None:
    path = root / NAME
    return parse(path.read_text(encoding="utf-8")) if path.is_file() else None


def make(root: Path, given: list, *, source: str, by: str, model: str = "", why: str = "", now: str = "") -> dict:
    """Lock the files (a folder locks everything in it), and return the lock that was written."""
    if not given:
        raise Cannot("Name the test, and its data: knos lock tests/test_x.py tests/x.csv --source ... --by ...")
    if not source.strip() or not by.strip():
        raise Cannot("Say where the answer comes from and who chose the test: --source ... --by ...")
    lock = read(root) or {"kind": KIND, "v": VERSION, "folders": [], "files": {}}
    now = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    names: list[str] = []
    for one in given:
        name = _inside(root, one)
        if (root / name).is_dir():
            lock["folders"] = sorted({*lock["folders"], name})
            names += _files(root, name)
        else:
            names.append(name)
    if not names:
        raise Cannot("That folder has no files.")
    said = {"source": source.strip(), "chosen_by": by.strip(), "model": model.strip() or "not declared"}
    for name in sorted(set(names)):
        old, new = lock["files"].get(name), {"sha256": fingerprint(root / name), **said, "locked_at": now, "history": []}
        if old and {k: old.get(k) for k in ("sha256", *said)} == {k: new[k] for k in ("sha256", *said)}:
            continue
        if old:
            if not why.strip():
                raise Cannot(f"{name} is locked already. To lock it again, give the reason: --why ...")
            new["history"] = [*old["history"], {**{k: v for k, v in old.items() if k != "history"}, "why": why.strip()}]
        lock["files"][name] = new
    lock["files"] = dict(sorted(lock["files"].items()))
    (root / NAME).write_text(json.dumps(lock, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return lock


def _git(root: Path, *args: str) -> str | None:
    got = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    return got.stdout if got.returncode == 0 else None


def check(root: Path, base: str = "") -> dict:
    """{"ok", "problems", "files", "base"}: every difference from the lock, and of the lock from the lock at `base`."""
    first = base or ((_git(root, "log", "--diff-filter=A", "--format=%H", "--reverse", "--", NAME) or "").split() or [""])[0]
    then_text = _git(root, "show", f"{first}:{NAME}") if first else None
    if base and then_text is None:
        raise Cannot(f"There is no {NAME} at {base}.")
    lock, then = read(root), parse(then_text) if then_text is not None else None
    if lock is None:
        if then is None:
            raise Cannot(f"There is no {NAME} here. Make one: knos lock TEST --source ... --by ...")
        return {"ok": False, "problems": [f"{NAME} is gone"], "files": len(then["files"]), "base": first}
    problems = []
    if then is None:
        problems.append(f"{NAME} is not committed yet: commit it before the AI starts")
    for name, row in lock["files"].items():
        path = root / name
        if not path.is_file():
            problems.append(f"{name} is gone")
        elif fingerprint(path) != row["sha256"]:
            problems.append(f"{name} changed after it was locked")
    for folder in lock["folders"]:
        problems += [f"{name} was added to the locked folder {folder}" for name in _files(root, folder) if name not in lock["files"]]
    if then:
        for name, row in then["files"].items():
            mine = lock["files"].get(name)
            if mine is None:
                problems.append(f"the lock of {name} was removed")
            elif mine != row:
                again = mine["history"][len(row["history"]):]
                kept = bool(again) and mine["history"][:len(row["history"])] == row["history"] and \
                    {k: v for k, v in again[0].items() if k != "why"} == {k: v for k, v in row.items() if k != "history"}
                problems.append(f"{name} was locked again: {'; '.join(str(h.get('why')) for h in again)}. If you agree, check from that commit: --base COMMIT"
                                if kept else f"the lock of {name} was edited")
        problems += [f"the lock of the folder {f} was removed" for f in then["folders"] if f not in lock["folders"]]
    return {"ok": not problems, "problems": problems, "files": len(lock["files"]), "base": first}


def register(app, help_lines: list | None = None) -> None:
    import importlib
    typer = importlib.import_module("typer")
    if help_lines is not None:
        help_lines.append(("lock", "For suppliers", "Before an AI writes code: lock a test, its data and the source of its answer. `lock --check`: did anything change?"))

    @app.command("lock", rich_help_panel="For suppliers")
    def lock_(files: list[str] = typer.Argument(None, help="the test and its data; a folder locks everything in it"),
              source: str = typer.Option("", "--source", help="where the expected answer comes from: a paper, a public dataset, a known result"),
              by: str = typer.Option("", "--by", help="who chose the test"),
              model: str = typer.Option("", "--model", help="the AI model that will write the code, when you know it"),
              why: str = typer.Option("", "--why", help="the reason, when a file is locked again"),
              do_check: bool = typer.Option(False, "--check", help="instead, say what changed since the lock (exit 1 if anything did)"),
              base: str = typer.Option("", "--base", help="with --check: the commit whose lock counts (default: the one that first added it)"),
              as_json: bool = typer.Option(False, "--json", help="print the result as JSON")) -> None:
        """Lock a test before an AI writes the code. Writes knos.lock.json: the SHA-256 of each file, the source of
        the answer, who chose the test and the AI model. Commit that file. Later, `knos lock --check` names every
        change to the test, its data or the lock. Works offline, for tests in any language."""
        from . import cli
        try:
            root = root_of(Path.cwd())
            if do_check:
                got = check(root, base)
                if as_json:
                    cli.out.print(json.dumps(got, indent=1), markup=False)
                else:
                    cli.out.print(f"Knos lock: {'nothing changed' if got['ok'] else 'CHANGED'} ({got['files']} locked files)", markup=False)
                    for line in got["problems"]:
                        cli.out.print(f"- {line}", markup=False, soft_wrap=True)
                raise typer.Exit(0 if got["ok"] else 1)
            lock = make(root, files or [], source=source, by=by, model=model, why=why)
        except Cannot as no:
            raise cli.Stop(str(no)) from None
        if as_json:
            cli.out.print(json.dumps(lock, indent=1), markup=False)
            return
        for name, row in lock["files"].items():
            cli.out.print(f"locked {name}  {row['sha256'][7:19]}", markup=False)
        cli.out.print(f"Now commit it: git add . && git commit -m \"lock the test\"  ({NAME})", markup=False, soft_wrap=True)
