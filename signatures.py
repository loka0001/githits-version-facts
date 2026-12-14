"""Build the signature questions from the published source archives.

Downloads each release's sdist from PyPI, checks its SHA-256 against PyPI's,
and reads the parameter list of one function per release with ast. Nothing is
imported here; verify.py does the runtime check.
"""

import ast
import concurrent.futures
import hashlib
import io
import json
import tarfile
from pathlib import Path

import requests

specs = [
    ("httpx", "0.27.2", "0.28.1", "httpx/_client.py", "Client.__init__", "proxies app"),
    (
        "flask",
        "2.1.3",
        "3.0.3",
        "flask/helpers.py",
        "send_file",
        "attachment_filename cache_timeout",
    ),
    (
        "werkzeug",
        "2.2.3",
        "3.0.3",
        "werkzeug/test.py",
        "Client.set_cookie",
        "server_name origin_only",
    ),
    (
        "starlette",
        "0.26.1",
        "0.38.6",
        "starlette/testclient.py",
        "TestClient.__init__",
        "follow_redirects raise_server_exceptions",
    ),
    (
        "fastapi",
        "0.95.2",
        "0.115.0",
        "fastapi/params.py",
        "Query.__init__",
        "pattern strict",
    ),
    (
        "pydantic",
        "1.10.13",
        "2.10.6",
        "pydantic/fields.py",
        "Field",
        "allow_mutation frozen",
    ),
    (
        "click",
        "7.1.2",
        "8.1.7",
        "click/core.py",
        "Parameter.__init__",
        "shell_complete autocompletion",
    ),
    (
        "urllib3",
        "1.26.18",
        "2.2.3",
        "urllib3/util/retry.py",
        "Retry.__init__",
        "method_whitelist backoff_jitter",
    ),
]


def release(args):
    pkg, v, path, sym, params = args
    res = requests.get(f"https://pypi.org/pypi/{pkg}/{v}/json", timeout=45)
    res.raise_for_status()
    info = next(x for x in res.json()["urls"] if x["packagetype"] == "sdist")
    data = requests.get(info["url"], timeout=90).content
    digest = hashlib.sha256(data).hexdigest()
    if digest != info["digests"]["sha256"]:
        raise ValueError("hash mismatch")
    with tarfile.open(fileobj=io.BytesIO(data)) as z:
        member = min(
            (m for m in z if m.name.endswith("/" + path) and m.isfile()),
            key=lambda m: len(m.name),
        )
        node = ast.parse(z.extractfile(member).read())
    for part in sym.split("."):
        node = next(x for x in reversed(node.body) if getattr(x, "name", None) == part)
    keys = [a.arg for a in node.args.args + node.args.kwonlyargs]
    print(pkg, v, sym, keys, flush=True)
    return [
        dict(
            package=pkg,
            version=v,
            path=path,
            symbol=sym,
            keyword=k,
            expected=k in keys,
            keys=keys,
            line=node.lineno,
            url=info["url"],
            sha256=digest,
            question=f"In {pkg} {v}, does {sym} explicitly declare the keyword {k}? Ignore **kwargs.",
        )
        for k in params.split()
    ]


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        data = [
            row
            for group in pool.map(
                release,
                [(p, v, path, s, k) for p, a, b, path, s, k in specs for v in (a, b)],
            )
            for row in group
        ]
    Path("questions/signatures.json").write_text(json.dumps(data, indent=2))
