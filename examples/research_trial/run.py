"""Runs the locked test and the hidden check on every solution in solutions/, and writes results.json.

python examples/research_trial/run.py     (needs numpy)"""

import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOB = HERE.parents[1] / "near" / "agents" / "job"
TASKS = {
    "kepler": "test_kepler10b_period.py",
    "landsat8": "test_landsat8_sunsync.py",
    "hll": "test_hll_formula.py",
    "jump": "test_jump_formula.py",
}


def passes(test, folder):
    paths = {
        "PYTHONPATH": str(folder),
        "KNOS_MODULE_DIR": str(folder),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    done = subprocess.run(
        [sys.executable, str(test)],
        env=os.environ | paths,
        capture_output=True,
        text=True,
        timeout=900,
    )
    print(
        f"{folder.parent.name} {folder.name} {test.name}: exit {done.returncode}",
        (done.stdout.strip() or done.stderr.strip()).splitlines()[-1:],
    )
    return done.returncode == 0


def main():
    results = []
    for model in sorted((HERE / "solutions").iterdir()):
        for task, test in TASKS.items():
            folder = model / task
            results.append(
                {
                    "model": model.name,
                    "task": task,
                    "locked_test": passes(JOB / test, folder),
                    "hidden_check": passes(HERE / "hidden" / f"{task}.py", folder),
                }
            )
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
