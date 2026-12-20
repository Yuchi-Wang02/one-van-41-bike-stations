"""Compare the rebuilt numbers with the published ones, value by value.

    python -m playbook.run_all
    python sql/run_sql.py
    python tests/compare_results.py

"Published" means the last commit. A number may differ by one millionth, because two computers do not always agree on the
last digit of a logarithm. Everything else has to be the same: files, rows, columns and words.
"""
import csv
import io
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ["results", "predictions", "docs/data"]
KINDS = (".csv", ".json", ".js")
TOLERANCE = 1e-6


def git(*words):
    return subprocess.run(["git", *words], cwd=ROOT, check=True, capture_output=True, encoding="utf-8").stdout


def values(name, text):
    """Every value of a file with its place in it, for example {"line 5, failed": "374"}."""
    if name.endswith(".csv"):
        lines = list(csv.reader(io.StringIO(text)))
        return {f"line {i}, {column}": cell for i, line in enumerate(lines, 1) for column, cell in zip(lines[0], line)}
    if name.endswith(".js"):                                 # window.NAME = {...};
        text = text.split("=", 1)[1].strip().rstrip(";")
    found = {}

    def walk(place, x):
        if x and isinstance(x, (dict, list)):
            for key, inside in x.items() if isinstance(x, dict) else enumerate(x):
                walk(f"{place} > {key}" if place else str(key), inside)
        else:
            found[place] = json.dumps(x)

    walk("", json.loads(text))
    return found


def same(a, b):
    if a == b:
        return True
    try:
        return abs(float(a) - float(b)) <= TOLERANCE
    except ValueError:                                       # words, dates, True and False
        return False


def differences():
    """Returns (what differs, number of values compared)."""
    published = {n for n in git("ls-tree", "-r", "--name-only", "HEAD", *FOLDERS).splitlines() if n.endswith(KINDS)}
    rebuilt = {p.relative_to(ROOT).as_posix() for f in FOLDERS for p in (ROOT / f).glob("**/*") if p.name.endswith(KINDS)}
    wrong = [f"{n}: published, but not rebuilt" for n in sorted(published - rebuilt)]
    wrong += [f"{n}: rebuilt, but not published" for n in sorted(rebuilt - published)]
    compared = 0
    for name in sorted(published & rebuilt):
        old, new = values(name, git("show", f"HEAD:{name}")), values(name, (ROOT / name).read_text(encoding="utf-8"))
        for place in {**old, **new}:
            a, b = old.get(place, "nothing"), new.get(place, "nothing")
            compared += 1
            if not same(a, b):
                wrong.append(f"{name}, {place}: published {a}, rebuilt {b}")
    return wrong, compared


if __name__ == "__main__":
    wrong, compared = differences()
    print(*wrong[:50], sep="\n")
    if wrong:
        sys.exit(f"{len(wrong)} differences between the rebuilt and the published numbers")
    print(f"{compared:,} values compared: the rebuilt numbers are the published numbers")
