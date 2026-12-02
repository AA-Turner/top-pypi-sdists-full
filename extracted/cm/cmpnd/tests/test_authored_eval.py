"""`cmpnd evals push <file>` stages the author's own eval file.

Each test runs the real import check in a real child process against a real staged ZIP.
"""

from __future__ import annotations

import json
import zipfile
from io import BytesIO
from pathlib import Path

import pytest

from cmpnd import authored

_EVAL = """import dspy

devset = [
    dspy.Example(question="2+2", answer="4").with_inputs("question"),
    dspy.Example(question="3+3", answer="6").with_inputs("question"),
]


def arithmetic(example, pred):
    return float(example.answer == pred.answer)


evaluate = dspy.Evaluate(devset=devset, metric=arithmetic, failure_score=0.25, display_progress=False)
"""


def _write(tmp_path: Path, body: str, name: str = "holdout.py") -> Path:
    file = tmp_path / name
    file.write_text(body)
    return file


def _members(bundle: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(BytesIO(bundle)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def test_push_stages_an_authored_eval_file(tmp_path):
    file = _write(tmp_path, _EVAL)

    prepared = authored.prepare_eval_file(file)

    members = _members(prepared.eval_bundle)
    manifest = json.loads(members["manifest.json"])
    assert manifest["authored"] is True
    assert manifest["metric"] == "holdout.py"
    assert manifest["metric_entrypoint"] == "arithmetic"
    assert "devset.ndjson" in members and "devset.ndjson" not in manifest["members"]
    assert manifest["members"] == ["manifest.json", "holdout.py"]
    assert members["holdout.py"] == file.read_bytes()
    rows = [json.loads(line) for line in members["devset.ndjson"].decode().splitlines()]
    assert rows[0] == {"inputs": {"question": "2+2"}, "labels": {"answer": "4"}}
    assert "trainset.ndjson" not in members and "valset.ndjson" not in members
    facts = prepared.facts
    assert (facts.input_fields, facts.label_fields, facts.example_count) == (["question"], ["answer"], 2)
    assert facts.failure_score == 0.25


def test_push_stages_stdin(tmp_path):
    prepared = authored.prepare_eval_stdin(_EVAL.encode())

    assert json.loads(_members(prepared.eval_bundle)["manifest.json"])["metric"] == "eval.py"


def test_push_refuses_a_file_with_no_evaluate(tmp_path):
    file = _write(tmp_path, "import dspy\nx = 1\n")

    with pytest.raises(ValueError, match="dspy.Evaluate"):
        authored.prepare_eval_file(file)


def test_push_refuses_a_file_with_two_evaluates(tmp_path):
    file = _write(tmp_path, _EVAL + "\nother = dspy.Evaluate(devset=devset, metric=arithmetic)\n")

    with pytest.raises(ValueError, match="exactly one"):
        authored.prepare_eval_file(file)


def test_push_refuses_a_lambda_metric(tmp_path):
    body = _EVAL.replace("metric=arithmetic", "metric=lambda example, pred: 1.0")

    with pytest.raises(ValueError, match="lambda"):
        authored.prepare_eval_file(_write(tmp_path, body))


def test_push_refuses_a_one_argument_metric(tmp_path):
    body = _EVAL.replace("def arithmetic(example, pred):", "def arithmetic(example):")

    with pytest.raises(ValueError, match="example, pred"):
        authored.prepare_eval_file(_write(tmp_path, body))


def test_push_records_the_default_lm_and_declared_judges(tmp_path):
    body = _EVAL.replace("def arithmetic(example, pred):", "def arithmetic(example, pred, lms=None):")
    body += '\ndspy.configure(lm=dspy.LM("openai/gpt-6-luna"))\nlms = {"grader": dspy.LM("openai/gpt-6-luna")}\n'

    judges = authored.prepare_eval_file(_write(tmp_path, body)).facts.judges

    assert set(judges) == {"judge-lm", "grader"}
    assert judges["grader"]["model"] == "openai/gpt-6-luna"


def test_push_ships_included_siblings(tmp_path):
    (tmp_path / "helpers.py").write_text("SCALE = 1.0\n")
    body = _EVAL.replace("import dspy\n", "import dspy\nfrom helpers import SCALE\n").replace(
        "float(", "SCALE * float("
    )
    file = _write(tmp_path, body)

    prepared = authored.prepare_eval_file(file, includes=[tmp_path / "helpers.py"])

    assert "helpers.py" in _members(prepared.eval_bundle)


def test_push_ships_a_metric_that_calls_an_included_module(tmp_path):
    (tmp_path / "grading.py").write_text("def grade(example, pred):\n    return float(example.answer == pred.answer)\n")
    body = _EVAL.replace("import dspy\n", "import dspy\nimport grading\n").replace(
        "return float(example.answer == pred.answer)", "return grading.grade(example, pred)"
    )
    file = _write(tmp_path, body)

    prepared = authored.prepare_eval_file(file, includes=[tmp_path / "grading.py"])

    members = _members(prepared.eval_bundle)
    assert "grading.py" in members
    assert json.loads(members["manifest.json"])["metric_entrypoint"] == "arithmetic"


_SHARED_JUDGE = 'import cmpnd\n\nlms = {"judge": cmpnd.SystemOne("typesafe/jev-latest")}\n'

_JUDGED_EVAL = """import cmpnd
import dspy

import shared

devset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]

lms = {"judge": cmpnd.SystemOne("typesafe/jev-latest")}


def judged(example, pred, lms=None):
    return 1.0


evaluate = dspy.Evaluate(devset=devset, metric=judged, display_progress=False)
"""


def test_push_refuses_a_declared_lm_no_run_binds_naming_it_and_its_holder(tmp_path):
    (tmp_path / "shared.py").write_text(_SHARED_JUDGE)
    file = _write(tmp_path, _JUDGED_EVAL)

    with pytest.raises(ValueError) as refused:
        authored.prepare_eval_file(file, includes=[tmp_path / "shared.py"])

    message = str(refused.value)
    assert message.splitlines() == [
        "holdout.py creates an LM it doesn't use: cmpnd.SystemOne('typesafe/jev-latest') in shared.lms['judge'].",
        "Evals don't support LMs outside the eval file's `lms` dict yet, even unused ones.",
        "Remove it, or add it to the `lms` dict of holdout.py.",
    ]


def test_push_accepts_an_eval_that_binds_the_judge_it_imports(tmp_path):
    (tmp_path / "shared.py").write_text(_SHARED_JUDGE)
    body = _JUDGED_EVAL.replace(
        'lms = {"judge": cmpnd.SystemOne("typesafe/jev-latest")}\n', "from shared import lms  # noqa: F401\n"
    )
    file = _write(tmp_path, body)

    prepared = authored.prepare_eval_file(file, includes=[tmp_path / "shared.py"])

    assert set(prepared.facts.judges) == {"judge"}


_DECLARED_DEFAULT_JUDGE = """import cmpnd
import dspy

devset = [dspy.Example(question="2+2", answer="4").with_inputs("question")]

judge = dspy.LM("openai/gpt-6-luna")
cmpnd.configure_lm(judge, supports_reasoning=True)
dspy.configure(lm=judge)


def judged(example, pred):
    return 1.0


evaluate = dspy.Evaluate(devset=devset, metric=judged, display_progress=False)
"""


def test_push_refuses_a_capability_declaration_on_the_default_judge_naming_the_fix(tmp_path):
    file = _write(tmp_path, _DECLARED_DEFAULT_JUDGE)

    with pytest.raises(ValueError) as refused:
        authored.prepare_eval_file(file)

    assert str(refused.value).splitlines() == [
        "holdout.py declares capabilities for its default judge LM('openai/gpt-6-luna') in holdout.judge, "
        "which dspy.settings.lm holds as judge-lm.",
        "Evals don't support a capability declaration on the default judge yet.",
        "Name the judge in the `lms` dict of holdout.py instead, and have the metric take `lms=None` "
        "and select the judge by its name.",
    ]


def test_push_names_the_default_judge_and_another_unbound_lm_apart(tmp_path):
    (tmp_path / "shared.py").write_text(_SHARED_JUDGE)
    body = _DECLARED_DEFAULT_JUDGE.replace("import dspy\n", "import dspy\n\nimport shared  # noqa: F401\n", 1)
    file = _write(tmp_path, body)

    with pytest.raises(ValueError) as refused:
        authored.prepare_eval_file(file, includes=[tmp_path / "shared.py"])

    lines = str(refused.value).splitlines()
    assert lines[0].startswith("holdout.py declares capabilities for its default judge LM('openai/gpt-6-luna')")
    assert lines[3:] == [
        "holdout.py creates an LM it doesn't use: cmpnd.SystemOne('typesafe/jev-latest') in shared.lms['judge'].",
        "Evals don't support LMs outside the eval file's `lms` dict yet, even unused ones.",
        "Remove it, or add it to the `lms` dict of holdout.py.",
    ]
