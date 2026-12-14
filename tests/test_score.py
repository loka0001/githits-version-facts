import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from score import parse_answer, score_run, summarize  # noqa: E402

KEY = {
    "w": [
        dict(n=1, kind="signature", expected=True, path="pkg/a.py", line=10, changes=True),
        dict(n=2, kind="exists", expected=False, path=None, line=None, changes=True),
        dict(n=3, kind="exists", expected=True, path="pkg/b.py", line=5, changes=False),
    ]
}


def write(run, answer, confidence="high", name="final.json"):
    d = run / "workloads" / "w"
    d.mkdir(parents=True)
    (d / name).write_text(json.dumps(dict(status="success", answer=answer, confidence=confidence)))


def test_parse_answer_formats():
    text = "1: YES pkg/a.py:10\n2. no\n3) **YES** see ./pkg/b.py:7 for details\n1: NO"
    assert parse_answer(text) == {
        1: (True, "pkg/a.py", 10),
        2: (False, None, None),
        3: (True, "pkg/b.py", 7),
    }


def test_score_counts_and_citations(tmp_path):
    write(tmp_path, "1: YES pkg/a.py:12\n2: YES\n")
    rows, workloads = score_run(tmp_path, KEY)
    s = summarize(rows, workloads)
    assert [r["verdict"] for r in rows] == ["correct", "wrong", "missing"]
    assert rows[0]["cited"]
    assert s["all"] == dict(n=3, correct=1)
    assert s["workloads_wrong_at_high_confidence"] == ["w"]


def test_citation_outside_tolerance(tmp_path):
    write(tmp_path, "1: YES pkg/a.py:40\n2: NO\n3: YES other.py:5")
    rows, _ = score_run(tmp_path, KEY)
    assert [r["verdict"] for r in rows] == ["correct"] * 3
    assert not rows[0]["cited"] and not rows[2]["cited"]


def test_missing_and_invalid_final(tmp_path):
    rows, workloads = score_run(tmp_path, KEY)
    assert {r["verdict"] for r in rows} == {"missing"}
    write(tmp_path, "garbage", name="invalid-final.json")
    _, workloads = score_run(tmp_path, KEY)
    assert workloads["w"]["state"] == "invalid"


def test_shipped_key_is_consistent():
    key = json.loads((ROOT / "answers.json").read_text())
    questions = [q for qs in key.values() for q in qs]
    assert len(key) == 16 and len(questions) == 70
    for qs in key.values():
        assert [q["n"] for q in qs] == list(range(1, len(qs) + 1))
    assert all(q["path"] for q in questions if q["expected"])
