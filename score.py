#!/usr/bin/env python3
"""Score agentic-eval runs of the version-facts workloads against the answer key.

Reads `<run>/workloads/<id>/final.json` as written by `bun run agent:e2e`, so it
works on any run directory, local or downloaded from CI. Standard library only.

    python score.py path/to/run [more runs ...] [--key answers.json] [--json out.json]

Per question an answer is correct, wrong or missing. A YES is also checked for a
citation: same file as the key and a line within --tolerance of it.
"""

import argparse
import json
import re
from pathlib import Path

LINE = re.compile(r"^\s*(\d+)\s*[:.)]\s*\**\s*(YES|NO)\b(.*)$", re.I | re.M)
CITE = re.compile(r"([\w./-]+\.py):(\d+)")


def parse_answer(text):
    """'1: YES httpx/_client.py:628' lines -> {1: (True, 'httpx/_client.py', 628)}."""
    out = {}
    for m in LINE.finditer(text or ""):
        n = int(m.group(1))
        if n in out:
            continue
        cite = CITE.search(m.group(3))
        out[n] = (
            m.group(2).upper() == "YES",
            cite.group(1).lstrip("./") if cite else None,
            int(cite.group(2)) if cite else None,
        )
    return out


def cited(expected, path, line, tolerance):
    if not expected["path"] or not path or line is None:
        return False
    same_file = path == expected["path"] or path.endswith("/" + expected["path"])
    return same_file and abs(line - expected["line"]) <= tolerance


def score_run(run, key, tolerance=3):
    rows, workloads = [], {}
    for wid, questions in key.items():
        wdir = run / "workloads" / wid
        final = wdir / "final.json"
        if final.is_file():
            report = json.loads(final.read_text())
            state = "ok"
        else:
            report = {}
            state = "invalid" if (wdir / "invalid-final.json").is_file() else "missing"
        parsed = parse_answer(report.get("answer", ""))
        workloads[wid] = dict(
            state=state, status=report.get("status"), confidence=report.get("confidence")
        )
        for q in questions:
            got = parsed.get(q["n"])
            if got is None:
                verdict, cite = "missing", False
            else:
                verdict = "correct" if got[0] == q["expected"] else "wrong"
                cite = verdict == "correct" and got[0] and cited(q, got[1], got[2], tolerance)
            rows.append(
                dict(
                    workload=wid,
                    n=q["n"],
                    kind=q["kind"],
                    changes=q["changes"],
                    older=q.get("older", False),
                    expected=q["expected"],
                    verdict=verdict,
                    cited=cite,
                    confidence=report.get("confidence"),
                )
            )
    return rows, workloads


def summarize(rows, workloads):
    def acc(sel):
        sel = list(sel)
        return dict(n=len(sel), correct=sum(r["verdict"] == "correct" for r in sel))

    yes = [r for r in rows if r["expected"] and r["verdict"] == "correct"]
    wrong_high = sorted(
        {r["workload"] for r in rows if r["verdict"] == "wrong" and r["confidence"] == "high"}
    )
    return dict(
        all=acc(rows),
        release_dependent=acc(r for r in rows if r["changes"]),
        older_release_dependent=acc(r for r in rows if r["changes"] and r["older"]),
        stable=acc(r for r in rows if not r["changes"]),
        signature=acc(r for r in rows if r["kind"] == "signature"),
        exists=acc(r for r in rows if r["kind"] == "exists"),
        wrong=sum(r["verdict"] == "wrong" for r in rows),
        missing=sum(r["verdict"] == "missing" for r in rows),
        yes_cited=dict(n=len(yes), cited=sum(r["cited"] for r in yes)),
        workloads=len(workloads),
        workloads_without_final=sorted(w for w, v in workloads.items() if v["state"] != "ok"),
        workloads_wrong_at_high_confidence=wrong_high,
    )


def pct(d, k="correct"):
    return f"{d[k]}/{d['n']} ({100 * d[k] / d['n']:.0f}%)" if d["n"] else "-"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("runs", nargs="+", type=Path)
    p.add_argument("--key", type=Path, default=Path(__file__).with_name("answers.json"))
    p.add_argument("--tolerance", type=int, default=3)
    p.add_argument("--json", type=Path)
    a = p.parse_args()
    key = json.loads(a.key.read_text())
    out = {}
    for run in a.runs:
        rows, workloads = score_run(run, key, a.tolerance)
        s = summarize(rows, workloads)
        out[str(run)] = dict(summary=s, rows=rows)
        print(f"{run}")
        print(f"  all questions         {pct(s['all'])}")
        print(f"  release-dependent     {pct(s['release_dependent'])}")
        print(f"  same in both releases {pct(s['stable'])}")
        print(f"  YES with citation     {pct(s['yes_cited'], 'cited')}")
        print(
            f"  wrong {s['wrong']}, missing {s['missing']}, "
            f"no final.json {len(s['workloads_without_final'])}/{s['workloads']}"
        )
        if s["workloads_wrong_at_high_confidence"]:
            print(
                "  wrong at high confidence: " + ", ".join(s["workloads_wrong_at_high_confidence"])
            )
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
