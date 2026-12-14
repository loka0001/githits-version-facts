"""Symbol-existence questions: does `pkg.a.b` exist in a given release?

Removed and renamed APIs are where coding agents most often write code that
fails on import. Each candidate below is checked two independent ways for both
releases of its package:

  runtime  import the exact release in an isolated interpreter and resolve the
           dotted path with importlib and getattr
  source   parse the release's installed source files and find the module,
           a top-level definition, assignment or import, or a class attribute

The runtime answer is the reference. The source check must agree, and it
supplies the file and line used as citation evidence.
"""

import argparse
import ast
import json
import subprocess
import sys
from pathlib import Path

from verify import releases

CANDIDATES = [
    ("werkzeug", "werkzeug.urls.url_quote"),
    ("werkzeug", "werkzeug.urls.url_parse"),
    ("werkzeug", "werkzeug.utils.secure_filename"),
    ("flask", "flask.json.JSONEncoder"),
    ("flask", "flask.Markup"),
    ("flask", "flask.helpers.send_from_directory"),
    ("pydantic", "pydantic.BaseModel.model_dump"),
    ("pydantic", "pydantic.field_validator"),
    ("pydantic", "pydantic.validator"),
    ("click", "click.get_terminal_size"),
    ("click", "click.Parameter.shell_complete"),
    ("click", "click.echo"),
    ("urllib3", "urllib3.util.retry.Retry.DEFAULT_METHOD_WHITELIST"),
    ("urllib3", "urllib3.util.retry.Retry.DEFAULT_ALLOWED_METHODS"),
    ("httpx", "httpx.Client.stream"),
    ("starlette", "starlette.applications.Starlette.route"),
    ("starlette", "starlette.middleware.wsgi.WSGIMiddleware"),
    ("fastapi", "fastapi.FastAPI.on_event"),
    ("fastapi", "fastapi.encoders.jsonable_encoder"),
]


def runtime_probe():
    """Child process: resolve every dotted path, print a JSON list of booleans."""
    import importlib

    payload = json.load(sys.stdin)
    sys.path[:0] = payload["paths"]
    out = []
    for dotted in payload["paths_to_check"]:
        parts = dotted.split(".")
        found = False
        for cut in range(len(parts), 0, -1):
            try:
                obj = importlib.import_module(".".join(parts[:cut]))
            except ImportError:
                continue
            try:
                for name in parts[cut:]:
                    obj = getattr(obj, name)
                found = True
            except AttributeError:
                found = False
            break
        out.append(found)
    print(json.dumps(out))


def runtime_check(paths, dotted_paths):
    cmd = [
        sys.executable,
        "-I",
        "-S",
        "-W",
        "ignore",
        "-c",
        "import sys;sys.path.insert(0,sys.argv[1]);"
        "from existence import runtime_probe;runtime_probe()",
        str(Path.cwd()),
    ]
    payload = json.dumps({"paths": paths, "paths_to_check": dotted_paths})
    return json.loads(subprocess.check_output(cmd, input=payload, text=True, timeout=60))


def _module_file(root, dotted):
    base = root.joinpath(*dotted.split("."))
    for path in (base.with_suffix(".py"), base / "__init__.py"):
        if path.is_file():
            return path
    return None


def _bindings(body, module, is_pkg):
    """Names bound at one level of a body: name -> (line, kind, re-export target)."""
    found, stars = {}, []
    package = module if is_pkg else module.rpartition(".")[0]
    for node in body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found.setdefault(node.name, (node.lineno, "def", None))
        elif isinstance(node, ast.ClassDef):
            found.setdefault(node.name, (node.lineno, "class", None))
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    found.setdefault(t.id, (node.lineno, "value", None))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            found.setdefault(node.target.id, (node.lineno, "value", None))
        elif isinstance(node, ast.ImportFrom):
            base = package
            for _ in range(max(0, node.level - 1)):
                base = base.rpartition(".")[0]
            source = (
                (base + "." + node.module if node.module else base) if node.level else node.module
            )
            for alias in node.names:
                if alias.name == "*":
                    stars.append(source)
                else:
                    found.setdefault(
                        alias.asname or alias.name, (node.lineno, "import", (source, alias.name))
                    )
        elif isinstance(node, ast.Import):
            for alias in node.names:
                found.setdefault(
                    alias.asname or alias.name.split(".")[0], (node.lineno, "module", None)
                )
        elif isinstance(node, (ast.If, ast.Try)):
            inner = node.body + node.orelse + getattr(node, "finalbody", [])
            sub, sub_stars = _bindings(inner, module, is_pkg)
            for k, v in sub.items():
                found.setdefault(k, v)
            stars += sub_stars
    return found, stars


def _anywhere(body, name):
    """Line of a definition named `name` anywhere in a module, e.g. on a metaclass."""
    for node in ast.walk(ast.Module(body=body, type_ignores=[])):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name == name:
                return node.lineno
    return None


def _resolve(root, module, chain, depth=0):
    path = _module_file(root, module)
    if path is None or depth > 8:
        return None, None, None
    rel = path.relative_to(root).as_posix()
    if not chain:
        return True, rel, 1
    body = ast.parse(path.read_bytes()).body
    names, stars = _bindings(body, module, path.name == "__init__.py")
    head, rest = chain[0], chain[1:]
    if head not in names:
        if _module_file(root, module + "." + head):
            return _resolve(root, module + "." + head, rest, depth + 1)
        for star in stars:
            found = _resolve(root, star, chain, depth + 1)
            if found[0]:
                return found
        if "__getattr__" in names:
            return None, rel, None  # lazy module attribute, resolved below
        return False, rel, None
    line, kind, target = names[head]
    if kind == "import":
        src_module, orig = target
        if _module_file(root, src_module + "." + orig):
            return _resolve(root, src_module + "." + orig, rest, depth + 1)
        if _module_file(root, src_module):
            return _resolve(root, src_module, [orig, *rest], depth + 1)
        return (True, rel, line) if not rest else (None, rel, line)  # from another package
    if not rest:
        return True, rel, line
    if kind != "class":
        return None, rel, line
    cls = next(n for n in body if isinstance(n, ast.ClassDef) and n.name == head)
    for i, name in enumerate(rest):
        members, _ = _bindings(cls.body, module, False)
        if name not in members:
            other = _anywhere(body, name) if i == len(rest) - 1 else None
            return (True, rel, other) if other else (False, rel, None)
        line = members[name][0]
        if i < len(rest) - 1:
            cls = next(
                (n for n in cls.body if isinstance(n, ast.ClassDef) and n.name == name), None
            )
            if cls is None:
                return None, rel, line
    return True, rel, line


def _search_package(root, package, chain):
    """For lazily exported names: find the top-level definition in the package."""
    hits = []
    for path in sorted((root / package).rglob("*.py")):
        body = ast.parse(path.read_bytes()).body
        names, _ = _bindings(body, package, False)
        if chain[0] in names and names[chain[0]][1] in ("class", "def"):
            rel = path.relative_to(root).with_suffix("").as_posix().replace("/", ".")
            hits.append(rel.removesuffix(".__init__"))
    for module in sorted(hits, key=len):
        found = _resolve(root, module, chain)
        if found[0] is not None:
            return found
    return False, None, None  # lazy __getattr__ with no definition anywhere in the package


def source_check(root, dotted):
    """Resolve a dotted path statically: (exists or None if unknown, file, line)."""
    parts = dotted.split(".")
    found = _resolve(root, parts[0], parts[1:])
    if found[0] is None and found[2] is None:
        found = _search_package(root, parts[0], parts[1:])
    return found


def build(base):
    from packaging.version import Version

    by_pkg = {}
    for pkg, version, root in releases(base):
        by_pkg.setdefault(pkg, []).append((version, root))
    for versions in by_pkg.values():
        versions.sort(key=lambda v: Version(v[0]))
    cases = []
    for pkg, dotted in CANDIDATES:
        for version, root in by_pkg[pkg]:
            paths = [str(root.resolve())]
            if root.name == "starlette26":
                paths.append(str((base / "old").resolve()))
            if pkg == "fastapi" and root.name == "old":
                paths.insert(0, str((base / "compat").resolve()))
            (exists,) = runtime_check(paths, [dotted])
            src, path, line = source_check(root, dotted)
            cases.append(
                dict(
                    kind="exists",
                    package=pkg,
                    version=version,
                    symbol=dotted,
                    expected=exists,
                    source_agrees=src == exists,
                    path=path if exists else None,
                    line=line if exists else None,
                    question=f"In {pkg} {version}, does `{dotted}` exist?",
                )
            )
    return cases


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--base", type=Path, default=Path(".wheels"))
    p.add_argument("--out", type=Path, default=Path("questions/existence.json"))
    a = p.parse_args()
    cases = build(a.base)
    a.out.write_text(json.dumps(cases, indent=1))
    for c in cases:
        print(
            f"{c['package']:9} {c['version']:8} {c['symbol']:52} {c['expected']!s:5} "
            f"src_agrees={c['source_agrees']} {c['path']}:{c['line']}"
        )
    newest = {}
    for c in cases:
        newest[(c["package"], c["symbol"])] = c  # cases are listed oldest first
    hits = sum(newest[(c["package"], c["symbol"])]["expected"] == c["expected"] for c in cases)
    changed = sum(
        1
        for pkg, sym in {(c["package"], c["symbol"]) for c in cases}
        if len({c["expected"] for c in cases if (c["package"], c["symbol"]) == (pkg, sym)}) > 1
    )
    print(
        f"{len(cases)} questions, {changed} symbols change between releases, "
        f"newest-only answers {hits}/{len(cases)} correctly, "
        f"source agrees on {sum(c['source_agrees'] for c in cases)}/{len(cases)}"
    )
