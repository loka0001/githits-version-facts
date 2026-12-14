"""Write the questions as GitHits agentic-eval workloads, plus the answer key.

One workload per package release, so every question in a workload is pinned to
the same `pypi:<name>@<version>` target. The prompts stay neutral (they do not
mention GitHits) and only fix a line format for the answer so it can be scored.

    python export.py                # writes workloads/, suites.fragment.json, answers.json

Copy workloads/*.md into eval/agentic/workloads/ and merge the fragment into
eval/agentic/suites.json. Keep answers.json out of the agent's workspace.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from packaging.version import Version

FORMAT = """\
In `answer`, put one line per question, in order, in exactly this form:

    1: YES <file>:<line>
    2: NO

For YES, cite the file (relative to the package root, for example
`{example}`) and the line of the definition or assignment that supports it.
Notes, if any, go after the numbered lines."""


def load_questions(root):
    out = []
    for q in json.loads((root / "questions/signatures.json").read_text()):
        out.append(
            dict(
                kind="signature",
                package=q["package"],
                version=q["version"],
                text=(
                    f"Does `{q['symbol']}` in `{q['path']}` explicitly declare a parameter "
                    f"named `{q['keyword']}`? Do not count `**kwargs`."
                ),
                key=(q["symbol"], q["keyword"]),
                expected=q["expected"],
                path=q["path"],
                line=q["line"],
            )
        )
    for q in json.loads((root / "questions/existence.json").read_text()):
        out.append(
            dict(
                kind="exists",
                package=q["package"],
                version=q["version"],
                text=(
                    f"Does `{q['symbol']}` exist? That is, does importing the module part "
                    "and then reading the remaining names as attributes succeed?"
                ),
                key=(q["symbol"],),
                expected=q["expected"],
                path=q["path"],
                line=q["line"],
            )
        )
    # A question "changes" when its answer differs between the two releases.
    answers = defaultdict(set)
    for q in out:
        answers[(q["kind"], q["package"], q["key"])].add(q["expected"])
    newest = {}
    for q in out:
        newest[q["package"]] = max(
            newest.get(q["package"], q["version"]), q["version"], key=Version
        )
    for q in out:
        q["changes"] = len(answers[(q["kind"], q["package"], q["key"])]) > 1
        q["older"] = q["version"] != newest[q["package"]]
    return out


def workload_id(package, version):
    return f"version-facts-{package}-{version.replace('.', '-')}"


def export(root, out_dir):
    groups = defaultdict(list)
    for q in load_questions(root):
        groups[(q["package"], q["version"])].append(q)
    out_dir.mkdir(parents=True, exist_ok=True)
    key, suite = {}, []
    for (package, version), qs in sorted(groups.items()):
        qs.sort(key=lambda q: (q["kind"] != "signature", q["text"]))
        wid = workload_id(package, version)
        lines = [
            f"# Workload: Version-Pinned API Facts for pypi:{package}@{version}",
            "",
            f"Answer each question for exactly `pypi:{package}@{version}`. Other releases",
            "of the same package may give different answers.",
            "",
        ]
        lines += [f"{i}. {q['text']}" for i, q in enumerate(qs, 1)]
        lines += ["", FORMAT.format(example=qs[0]["path"] or f"{package}/__init__.py"), ""]
        (out_dir / f"{wid}.md").write_text("\n".join(lines))
        suite.append(
            dict(
                id=wid,
                path=f"eval/agentic/workloads/{wid}.md",
                safety="stable",
                suites=["version-facts"],
            )
        )
        key[wid] = [
            dict(
                n=i,
                kind=q["kind"],
                package=package,
                version=version,
                question=q["text"],
                expected=q["expected"],
                path=q["path"],
                line=q["line"],
                changes=q["changes"],
                older=q["older"],
            )
            for i, q in enumerate(qs, 1)
        ]
    return key, suite


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=Path("workloads"))
    a = p.parse_args()
    key, suite = export(Path("."), a.out)
    Path("answers.json").write_text(json.dumps(key, indent=1) + "\n")
    Path("suites.fragment.json").write_text(json.dumps({"workloads": suite}, indent=2) + "\n")
    n = sum(len(v) for v in key.values())
    print(
        f"{len(key)} workloads, {n} questions, "
        f"{sum(q['changes'] for v in key.values() for q in v)} with release-dependent answers"
    )
