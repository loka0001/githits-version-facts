"""Score three reference answer sets, laid out exactly like a harness run.

pinned   the answer for the asked release, with its citation (upper bound)
newest   the answer for the newest release of the same package, whichever
         release was asked: what an agent gets from "latest" docs or source
yes      YES to everything, no citations

  python baselines.py   # writes results/baselines.json
"""

import json
import tempfile
from pathlib import Path

from score import score_run, summarize


def newest_lookup(key):
    """(kind, package, question) -> the newest release's entry."""
    from packaging.version import Version

    best = {}
    for questions in key.values():
        for q in questions:
            k = (q["kind"], q["package"], q["question"])
            if k not in best or Version(q["version"]) > Version(best[k]["version"]):
                best[k] = q
    return best


def write_run(run, key, pick):
    for wid, questions in key.items():
        lines = []
        for q in questions:
            yes, path, line = pick(q)
            cite = f" {path}:{line}" if path else ""
            lines.append(f"{q['n']}: YES{cite}" if yes else f"{q['n']}: NO")
        d = run / "workloads" / wid
        d.mkdir(parents=True)
        final = dict(status="success", answer="\n".join(lines), confidence="high")
        (d / "final.json").write_text(json.dumps(final))


def main():
    key = json.loads(Path("answers.json").read_text())
    newest = newest_lookup(key)
    picks = {
        "pinned": lambda q: (q["expected"], q["path"], q["line"]),
        "newest": lambda q: (
            (n := newest[(q["kind"], q["package"], q["question"])])["expected"],
            n["path"],
            n["line"],
        ),
        "yes": lambda q: (True, None, None),
    }
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, pick in picks.items():
            run = Path(tmp) / name
            write_run(run, key, pick)
            out[name] = summarize(*score_run(run, key))
    Path("results/baselines.json").write_text(json.dumps(out, indent=1) + "\n")
    cols = [
        ("all", "all", "correct"),
        ("release-dependent", "release_dependent", "correct"),
        ("older, release-dep.", "older_release_dependent", "correct"),
        ("YES cited", "yes_cited", "cited"),
    ]
    print(f"{'':8}" + "".join(f"{c[0]:>21}" for c in cols))
    for name, s in out.items():
        print(f"{name:8}" + "".join(f"{s[k][f]:>16}/{s[k]['n']:<4}" for _, k, f in cols))


if __name__ == "__main__":
    main()
