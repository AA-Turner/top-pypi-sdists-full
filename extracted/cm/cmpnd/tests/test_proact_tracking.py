"""The SDK finds an installed cmpnd_proact by itself, and works without one."""

import importlib.util
import inspect
import sys

import dspy
import httpx
import pytest

import cmpnd
from cmpnd import (
    _exporter_pool,
    _proact_tracking,
    _side_questions_patch,
    configuration,
    context,
    exporter,
    exporter_http,
)

PACKAGE = """
import dspy

calls = []


class Optimizer(dspy.teleprompt.Teleprompter):
    def compile(self, student, *, trainset, teacher=None, valset=None, **kwargs):
        calls.append("compile")
        return student


def is_proact(optimizer):
    return isinstance(optimizer, Optimizer)


def run_tracked_compile(
    optimizer, student, *, trainset, valset, run_original, client_config=None, exporter_override=None
):
    calls.append(("tracked", client_config is not None, exporter_override is not None))
    return run_original()


def patch_proact():
    calls.append("patch")


def unpatch_proact():
    calls.append("unpatch")
"""


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.setattr(_proact_tracking, "_warned", False)
    monkeypatch.delitem(sys.modules, "cmpnd_proact", raising=False)
    saved = list(dspy.settings.callbacks or [])
    yield
    cmpnd.de_instrument()
    context.clear_context()
    configuration._config = None
    dspy.settings.configure(callbacks=saved)
    exporter.shutdown_exporter()
    _exporter_pool._reset_for_tests()
    sys.modules.pop("cmpnd_proact", None)


@pytest.fixture
def install(tmp_path, monkeypatch):
    def write(source: str) -> None:
        (tmp_path / "cmpnd_proact.py").write_text(source)
        monkeypatch.syspath_prepend(str(tmp_path))

    return write


@pytest.fixture
def offline(monkeypatch):
    """Give each exporter a server that answers every request, so no test waits for one."""
    real = exporter_http.BatchExporter
    answer = httpx.MockTransport(lambda request: httpx.Response(200, json={}))
    monkeypatch.setattr(
        "cmpnd.exporter_http.BatchExporter", lambda config, transport=None: real(config, transport=answer)
    )


@pytest.mark.skipif(importlib.util.find_spec("cmpnd_proact") is not None, reason="cmpnd-proact is installed")
def test_nothing_happens_without_the_package(caplog):
    assert _proact_tracking.tracking_package() is None
    assert _proact_tracking.is_proact(object()) is False
    _proact_tracking.patch_proact()
    _proact_tracking.unpatch_proact()
    assert caplog.text == ""


def test_auto_instrument_patches_and_de_instrument_restores(install):
    install(PACKAGE)
    configuration.configure(api_key="test", endpoint="http://localhost:9999")
    cmpnd.auto_instrument()
    package = sys.modules["cmpnd_proact"]
    assert package.calls == ["patch"]
    cmpnd.de_instrument()
    assert package.calls == ["patch", "unpatch"]


def test_a_client_records_the_compile_on_its_own_account(install, offline):
    install(PACKAGE)
    package = _proact_tracking.tracking_package()
    with cmpnd.Client(api_key="test", endpoint="http://localhost:9999") as client:
        program = cmpnd.Program("made-up", module=dspy.Predict("question -> answer"), lm=dspy.LM("openai/none"))
        trainset = [dspy.Example(question="a", answer="b").with_inputs("question")]
        client.optimize_program(program, package.Optimizer(), trainset=trainset)
    assert package.calls == [("tracked", True, True), "compile"]


@pytest.mark.parametrize("source", ["raise RuntimeError('too old')", "def is_proact(optimizer): return True"])
def test_a_package_that_does_not_work_gets_one_warning(install, caplog, source):
    install(source)
    assert _proact_tracking.is_proact(object()) is False
    _proact_tracking.patch_proact()
    assert caplog.text.count("cmpnd-proact does not work with this cmpnd") == 1


def test_a_package_function_that_fails_gets_one_warning(install, caplog):
    functions = ("is_proact", "run_tracked_compile", "patch_proact", "unpatch_proact")
    install("\n".join(f"def {name}(*args):\n    raise RuntimeError('broken')" for name in functions))
    configuration.configure(api_key="test", endpoint="http://localhost:9999")
    cmpnd.auto_instrument()
    assert _proact_tracking.is_proact(object()) is False
    cmpnd.de_instrument()
    assert caplog.text.count("cmpnd-proact does not work with this cmpnd") == 1


def test_the_documented_signature_is_the_one_the_client_calls(install):
    install(PACKAGE)
    package = _proact_tracking.tracking_package()
    expected = inspect.signature(_side_questions_patch._run_tracked_compile).parameters
    assert list(inspect.signature(package.run_tracked_compile).parameters) == list(expected)
