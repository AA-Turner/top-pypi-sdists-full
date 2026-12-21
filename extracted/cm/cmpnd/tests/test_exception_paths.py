"""Tests for silent exception handlers in callback.py.

These handlers silently catch errors to avoid crashing the user's DSPy
program. Each test verifies that malformed data triggers the handler
and produces the expected fallback behavior.

Tests target helper methods directly rather than going through the full
callback pipeline, avoiding exporter/thread issues.
"""

from unittest import mock

import pytest

from cmpnd.configuration import configure
from cmpnd.context import clear_context

pytest.importorskip("dspy")


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


class CallbackTestBase:
    """Common setup/teardown for callback tests."""

    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def _make_callback(self):
        from cmpnd.callback import CmpndCallback

        with mock.patch("cmpnd.exporter.ensure_exporter_started"):
            return CmpndCallback()


# ---------------------------------------------------------------------------
# 1. _truncate_outputs (callback.py ~line 1399)
#    except Exception: return {"_error": "Failed to serialize outputs"}
# ---------------------------------------------------------------------------


class TestTruncateOutputsFallback:
    """Unserializable outputs should return error dict, not crash."""

    def test_unserializable_object_returns_error(self):
        """Object that breaks both _safe_serialize and str() should fallback."""
        from cmpnd.helpers import truncate_outputs

        class Unpicklable:
            def __repr__(self):
                raise RuntimeError("boom")

            def __str__(self):
                raise RuntimeError("boom")

        result = truncate_outputs(Unpicklable(), max_field_size=65536)
        assert isinstance(result, dict)

    def test_normal_dict_passes_through(self):
        """Normal dict should not trigger the fallback."""
        from cmpnd.helpers import truncate_outputs

        result = truncate_outputs({"answer": "42"}, max_field_size=65536)
        assert result == {"answer": "42"}


# ---------------------------------------------------------------------------
# 2. _get_program_signature (callback.py ~line 1534)
#    except Exception: return None
# ---------------------------------------------------------------------------


class TestGetProgramSignatureFallback:
    """Broken program objects should return None, not crash.

    Tests the standalone get_program_signature in identity.py.
    """

    def test_program_with_broken_predictors(self):
        """Program whose predictors() raises should return None."""
        from cmpnd.identity import get_program_signature

        program = mock.MagicMock()
        program.predictors.side_effect = RuntimeError("boom")

        result = get_program_signature(program)
        assert result is None

    def test_reads_a_dspy_programs_first_predictor(self):
        """DSPy's ``predictors()`` returns predictors, with no names beside them."""
        import dspy

        from cmpnd.identity import build_signature_summary, get_program_signature

        class Program(dspy.Module):
            def __init__(self):
                super().__init__()
                self.sort = dspy.Predict("event -> category, rationale")

        for program in (Program(), dspy.Predict("event -> category, rationale")):
            assert build_signature_summary(get_program_signature(program)) == "event -> category, rationale"

    def test_program_with_no_predictors_or_signature(self):
        """Program without predictors or signature should return None."""
        from cmpnd.identity import get_program_signature

        class BareProgram:
            pass

        result = get_program_signature(BareProgram())
        assert result is None

    def test_program_with_direct_signature(self):
        """Program with .signature attr (no predictors) should return it."""
        from cmpnd.identity import get_program_signature

        class SimpleProgram:
            signature = "question -> answer"

        result = get_program_signature(SimpleProgram())
        assert result == "question -> answer"


# ---------------------------------------------------------------------------
# 4. _compute_example_hash (callback.py ~line 1547)
#    except Exception: return ""
# ---------------------------------------------------------------------------


class TestComputeExampleHashFallback:
    """Broken inputs should fall back gracefully.

    Tests the standalone compute_example_hash in identity.py.
    Note: the standalone function uses json.dumps(default=str),
    so non-serializable values get str() fallback rather than failing.
    """

    def test_non_serializable_value_raises(self):
        """Inputs with values that break str() raise (caller handles)."""
        from cmpnd.identity import compute_example_hash

        class BadValue:
            def __repr__(self):
                raise RuntimeError("boom")

        with pytest.raises(RuntimeError):
            compute_example_hash({"key": BadValue()})

    def test_normal_inputs_produce_hash(self):
        """Normal inputs should produce a 16-char hash."""
        from cmpnd.identity import compute_example_hash

        result = compute_example_hash({"question": "What?"})
        assert len(result) == 16


# ---------------------------------------------------------------------------
# 5. _truncate_field list serialization (callback.py ~line 1327)
#    except (TypeError, ValueError): pass
# ---------------------------------------------------------------------------


class TestTruncateFieldListFallback:
    """Lists with unserializable items should return the list unchanged."""

    def test_list_with_unserializable_items_returns_list(self):
        """List that json.dumps can't handle returns the list as-is."""
        from cmpnd.helpers import truncate_field

        class Weird:
            def __repr__(self):
                raise TypeError("nope")

        result = truncate_field([Weird()], max_size=100)
        assert isinstance(result, list)
        assert len(result) == 1

    def test_small_list_passes_through(self):
        """Small list within limit should pass through unchanged."""
        from cmpnd.helpers import truncate_field

        result = truncate_field(["a", "b", "c"], max_size=100000)
        assert result == ["a", "b", "c"]

    def test_large_list_gets_truncated(self):
        """Large list should produce truncation marker."""
        from cmpnd.helpers import truncate_field

        big_list = [{"data": "x" * 1000} for _ in range(100)]
        result = truncate_field(big_list, max_size=1000)
        assert isinstance(result, dict)
        assert result["_truncated"] is True
        assert result["_type"] == "list"
        assert result["_total_items"] == 100


# ---------------------------------------------------------------------------
# 6. _truncate_field other types (helpers.py)
#    except (TypeError, ValueError): try str() fallback
# ---------------------------------------------------------------------------


class TestTruncateFieldOtherTypesFallback:
    """Non-serializable other types should fall back to str()."""

    def test_object_too_large_as_string(self):
        """Object whose str() exceeds max_size gets truncated."""
        from cmpnd.helpers import truncate_field

        class BigStr:
            def __str__(self):
                return "x" * 10000

        result = truncate_field(BigStr(), max_size=100)
        assert isinstance(result, dict)
        assert result["_truncated"] is True

    def test_small_object_passes_through(self):
        """Small serializable object should pass through."""
        from cmpnd.helpers import truncate_field

        result = truncate_field(42, max_size=100)
        assert result == 42

    def test_large_string_truncated(self):
        """String exceeding max_size should produce truncation marker."""
        from cmpnd.helpers import truncate_field

        result = truncate_field("x" * 10000, max_size=100)
        assert isinstance(result, dict)
        assert result["_truncated"] is True
        assert result["_type"] == "string"
        assert result["_size_chars"] == 10000


# ---------------------------------------------------------------------------
# 7. _get_metric_name closure unwrapping (callback.py ~line 1443)
#    except (ValueError, AttributeError): pass
# ---------------------------------------------------------------------------


class TestGetMetricNameFallback:
    """Metrics with broken closures should not crash."""

    def test_builtin_function_uses_name(self):
        """Built-in function (no __closure__) should use __name__."""
        from cmpnd.helpers import get_metric_name

        result = get_metric_name(len)
        assert result == "len"

    def test_none_metric_returns_type_name(self):
        """None metric should return type name as fallback."""
        from cmpnd.helpers import get_metric_name

        result = get_metric_name(None)
        assert result == "NoneType"

    def test_lambda_returns_lambda(self):
        """Lambda should return '<lambda>'."""
        from cmpnd.helpers import get_metric_name

        result = get_metric_name(lambda x: x)
        assert result == "<lambda>"

    def test_class_with_call_uses_class_name(self):
        """Callable class should use class name."""
        from cmpnd.helpers import get_metric_name

        class MyMetric:
            def __call__(self, *args):
                pass

        result = get_metric_name(MyMetric())
        assert result == "MyMetric"
