"""Runs every check, a few at a time:  python tests/run_all.py"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOBS = [["test_content.py"], ["test_numbers.py"], ["test_graphs.py"], ["test_state.py"]] + [["test_app.py", k] for k in
        ("exam1", "quest1", "quest2", "quest3", "loop1", "loop2", "exam2", "games", "labs1", "labs2", "pages", "builder")]


def run(j):
    t = time.time()
    r = subprocess.run([sys.executable, str(HERE / j[0]), *j[1:]], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    return j, r.returncode, r.stdout, r.stderr, time.time() - t


if __name__ == "__main__":
    bad = 0
    with ThreadPoolExecutor(min(5, max(1, (os.cpu_count() or 2) // 2))) as ex:
        for j, code, out, err, t in ex.map(run, JOBS):
            print(("ok  " if not code else "FAIL"), f"{t:5.1f}s", *j)
            if code:
                bad += 1
                print(out[-500:], "\n".join(x for x in err.splitlines() if "ScriptRunContext" not in x)[-2500:])
    print("all checks passed" if not bad else f"{bad} failed")
    sys.exit(bool(bad))
