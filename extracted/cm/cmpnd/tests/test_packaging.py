"""Tests for cmpnd.packaging — ZIP, markdown, and helper functions."""

import io
import json
import zipfile

import pytest

dspy = pytest.importorskip("dspy")

import re  # noqa: E402 — used by _pattern_metric below

from cmpnd.packaging import (  # noqa: E402
    _extract_lm_state,
    _generate_metric_source,
    _get_module_signature,
    _serialize_constant,
    _signature_to_string,
    generate_source_markdown,
    generate_source_zip,
)

# ---------------------------------------------------------------------------
# Module-level functions for test_metric_with_local_helper.
# Must be at module scope for LOAD_GLOBAL bytecode + inspect.getsource().
# ---------------------------------------------------------------------------


def _count_lines(text: str) -> int:
    """Count non-empty lines in text."""
    return len([line for line in text.strip().splitlines() if line.strip()])


def _haiku_metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
    """Score 1.0 if the haiku has exactly 3 lines, 0.0 otherwise."""
    if _count_lines(prediction.haiku) == 3:
        return 1.0
    return 0.0


def _pattern_metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
    """Score 1.0 if the answer matches a word pattern."""
    return 1.0 if re.match(r"^\w+$", prediction.answer) else 0.0


# ---------------------------------------------------------------------------
# CMP-321: module-level non-callables a metric references must be serialized
# into the generated metric_source.py. The normal way to write a metric is
# helpers + lookup tables / thresholds / compiled regexes at module scope —
# packaging used to follow only *callable* deps, silently dropping these.
#
# _modular_metric reaches three kinds of module-level non-callable:
#   - _ALIAS_TABLE / _INVALID — dict + set, transitively via _normalize()
#   - _COLLAPSE_WS_RE         — compiled regex (also via _normalize)
#   - _MATCH_FLOOR            — float threshold, referenced directly
# ---------------------------------------------------------------------------
_ALIAS_TABLE = {"NRSC": "NATIONAL REPUBLICAN SENATORIAL COMMITTEE", "DNC": "DEMOCRATIC NATIONAL COMMITTEE"}
_INVALID = {"", "none", "n/a", "unknown"}
_MATCH_FLOOR = 0.5
_COLLAPSE_WS_RE = re.compile(r"\s+")


def _normalize(value):
    """Uppercase, collapse whitespace, apply aliases. None if invalid."""
    if value is None:
        return None
    cleaned = " ".join(_COLLAPSE_WS_RE.sub(" ", value.strip()).upper().split())
    if cleaned.lower() in _INVALID:
        return None
    return _ALIAS_TABLE.get(cleaned, cleaned) if cleaned else None


def _modular_metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
    """Strict exact-match over normalized committee names. References module-level
    constants the way a normal metric does — directly (_MATCH_FLOOR) and
    transitively through _normalize (_ALIAS_TABLE, _INVALID, _COLLAPSE_WS_RE)."""
    g = _normalize(getattr(example, "committee", "") or "")
    p = _normalize(getattr(prediction, "committee", "") or "")
    return 1.0 if (g is not None and g == p and _MATCH_FLOOR <= 1.0) else 0.0


def _judging_metric(example, prediction, trace=None, pred_name=None, pred_trace=None, lms=None):
    """A metric that reaches a model — the shape a judging metric and every proposer have,
    and the one that needs `dspy` bound in the generated file rather than merely installed
    on the worker."""
    return dspy.Prediction(score=1.0, feedback="fine")


class _Opaque:
    """A non-serializable module-level object (no literal repr, not a regex)."""


_OPAQUE_SENTINEL = _Opaque()


def _opaque_metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
    """References a module-level constant packaging cannot serialize."""
    return 1.0 if _OPAQUE_SENTINEL is not None else 0.0


# A non-finite float repr's to bare `inf` — not a valid Python literal.
_INF_THRESHOLD = float("inf")


def _inf_threshold_metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
    """References a module-level non-finite float constant."""
    return 1.0 if _INF_THRESHOLD > 0 else 0.0


# A module-level constant whose value is literally None — must be serialized,
# not confused with an absent global (the elif val is None ambiguity).
_NONE_DEFAULT = None


def _none_constant_metric(example, prediction, trace=None, pred_name=None, pred_trace=None):
    """References a module-level constant that happens to be None."""
    threshold = _NONE_DEFAULT if _NONE_DEFAULT is not None else 0.5
    return 1.0 if example.answer == prediction.answer else (0.0 if threshold else 0.0)


# ---------------------------------------------------------------------------
# Tests for generate_source_zip
# ---------------------------------------------------------------------------


class TestGenerateSourceZip:
    def test_zip_contains_manifest_and_program(self):
        module = dspy.Predict("question -> answer")
        zip_bytes = generate_source_zip(module)

        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            names = zf.namelist()
            assert "manifest.json" in names
            assert "program_source.py" in names

            manifest = json.loads(zf.read("manifest.json"))
            assert manifest["program"] == "program_source.py"
            assert manifest["metric"] is None
            assert "dspy" in manifest["dependency_versions"]
            assert "python" in manifest["dependency_versions"]

    def test_manifest_states_the_installed_dspy_release_not_its_module_version(self, monkeypatch):
        """Serve chooses the kernel line from this value, and a release's
        ``dspy.__version__`` can lag the release it ships in."""
        import importlib.metadata

        from cmpnd.packaging import manifest_dependency_versions

        real_version = importlib.metadata.version
        monkeypatch.setattr(dspy, "__version__", "3.4.1")
        monkeypatch.setattr(
            importlib.metadata, "version", lambda name: "3.5.0" if name == "dspy" else real_version(name)
        )
        assert manifest_dependency_versions()["dspy"] == "3.5.0"

        with zipfile.ZipFile(io.BytesIO(generate_source_zip(dspy.Predict("question -> answer")))) as zf:
            assert json.loads(zf.read("manifest.json"))["dependency_versions"]["dspy"] == "3.5.0"

    def test_manifest_falls_back_to_the_module_version_without_distribution_metadata(self, monkeypatch):
        import importlib.metadata

        from cmpnd.packaging import manifest_dependency_versions

        def missing(name):
            raise importlib.metadata.PackageNotFoundError(name)

        monkeypatch.setattr(dspy, "__version__", "3.4.1")
        monkeypatch.setattr(importlib.metadata, "version", missing)
        assert manifest_dependency_versions()["dspy"] == "3.4.1"

    def test_zip_contains_metric_when_provided(self):
        module = dspy.Predict("question -> answer")

        def my_metric(example, pred, trace=None):
            return example.answer == pred.answer

        zip_bytes = generate_source_zip(module, metric=my_metric)

        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            names = zf.namelist()
            assert "metric_source.py" in names

            manifest = json.loads(zf.read("manifest.json"))
            assert manifest["metric"] == "metric_source.py"

            metric_source = zf.read("metric_source.py").decode()
            assert "my_metric" in metric_source

    def test_program_source_contains_dspy_import(self):
        module = dspy.Predict("question -> answer")
        zip_bytes = generate_source_zip(module)

        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            source = zf.read("program_source.py").decode()
            assert "import dspy" in source

    def test_program_source_contains_instantiation(self):
        module = dspy.Predict("question -> answer")
        zip_bytes = generate_source_zip(module)

        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            source = zf.read("program_source.py").decode()
            assert "dspy.Predict" in source
            assert "question" in source
            assert "answer" in source


# ---------------------------------------------------------------------------
# Tests for generate_source_markdown
# ---------------------------------------------------------------------------


class TestGenerateSourceMarkdown:
    def test_wraps_in_fenced_code_block(self):
        module = dspy.Predict("question -> answer")
        md = generate_source_markdown(module)
        assert md.startswith("```python\n")
        assert md.endswith("\n```\n")

    def test_includes_metric_source(self):
        module = dspy.Predict("question -> answer")

        def eval_fn(example, pred, trace=None):
            return 1.0

        md = generate_source_markdown(module, metric=eval_fn)
        assert "eval_fn" in md


# ---------------------------------------------------------------------------
# Tests for helper functions
# ---------------------------------------------------------------------------


class TestExtractLmState:
    def test_returns_none_with_no_lm(self):
        # Clear any global LM
        old_lm = dspy.settings.lm
        dspy.settings.lm = None
        try:
            module = dspy.Predict("question -> answer")
            assert _extract_lm_state(module) is None
        finally:
            dspy.settings.lm = old_lm

    def test_extracts_global_lm(self):
        lm = dspy.LM("groq/llama-3.1-8b-instant", temperature=0.0)
        old_lm = dspy.settings.lm
        dspy.settings.lm = lm
        try:
            module = dspy.Predict("question -> answer")
            state = _extract_lm_state(module)
            assert state is not None
            assert state["model"] == "groq/llama-3.1-8b-instant"
        finally:
            dspy.settings.lm = old_lm


class TestSignatureToString:
    def test_simple_signature(self):
        sig = dspy.Predict("question -> answer").signature
        assert _signature_to_string(sig) == "question -> answer"

    def test_multi_field_signature(self):
        sig = dspy.Predict("context, question -> answer, confidence").signature
        result = _signature_to_string(sig)
        assert "context" in result
        assert "question" in result
        assert "answer" in result
        assert "confidence" in result


class TestGetModuleSignature:
    def test_predict_has_signature(self):
        module = dspy.Predict("question -> answer")
        sig = _get_module_signature(module)
        assert sig is not None

    def test_chain_of_thought_has_signature(self):
        module = dspy.ChainOfThought("question -> answer")
        sig = _get_module_signature(module)
        assert sig is not None


class TestGenerateMetricSource:
    def test_recovers_simple_function(self):
        def my_metric(example, pred, trace=None):
            return example.answer == pred.answer

        source = _generate_metric_source(my_metric)
        assert source is not None
        assert "my_metric" in source
        assert "example.answer" in source

    def test_includes_local_helper(self):
        """Metric calling a local helper: both definitions in output.

        _haiku_metric calls _count_lines. The generated metric_source.py
        must include both function definitions.
        """
        source = _generate_metric_source(_haiku_metric)
        assert source is not None
        assert "_haiku_metric" in source
        assert "_count_lines" in source

    def test_includes_stdlib_import(self):
        """Metric using a stdlib module: import statement in output.

        _pattern_metric uses re.match(). The generated metric_source.py
        must include 'import re' at the top.
        """
        source = _generate_metric_source(_pattern_metric)
        assert source is not None
        assert "import re" in source
        assert "_pattern_metric" in source

    def test_returns_none_for_lambda(self):
        # Lambdas defined in test may or may not have recoverable source
        # depending on the Python version and test runner
        metric = lambda example, pred: 1.0  # noqa: E731
        # Just verify it doesn't crash — result may be None or source
        _generate_metric_source(metric)


class TestGenerateMetricSourceConstants:
    """CMP-321: module-level non-callables (constants, dicts, regexes) a metric
    references must be emitted into metric_source.py — not silently dropped."""

    def test_emits_module_level_constants(self):
        """The dict, set, threshold, and compiled regex appear in the source."""
        source = _generate_metric_source(_modular_metric)
        assert source is not None
        # dict + set + threshold definitions emitted (assignment, not just a reference)
        assert "_ALIAS_TABLE = {" in source
        assert "_INVALID = {" in source
        assert "_MATCH_FLOOR = 0.5" in source
        # compiled regex reconstructed via re.compile, NOT mis-emitted as an import
        assert "_COLLAPSE_WS_RE = re.compile(" in source
        assert "from re import _COLLAPSE_WS_RE" not in source

    def test_isolated_namespace_roundtrip(self):
        """Decisive catch: exec the generated source in a fresh namespace with no
        access to this module's globals — the same isolated compile the deploy
        stack does — then score crafted pairs. No NameError; correct scores."""
        source = _generate_metric_source(_modular_metric)
        assert source is not None
        namespace: dict = {}
        exec(compile(source, "metric_source.py", "exec"), namespace)  # noqa: S102
        metric = namespace["_modular_metric"]

        match = metric(
            dspy.Example(committee="NRSC"), dspy.Prediction(committee="national republican senatorial committee")
        )
        mismatch = metric(dspy.Example(committee="DNC"), dspy.Prediction(committee="Republican National Committee"))
        assert match == 1.0
        assert mismatch == 0.0

    def test_fails_loud_on_unserializable_constant(self):
        """A metric referencing a module-level non-callable that can't be
        serialized raises a clear error at package time, not a deploy NameError."""
        with pytest.raises(ValueError, match="_OPAQUE_SENTINEL"):
            _generate_metric_source(_opaque_metric)

    def test_emits_none_valued_constant(self):
        """A module-level constant whose value is None must be serialized, not
        silently dropped as if the name were absent from globals (the elif
        val is None ambiguity that would reproduce the silent NameError)."""
        source = _generate_metric_source(_none_constant_metric)
        assert source is not None
        assert "_NONE_DEFAULT = None" in source
        namespace: dict = {}
        exec(compile(source, "metric_source.py", "exec"), namespace)  # noqa: S102
        metric = namespace["_none_constant_metric"]
        assert metric(dspy.Example(answer="x"), dspy.Prediction(answer="x")) == 1.0
        assert metric(dspy.Example(answer="x"), dspy.Prediction(answer="y")) == 0.0

    def test_fails_loud_on_non_finite_float_constant(self):
        """A module-level inf/nan float repr's to a bare `inf`/`nan` — not a
        valid literal — so packaging must reject it at package time rather than
        emit source that NameErrors on the deploy stack."""
        with pytest.raises(ValueError, match="_INF_THRESHOLD"):
            _generate_metric_source(_inf_threshold_metric)

    def test_serialize_bytes_regex_preserves_bytes_type(self):
        """A compiled bytes regex must serialize back to a bytes pattern, not a
        str one — a str pattern would TypeError when matched against bytes."""
        line, _imports = _serialize_constant("_B_RE", re.compile(rb"\d+"), referenced_by="m")
        namespace: dict = {}
        exec("import re\n" + line, namespace)  # noqa: S102
        rebuilt = namespace["_B_RE"]
        assert rebuilt.pattern == rb"\d+"
        assert rebuilt.match(b"123") is not None  # operates on bytes, not str

    def test_serialize_str_regex_preserves_flags(self):
        """A str regex with a non-default flag (re.I) round-trips as a str
        pattern with the flag preserved."""
        line, _imports = _serialize_constant("_S_RE", re.compile(r"ab", re.I), referenced_by="m")
        namespace: dict = {}
        exec("import re\n" + line, namespace)  # noqa: S102
        rebuilt = namespace["_S_RE"]
        assert rebuilt.pattern == r"ab"
        assert rebuilt.match("AB") is not None  # case-insensitive flag preserved

    def test_emits_entrypoint_marker(self):
        """The source names the entrypoint metric so the deploy stack doesn't
        have to guess between it and metric-named helpers (e.g. _normalize is
        fine, but a helper called *_metric would be ambiguous)."""
        source = _generate_metric_source(_modular_metric)
        assert source is not None
        assert "__cmpnd_metric__ = '_modular_metric'" in source

    def test_emits_the_dspy_import_the_code_references(self):
        """A generated file is EXEC'd into a namespace of its own on the worker, so "dspy is
        available there" does not bind the name in it.

        This file's import block used to drop dspy on the theory that it did not need to
        travel. It does: a metric or a proposer calling `dspy.Predict` raises `NameError` at
        its first call, in the sandbox, one hop from the author — and the workaround was an
        `import dspy` inside the function body that every author had to know to write.
        """
        source = _generate_metric_source(_judging_metric)
        assert source is not None
        assert "import dspy" in source

        # And it is enough on its own: exec'd with nothing but builtins, as the sandbox
        # does it, the name resolves.
        namespace: dict = {}
        exec(compile(source, "metric.py", "exec"), namespace)  # noqa: S102 - what the sandbox does
        assert namespace["dspy"] is dspy
