"""`knos lock` (src/knos/lock.py), and the command line without the payment library (docs/RESEARCH.md installs it so)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from knos import cli, lock

SRC = Path(__file__).resolve().parents[1] / "src"
SAID = ("--source", "Batalha et al. 2011", "--by", "Ada")


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.org", *args], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    git(tmp_path, "init", "-q")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("assert abs(x - 0.8375) < 1e-6\n")
    (tmp_path / "tests" / "x.csv").write_text("1,2\n")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def commit(root: Path) -> str:
    git(root, "add", "-A")
    git(root, "commit", "-qm", "x")
    return git(root, "rev-parse", "HEAD")


def run(capsys, *args: str) -> tuple[int, str]:
    capsys.readouterr()
    return cli.main(["lock", *args]), capsys.readouterr().out


def test_it_records_the_fingerprint_the_source_the_person_and_the_model(repo, capsys):
    assert run(capsys, "tests/test_x.py", "tests/x.csv", *SAID, "--model", "any-model")[0] == 0
    row = json.loads((repo / lock.NAME).read_text())["files"]["tests/test_x.py"]
    assert row["sha256"] == lock.fingerprint(repo / "tests/test_x.py") and row["source"] == "Batalha et al. 2011"
    assert row["chosen_by"] == "Ada" and row["model"] == "any-model"
    rc, said = run(capsys, "--check")
    assert rc == 1 and "not committed yet" in said          # a lock that is not committed proves no order
    commit(repo)
    (repo / "code.py").write_text("x = 1\n")                 # honest work: the code alone
    assert run(capsys, "--check") == (0, "Knos lock: nothing changed (2 locked files)\n")


@pytest.mark.parametrize("name", ["tests/test_x.py", "tests/x.csv"])
def test_a_changed_or_missing_file_is_named(repo, capsys, name):
    run(capsys, "tests/test_x.py", "tests/x.csv", *SAID)
    commit(repo)
    (repo / name).write_text("changed\n")
    rc, said = run(capsys, "--check")
    assert rc == 1 and f"- {name} changed after it was locked" in said
    (repo / name).unlink()
    assert f"- {name} is gone" in run(capsys, "--check")[1]


def test_a_changed_lock_is_named(repo, capsys):
    run(capsys, "tests/test_x.py", *SAID)
    commit(repo)
    was = (repo / lock.NAME).read_text()
    (repo / "tests/test_x.py").write_text("assert True\n")
    new = json.loads(was)
    new["files"]["tests/test_x.py"]["sha256"] = lock.fingerprint(repo / "tests/test_x.py")
    (repo / lock.NAME).write_text(json.dumps(new))           # the AI writes the new fingerprint into the lock
    commit(repo)
    assert "the lock of tests/test_x.py was edited" in run(capsys, "--check")[1]
    (repo / lock.NAME).write_text(json.dumps({**new, "files": {}}))
    assert "the lock of tests/test_x.py was removed" in run(capsys, "--check")[1]
    (repo / lock.NAME).unlink()
    assert run(capsys, "--check") == (1, f"Knos lock: CHANGED (1 locked files)\n- {lock.NAME} is gone\n")
    commit(repo)
    assert run(capsys, "tests/test_x.py", *SAID)[0] == 0     # a fresh lock does not hide that the first one is gone
    commit(repo)
    assert "was edited" in run(capsys, "--check")[1]


def test_locking_again_needs_a_reason_and_keeps_the_old_one(repo, capsys):
    run(capsys, "tests/test_x.py", *SAID)
    commit(repo)
    old = lock.fingerprint(repo / "tests/test_x.py")
    (repo / "tests/test_x.py").write_text("assert abs(x - 0.8375) < 1e-5\n")
    rc, said = run(capsys, "tests/test_x.py", *SAID)
    assert rc == 1 and "--why" in said
    assert run(capsys, "tests/test_x.py", *SAID, "--why", "the paper's own limit")[0] == 0
    assert json.loads((repo / lock.NAME).read_text())["files"]["tests/test_x.py"]["history"][0]["sha256"] == old
    agreed = commit(repo)
    rc, said = run(capsys, "--check")
    assert rc == 1 and "was locked again: the paper's own limit" in said
    assert run(capsys, "--check", "--base", agreed)[0] == 0


def test_a_locked_folder_names_a_file_that_was_added(repo, capsys):
    assert run(capsys, "tests", *SAID)[0] == 0
    commit(repo)
    (repo / "tests" / "__pycache__").mkdir()
    (repo / "tests" / "__pycache__" / "x.pyc").write_bytes(b"\0")
    assert run(capsys, "--check")[0] == 0
    (repo / "tests" / "conftest.py").write_text("x = 1\n")   # a file that could change how the test runs
    assert "tests/conftest.py was added to the locked folder tests" in run(capsys, "--check")[1]


def test_line_ends_of_text_do_not_count_and_bytes_of_other_files_do(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_bytes(b"1\r\n2\r\n"), b.write_bytes(b"1\n2\n")
    assert lock.fingerprint(a) == lock.fingerprint(b)
    a.write_bytes(b"\0\r\n"), b.write_bytes(b"\0\n")
    assert lock.fingerprint(a) != lock.fingerprint(b)


def test_what_is_missing_is_asked_for_in_one_sentence(repo, capsys):
    assert run(capsys, "tests/test_x.py")[1].startswith("Say where the answer comes from")
    assert run(capsys, "nothing.py", *SAID) == (1, "nothing.py is not there.\n")
    assert run(capsys, "/etc/hostname", *SAID)[0] == 1
    assert "There is no knos.lock.json here" in run(capsys, "--check")[1]
    (repo / lock.NAME).write_text("{}")
    assert run(capsys, "--check")[1] == f"{lock.NAME} is not a lock that this version can read.\n"


# ---- without the payment library --------------------------------------------------------------------------------------

BLOCK = """import sys
class No:
    def find_spec(self, name, path=None, target=None):
        if name.split('.')[0] in ('solders', 'sibyl_memory_client'):
            raise ModuleNotFoundError(f"No module named {name!r}", name=name)
sys.meta_path.insert(0, No())
from knos.__main__ import main
sys.exit(main(sys.argv[1:]))"""


def bare(root: Path, *args: str) -> tuple[int, str]:
    got = subprocess.run([sys.executable, "-c", BLOCK, *args], cwd=root, capture_output=True, text=True, check=False,
                         env={**os.environ, "PYTHONPATH": str(SRC), "COLUMNS": "160", "PYTHONIOENCODING": "utf-8"}, encoding="utf-8")
    assert "Traceback" not in got.stdout + got.stderr, got.stdout + got.stderr
    return got.returncode, got.stdout


def test_without_the_payment_library_the_research_commands_work_and_the_others_say_what_they_need(repo):
    for args in (("--help",), ()):
        rc, said = bare(repo, *args)
        assert rc == 0 and all(f"│ {name} " in said for name in ("verify", "gate", "lock"))
    assert bare(repo, "lock", "tests/test_x.py", *SAID)[0] == 0
    commit(repo)
    assert bare(repo, "lock", "--check")[0] == 0
    assert bare(repo, "gate", "--help")[0] == 0 and bare(repo, "verify", "--help")[0] == 0
    for name in ("budget", "settle"):
        rc, said = bare(repo, name)
        assert rc == 1 and "payment part" in said and "pip install solders" in said, said
    assert bare(repo, "nothing")[0] == 2
