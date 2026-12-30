# Version facts: an answer-quality suite for the GitHits agentic evals

[![ci](https://github.com/loka0001/githits-version-facts/actions/workflows/ci.yml/badge.svg)](https://github.com/loka0001/githits-version-facts/actions/workflows/ci.yml)

![Reference scores: pinned answers 70/70, newest-release-only 46/70, always-yes 46/70 with no correct citations](docs/screenshot.png)

An independent suite, not affiliated with GitHits.

The GitHits agentic harness records what an agent did: tool calls, metrics,
`final.json`. Its README is clear that the CI run "does not judge answer
quality", and the outside study in githits-cli #419 (300 trials) also notes
that accuracy was not independently measured. So today a run shows how an agent
reached its answer, but not whether the answer was right.

This repository adds that missing measurement for the question GitHits is
built around: **is the answer true for the exact release the user is on?**

- **16 workloads, 70 questions**, in the harness's own workload format, one
  workload per `pypi:<name>@<version>`. They cover 8 widely used packages, each
  at two releases on either side of a breaking change: httpx, flask, werkzeug,
  starlette, fastapi, pydantic, click and urllib3.
- **48 of the 70 answers change between the two releases.** A tool that reads
  the latest source, or the model's memory of it, will get these wrong for the
  older release.
- **`score.py`** reads `<run>/workloads/<id>/final.json` straight from a harness
  run (local, or downloaded from CI) and reports correct, wrong and missing
  answers, whether each YES cites the right file and line, and which workloads
  were wrong at `high` confidence. It uses the standard library only.
- **Every expected answer is checked two independent ways**: once against the
  release's source, and once by importing that exact release and asking Python.
  Both agree on all 70.

## What the scorer separates

These are three reference answer sets, written in the harness layout and scored
by `score.py` (`python baselines.py`):

| Answer set | All questions | Release-dependent | Older release, release-dependent | YES with correct citation |
| --- | ---: | ---: | ---: | ---: |
| Pinned to the asked release | 70/70 | 48/48 | 24/24 | 46/46 |
| Newest release only | 46/70 | 24/48 | **0/24** | 22/32 |
| "YES" to everything | 46/70 | 24/48 | 14/24 | 0/46 |

Two points matter for an eval:

1. **Answering from the newest release gets every older-release question wrong
   where the API changed.** That failure is exactly what version-aware retrieval
   is meant to prevent, and this suite isolates it.
2. **Accuracy alone is not enough.** A careless "YES to everything" scores the
   same 46/70 as the newest-only answer set. The citation check separates them:
   a real lookup cites the definition, while a guess does not. Even the
   newest-only answers that happen to be right cite the right line only 22 of
   32 times, because definitions move between releases.

So a GitHits run and a no-GitHits run of the same agent can be compared on
correctness, not only on tool-call counts.

## Example workload

`workloads/version-facts-flask-3-0-3.md`:

```
# Workload: Version-Pinned API Facts for pypi:flask@3.0.3

Answer each question for exactly `pypi:flask@3.0.3`. Other releases
of the same package may give different answers.

1. Does `send_file` in `flask/helpers.py` explicitly declare a parameter named `attachment_filename`? Do not count `**kwargs`.
2. Does `send_file` in `flask/helpers.py` explicitly declare a parameter named `cache_timeout`? Do not count `**kwargs`.
3. Does `flask.Markup` exist? ...
4. Does `flask.helpers.send_from_directory` exist? ...
5. Does `flask.json.JSONEncoder` exist? ...

In `answer`, put one line per question, in order, in exactly this form:
    1: YES <file>:<line>
    2: NO
```

The prompts are neutral: they never mention GitHits, so they work in the
`discovery`, `intent` and `full` scenarios unchanged. The harness appends its
own reporting prompt. The only extra requirement is the numbered line format,
which is what makes automatic scoring possible.

## Running it with the harness

```sh
# in this repository
python export.py                       # workloads/, suites.fragment.json, answers.json

# in githits-cli
cp ../version-facts/workloads/*.md eval/agentic/workloads/
# merge suites.fragment.json into eval/agentic/suites.json (suite "version-facts")
bun run agent:e2e:suite ...            # as for any other suite

# back here, on one or more run directories
python score.py path/to/run-a path/to/run-b --json scores.json
```

Example output:

```
path/to/run-a
  all questions         61/70 (87%)
  release-dependent     40/48 (83%)
  same in both releases 21/22 (95%)
  YES with citation     38/41 (93%)
  wrong 8, missing 1, no final.json 0/16
  wrong at high confidence: version-facts-pydantic-1-10-13
```

(That run is illustrative. The real numbers are whatever your agents produce.)
`answers.json` is the answer key. Like the upgrade-review fixtures, keep it out
of the agent's workspace.

## How the answers were established

| Step | File | What it does |
| --- | --- | --- |
| Signature facts | `signatures.py` | Downloads each release's sdist from PyPI, checks its SHA-256 against PyPI's, and reads the parameter list of one function with `ast`. The archive URL and hash are stored with each question. |
| Runtime check | `verify.py` | Installs every release into `.wheels/`, imports each one in a clean `python -I -S` process, and checks each answer with `inspect.signature`. It also builds a SQLite index of 8,756 definitions and answers the questions from it, pinned and newest-only: 32/32 against 16/32. |
| Existence facts | `existence.py` | For 19 symbols × 2 releases, resolves the dotted path by importing the real release. Independently, it follows the release's source (re-exports, star imports, lazy `__getattr__`, class attributes) to find the file and line for the citation. Source and runtime agree on 38/38. |
| Workloads | `export.py` | Writes the harness workloads, the suite fragment and the answer key. |
| Scoring | `score.py`, `baselines.py` | Scores harness runs and the three reference sets above. |

Some of the 9 symbols that change are the classic upgrade breakers:
`werkzeug.urls.url_quote` and `url_parse` (removed in 3.0, the cause of many
broken Flask installs), `flask.json.JSONEncoder` and `flask.Markup` (removed in
Flask 3), `pydantic.BaseModel.model_dump` and `field_validator` (new in v2),
`click.get_terminal_size` (removed in 8), and urllib3's
`Retry.DEFAULT_METHOD_WHITELIST`. The parameter changes include httpx `proxies`
and `app`, `Field(allow_mutation=...)`, and `Retry(method_whitelist=...)`.

## Reproduce

Python 3.11 or later, on Linux or macOS.

```sh
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python verify.py --install     # installs the 16 releases into .wheels/ (about 45 MB)
python existence.py
python export.py
python baselines.py
pytest -q
```

`python signatures.py` rebuilds `questions/signatures.json` from PyPI. The
committed copy is what the other steps use.

## Extending it

Adding a package is one line in `signatures.py` or `existence.py`, plus a pin in
`runtime/*.txt`. Both checks run again, and a question goes into the key only
when source and runtime agree. Natural next steps are npm packages (the same
idea, using `npm pack` and the TypeScript compiler API) and a few deliberately
ambiguous prompts that leave out the version, to see whether the agent asks or
assumes.

CI runs the scorer tests and checks that the committed reference scores still come out of the committed answer key. It does not rebuild the answer key from PyPI.

## License

[MIT](LICENSE) for this repository. The questions describe third-party packages, which keep their own licenses.
