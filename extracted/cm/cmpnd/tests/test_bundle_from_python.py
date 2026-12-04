"""A deploy from Python writes the authored bundle, and plain Python imports it.

Each case builds a live program, gives every predictor distinctive instructions and
demos, writes the bundle `cmpnd.Client.deploy_program` uploads, unpacks it, and imports
`entrypoint.py` in a fresh interpreter. The program that import binds must have the
live program's state, and the import must not load cmpnd.

The classes and tools sit at module scope because `inspect.getsource` reads them back
from this file, as it reads them from a user's notebook or module.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

dspy = pytest.importorskip("dspy")

from cmpnd import authored, packaging  # noqa: E402


class _Answer(dspy.Signature):
    """Answer the question."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField(desc="one word")


class _TwoStep(dspy.Module):
    def __init__(self):
        super().__init__()
        self.topic = dspy.Predict("question -> topic")
        self.answer = dspy.ChainOfThought(_Answer)

    def forward(self, question):
        topic = self.topic(question=question).topic
        return self.answer(question=f"{topic}: {question}")


class _Inner(dspy.Module):
    def __init__(self):
        super().__init__()
        self.answer = dspy.Predict("question -> answer")

    def forward(self, question):
        return self.answer(question=question)


class _Middle(dspy.Module):
    def __init__(self):
        super().__init__()
        self.inner = _Inner()
        self.check = dspy.Predict("answer -> verdict")

    def forward(self, question):
        answer = self.inner(question=question).answer
        return self.check(answer=answer)


class _Outer(dspy.Module):
    def __init__(self):
        super().__init__()
        self.middle = _Middle()

    def forward(self, question):
        return self.middle(question=question)


class _NeedsArguments(dspy.Module):
    def __init__(self, depth):
        super().__init__()
        self.answer = dspy.Predict("question -> answer")
        self.depth = depth


class _HasDefaults(dspy.Module):
    def __init__(self, depth=2, *args, **kwargs):
        super().__init__()
        self.answer = dspy.Predict("question -> answer")


class _Configurable(dspy.Module):
    """A constructor whose default builds a different program than the live one."""

    def __init__(self, check=True):
        super().__init__()
        self.answer = dspy.Predict("question -> answer")
        if check:
            self.check = dspy.Predict("answer -> verdict")


class _Lean(_Configurable):
    def __init__(self, check=False):
        super().__init__(check=check)


def _add(x: int, y: int) -> int:
    """Add two numbers."""
    return x + y


def _capital(country: str) -> str:
    """Name a country's capital."""
    return {"France": "Paris"}.get(country, "unknown")


def _distinctive(module: Any) -> Any:
    """Give every predictor its own instructions and one demo, as an optimizer would."""
    for name, predictor in module.named_predictors():
        predictor.signature = predictor.signature.with_instructions(f"Distinct instructions for {name}.")
        predictor.demos = [dspy.Example(**{field: f"{name}-{field}" for field in predictor.signature.fields})]
    return module


def _members(bundle: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def _unpack(bundle: bytes, directory: Path) -> None:
    for name, contents in _members(bundle).items():
        (directory / name).parent.mkdir(parents=True, exist_ok=True)
        (directory / name).write_bytes(contents)


def _imported(bundle: bytes, directory: Path) -> dict[str, Any]:
    """Unpack the bundle and import ``entrypoint.py`` with plain Python, away from this process."""
    _unpack(bundle, directory)
    return _import_entrypoint(directory)


def _import_entrypoint(directory: Path) -> dict[str, Any]:
    script = (
        "import json, sys\n"
        "sys.path.insert(0, '.')\n"
        "import entrypoint\n"
        "print(json.dumps({'state': entrypoint.program.dump_state(), 'cmpnd': 'cmpnd' in sys.modules}))\n"
    )
    done = subprocess.run(
        [sys.executable, "-I", "-c", script],
        cwd=directory,
        env={"PATH": os.environ.get("PATH", "")},
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return {**json.loads(done.stdout.strip().splitlines()[-1]), "stderr": done.stderr}


def _json(value: Any) -> Any:
    return json.loads(json.dumps(value))


def _flex() -> Any:
    if not hasattr(dspy, "Flex"):
        pytest.skip(f"dspy {dspy.__version__} has no dspy.Flex")
    flex = dspy.Flex(_Answer)
    rewritten = flex.module_src.replace("Answer the question.", "Answer in one word.") + "\n# rewritten by GEPA\n"
    flex.load_state({"module_src": rewritten, "lm": None})
    return flex


def _rlm() -> Any:
    if not hasattr(dspy, "RLM"):
        pytest.skip(f"dspy {dspy.__version__} has no dspy.RLM")
    return _distinctive(dspy.RLM("question -> answer", tools=[_capital]))


PROGRAMS = {
    "predict": lambda: _distinctive(dspy.Predict("question -> answer")),
    "chain_of_thought_with_a_signature_class": lambda: _distinctive(dspy.ChainOfThought(_Answer)),
    "composed_module": lambda: _distinctive(_TwoStep()),
    "nested_two_levels": lambda: _distinctive(_Outer()),
    "react_with_python_tools": lambda: _distinctive(dspy.ReAct(_Answer, tools=[_add, _capital], max_iters=3)),
    "flex_with_rewritten_code": _flex,
    "rlm": _rlm,
}


_IMPORT_ALL = """
import json, sys
answers = {}
for directory in sys.argv[1:]:
    for name in ("program", "entrypoint"):
        sys.modules.pop(name, None)
    sys.path.insert(0, directory)
    import entrypoint
    answers[directory] = {"state": entrypoint.program.dump_state(), "cmpnd": "cmpnd" in sys.modules}
    sys.path.remove(directory)
print(json.dumps(answers))
"""


@dataclass
class _RoundTrip:
    live: Any
    bundle: bytes
    imported: dict[str, Any]


@pytest.fixture(scope="module")
def round_trips(tmp_path_factory) -> dict[str, _RoundTrip | str]:
    """Every case's live program and what plain Python imports from its bundle.

    One child process imports every case's `entrypoint.py` in turn, each from its own
    directory, so the suite pays for one DSPy import rather than one per case. A case
    this DSPy cannot build maps to the reason it is skipped.
    """
    built: dict[str, Any] = {}
    bundles: dict[str, bytes] = {}
    skipped: dict[str, str] = {}
    directories: dict[str, Path] = {}
    for case, build in PROGRAMS.items():
        try:
            built[case] = build()
        except pytest.skip.Exception as reason:
            skipped[case] = str(reason)
            continue
        with dspy.context(lm=dspy.LM("openai/gpt-4o-mini", temperature=0.2)):
            bundles[case] = packaging.generate_source_zip(built[case])
        directories[case] = tmp_path_factory.mktemp(case)
        _unpack(bundles[case], directories[case])
    done = subprocess.run(
        [sys.executable, "-I", "-c", _IMPORT_ALL, *(str(path) for path in directories.values())],
        env={"PATH": os.environ.get("PATH", "")},
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    answers = json.loads(done.stdout.strip().splitlines()[-1])
    return {
        **skipped,
        **{case: _RoundTrip(built[case], bundles[case], answers[str(path)]) for case, path in directories.items()},
    }


def _round_trip(round_trips: dict[str, _RoundTrip | str], case: str) -> _RoundTrip:
    found = round_trips[case]
    if isinstance(found, str):
        pytest.skip(found)
    return found


@pytest.mark.parametrize("case", sorted(PROGRAMS))
def test_plain_python_imports_the_live_programs_state(case, round_trips):
    trip = _round_trip(round_trips, case)

    assert trip.imported["state"] == _json(trip.live.dump_state())
    assert trip.imported["cmpnd"] is False, "the generated files use DSPy alone"


def test_the_flex_code_and_the_nested_predictors_are_restored_by_one_load(round_trips):
    """`module_src` and every nested predictor come back from the whole program's saved document."""
    imported = _round_trip(round_trips, "flex_with_rewritten_code").imported
    assert imported["state"]["module_src"].endswith("# rewritten by GEPA\n")

    imported = _round_trip(round_trips, "nested_two_levels").imported
    assert imported["state"]["middle.inner.answer"]["signature"]["instructions"] == (
        "Distinct instructions for middle.inner.answer."
    )


def test_every_member_is_importable_python_or_json_and_carries_no_state_marker(round_trips):
    members = _members(_round_trip(round_trips, "composed_module").bundle)

    assert set(members) == {"manifest.json", "program.py", "program.json", "entrypoint.py"}
    for name, contents in members.items():
        text = contents.decode()
        assert ".load_state({" not in text, name
        assert "__cmpnd" not in text, name
        if name.endswith(".py"):
            compile(text, name, "exec")
        else:
            json.loads(text)


def test_the_manifest_states_an_authored_bundle(round_trips):
    members = _members(_round_trip(round_trips, "predict").bundle)
    manifest = json.loads(members["manifest.json"])

    assert manifest["authored"] is True
    assert manifest["source_format"] == "authored"
    assert manifest["program"] == "entrypoint.py"
    assert manifest["entrypoint"] == "program"
    assert manifest["members"] == ["manifest.json", *sorted(set(members) - {"manifest.json"})]
    assert manifest["dependency_versions"]["dspy"] == dspy.__version__
    # The member entrypoint.py loads is the version's state, which serve answers as
    # the state it records.
    assert manifest["state"] == "program.json" == packaging.STATE_MEMBER
    assert "program.json" in members


def test_the_entrypoint_builds_the_class_with_no_arguments_and_loads_the_saved_document():
    files = packaging.generate_program_files(_TwoStep())

    assert "from program import _TwoStep" in files.entrypoint
    assert "program = _TwoStep()" in files.entrypoint
    assert 'program.load(Path(__file__).with_name("program.json"))' in files.entrypoint.replace("'", '"')
    assert "class _TwoStep(dspy.Module):" in files.program
    assert "class _Answer(dspy.Signature):" in files.program


def test_the_entrypoint_configures_the_programs_lm_without_a_key():
    lm = dspy.LM("openai/gpt-4o-mini", temperature=0.3, api_key="sk-not-a-real-key")
    with dspy.context(lm=lm):
        files = packaging.generate_program_files(dspy.Predict("question -> answer"))

    assert 'dspy.configure(lm=dspy.LM("openai/gpt-4o-mini"' in files.entrypoint
    assert "temperature=0.3" in files.entrypoint
    assert "sk-not-a-real-key" not in files.entrypoint + files.program + files.state


def test_a_class_whose_constructor_needs_arguments_is_refused():
    with pytest.raises(ValueError) as refused:
        packaging.generate_program_files(_NeedsArguments(depth=3))

    message = str(refused.value)
    assert "_NeedsArguments" in message
    assert "depth" in message
    assert "cmpnd deploy FILE PROGRAM_NAME" in message


def test_a_constructor_with_only_optional_arguments_is_accepted():
    files = packaging.generate_program_files(_HasDefaults())
    assert "program = _HasDefaults()" in files.entrypoint


def test_program_json_is_the_document_module_save_writes(tmp_path):
    """The download ships `program.json` in DSPy's save format, so the upload does too."""
    live = _distinctive(_TwoStep())
    saved = tmp_path / "saved.json"
    live.save(str(saved))
    files = packaging.generate_program_files(live)

    document = json.loads(files.state)
    assert set(document["metadata"]["dependency_versions"]) == set(
        json.loads(saved.read_text())["metadata"]["dependency_versions"]
    )
    assert {key: value for key, value in document.items() if key != "metadata"} == _json(live.dump_state())

    rebuilt = _TwoStep()
    (tmp_path / "program.json").write_text(files.state)
    rebuilt.load(str(tmp_path / "program.json"))
    assert rebuilt.dump_state() == live.dump_state()


def test_a_different_python_or_dspy_only_warns_and_still_loads(round_trips, tmp_path):
    """The worker's Python and DSPy differ from the laptop's, and `Module.load` only warns."""
    trip = _round_trip(round_trips, "predict")
    live = trip.live
    _unpack(trip.bundle, tmp_path)
    document = json.loads((tmp_path / "program.json").read_text())
    document["metadata"]["dependency_versions"]["python"] = "3.0"
    document["metadata"]["dependency_versions"]["dspy"] = "0.1.0"
    (tmp_path / "program.json").write_text(json.dumps(document))

    imported = _import_entrypoint(tmp_path)

    assert imported["state"] == _json(live.dump_state())
    assert "mismatch of python version" in imported["stderr"]
    assert "mismatch of dspy version" in imported["stderr"]


@pytest.mark.parametrize(
    ("live", "named"),
    [
        (lambda: _Configurable(check=False), "rebuilt program has the predictor 'check'"),
        (lambda: _Lean(check=True), "saved state has the predictor 'check'"),
    ],
    ids=["missing_from_the_state", "extra_in_the_state"],
)
def test_a_constructor_that_builds_other_predictors_is_refused(live, named):
    """`_Configurable()` builds `check`, and a live `_Configurable(check=False)` has none,
    so the state the deploy saved cannot load into the program it rebuilds. The other
    way round, as for `_Lean`, DSPy would load the state and drop `check` without a word."""
    with pytest.raises(ValueError) as refused:
        packaging.generate_program_files(live())
    message = str(refused.value)
    assert named in message
    assert "cmpnd deploy FILE PROGRAM_NAME" in message


def test_the_import_check_names_the_predictor_a_saved_state_lacks(tmp_path):
    """A file that loads a saved state into a program with other predictors fails its
    import in DSPy's `load_state`, and the check names the predictor, not an environment variable."""
    saved = tmp_path / "program.json"
    _Configurable(check=False).save(str(saved))
    source = tmp_path / "program.py"
    source.write_text(
        "from pathlib import Path\n"
        "import dspy\n"
        "class Configurable(dspy.Module):\n"
        "    def __init__(self):\n"
        "        super().__init__()\n"
        "        self.answer = dspy.Predict('question -> answer')\n"
        "        self.check = dspy.Predict('answer -> verdict')\n"
        "program = Configurable()\n"
        "program.load(Path(__file__).with_name('program.json'))\n"
    )
    with pytest.raises(authored.SourceCheckError) as refused:
        authored.prepare_file(source, includes=[saved])
    message = str(refused.value)
    assert "rebuilt program has the predictor 'check'" in message
    assert "cmpnd deploy FILE PROGRAM_NAME" in message
    assert "environment" not in message
