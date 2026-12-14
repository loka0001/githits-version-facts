"""Check the signature questions against the real releases.

Builds a small SQLite index of every function and method definition in the
installed releases, answers each question from it (once pinned to the asked
release, once from the newest release only), and checks every expected answer
against inspect.signature on the actual imported code.

    python verify.py --install   # first run: installs the releases into .wheels/
    python verify.py
"""

import argparse
import ast
import importlib
import importlib.metadata
import inspect
import json
import sqlite3
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GROUPS = ["old", "new", "click7", "starlette26"]


def setup(base):
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--only-binary=:all:",
            "--no-deps",
            "--target",
            str(base / "compat"),
            "pydantic==1.10.21",
        ],
        check=True,
    )

    def install(key):
        target = base / key
        if target.exists():
            raise FileExistsError(f"Use an empty target for {target}")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--only-binary=:all:",
                "--target",
                str(target),
                "-r",
                f"runtime/{key}.txt",
            ],
            check=True,
        )

    with ThreadPoolExecutor(3) as t:
        list(t.map(install, GROUPS))


def releases(base):
    for group in GROUPS:
        for spec in Path(f"runtime/{group}.txt").read_text().splitlines():
            pkg, version = spec.split("==")
            yield pkg, version, base / group


def definitions(nodes, prefix=""):
    for node in nodes:
        if isinstance(node, ast.ClassDef):
            yield from definitions(node.body, prefix + node.name + ".")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            yield (
                prefix + node.name,
                node.lineno,
                [a.arg for a in node.args.args + node.args.kwonlyargs],
            )


def build(base, db):
    db.executescript("""CREATE TABLE defs(pkg, version, path, symbol, line, keys);
    CREATE INDEX symbol_search ON defs(pkg,symbol,version);""")
    for pkg, v, root in releases(base):
        if not (root / pkg).is_dir():
            raise RuntimeError("missing " + str(root / pkg))
        for f in sorted((root / pkg).rglob("*.py")):
            tree = ast.parse(f.read_bytes())
            for sym, line, keys in definitions(tree.body):
                db.execute(
                    "INSERT INTO defs VALUES(?,?,?,?,?,?)",
                    (
                        pkg,
                        v,
                        f.relative_to(root).as_posix(),
                        sym,
                        line,
                        json.dumps(keys),
                    ),
                )
    db.commit()


def probe():
    payload = json.load(sys.stdin)
    sys.path[:0] = payload["paths"]
    out = []
    for q in payload["tasks"]:
        pkg = q["package"]
        if importlib.metadata.version(pkg) != q["version"]:
            raise RuntimeError(f"{pkg} version mismatch")
        module = importlib.import_module(q["path"][:-3].replace("/", "."))
        obj = module
        for part in q["symbol"].split("."):
            obj = getattr(obj, part)
        sig = inspect.signature(obj)
        k = q["keyword"]
        declared = k in sig.parameters and sig.parameters[k].kind in (
            inspect.Parameter.KEYWORD_ONLY,
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
        )
        try:
            sig.bind_partial(**{k: None})
            accepts = True
        except TypeError:
            accepts = False
        out.append(dict(declared=declared, binds=accepts))
    print(json.dumps(out))


def runtime(base, cases):
    facts = {}
    for pkg, v, root in releases(base):
        tasks = [q for q in cases if q["package"] == pkg and q["version"] == v]
        payload = dict(
            paths=[str(root.resolve()), str((base / "old").resolve())]
            if root.name == "starlette26"
            else [str(root.resolve())],
            tasks=tasks,
        )
        if pkg == "fastapi" and root.name == "old":
            payload["paths"].insert(0, str((base / "compat").resolve()))
        # Python -I -S keeps the caller's site packages out of the imported modules.
        cmd = [
            sys.executable,
            "-I",
            "-S",
            "-c",
            "import sys;sys.path.insert(0,sys.argv[1]);from verify import probe;probe()",
            str(Path.cwd()),
        ]
        data = json.loads(
            subprocess.check_output(cmd, input=json.dumps(payload), text=True, timeout=40)
        )
        for q, obj in zip(tasks, data, strict=True):
            facts[q["question"]] = obj
    return facts


def lookup(db, pkg, symbol, version):
    sql = "SELECT version,path,line,keys FROM defs WHERE pkg=? AND symbol=?"
    args = [pkg, symbol]
    if version:
        sql += " AND version=?"
        args.append(version)
    # Prefer public short paths, and the final definition after overloads.
    hit = db.execute(sql + " ORDER BY length(path),path,line DESC LIMIT 1", args).fetchone()
    if not hit:
        return None
    return dict(version=hit[0], path=hit[1], line=hit[2], keys=json.loads(hit[3]))


def run(base):
    cases = json.loads(Path("questions/signatures.json").read_text())
    db = sqlite3.connect(":memory:")
    build(base, db)
    facts = runtime(base, cases)
    # Each pair is listed oldest first in the challenge file.
    newer = {q["package"]: q["version"] for q in cases}
    report = dict(
        definitions=db.execute("select count(*) from defs").fetchone()[0],
        rows=[],
        summary=[],
    )
    for mode in ("newer", "versioned"):
        rows = []
        for q in cases:
            version = newer[q["package"]] if mode == "newer" else q["version"]
            t = time.perf_counter_ns()
            hit = lookup(db, q["package"], q["symbol"], version)
            us = (time.perf_counter_ns() - t) / 1000
            fact = facts[q["question"]]
            answer = (q["keyword"] in hit["keys"]) if hit else None
            exact = bool(hit and hit["version"] == q["version"] and answer == q["expected"])
            cited = bool(exact and hit["path"] == q["path"] and hit["line"] == q["line"])
            rows.append(
                dict(
                    mode=mode,
                    question=q["question"],
                    expected=q["expected"],
                    runtime=fact,
                    answer=answer,
                    exact=exact,
                    cited=cited,
                    runtime_match=answer == fact["declared"],
                    lookup_us=us,
                    evidence=hit,
                    archive=q["url"],
                )
            )
        report["rows"].extend(rows)
        report["summary"].append(
            dict(
                mode=mode,
                n=len(rows),
                exact=sum(r["exact"] for r in rows),
                citation=sum(r["cited"] for r in rows),
                runtime=sum(r["runtime_match"] for r in rows),
                runtime_agrees_with_reference=sum(
                    r["runtime"]["declared"] == r["expected"] for r in rows
                ),
                median_us=statistics.median(r["lookup_us"] for r in rows),
            )
        )
    Path("results/sources.json").write_text(json.dumps(report, indent=2))
    print(report["definitions"], report["summary"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--base", type=Path, default=Path(".wheels"))
    p.add_argument("--install", action="store_true")
    a = p.parse_args()
    if a.install:
        setup(a.base)
    run(a.base)
