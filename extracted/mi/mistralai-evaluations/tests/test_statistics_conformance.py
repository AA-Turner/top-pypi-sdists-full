"""Cross-language conformance tests for declarative run-level statistics.

The Python SDK, the TypeScript SDK and the Dora backend must all reproduce the values in
``mistralai/evaluations/conformance/statistics_conformance.json`` from the same scores, using the
Hyndman-Fan type-7 percentile algorithm. This test pins the Python side to those fixtures.
"""

import json
from pathlib import Path

import pytest
from pydantic import TypeAdapter

from mistralai.evaluations.statistic import StatisticSpec
from mistralai.evaluations.statistics import NumericStatistics, compute_statistics, percentile_type7

_SPEC_ADAPTER: TypeAdapter[StatisticSpec] = TypeAdapter(StatisticSpec)

_FIXTURES = json.loads(
    (Path(__file__).resolve().parents[1] / "mistralai/evaluations/conformance/statistics_conformance.json").read_text()
)
_TOL = _FIXTURES["float_tolerance"]


@pytest.mark.parametrize("case", _FIXTURES["percentile_cases"])
def test_percentile_type7_conformance(case: dict) -> None:
    got = percentile_type7(sorted(float(v) for v in case["values"]), case["p"])
    assert got == pytest.approx(case["expected"], abs=_TOL)


def _assert_numeric_case(result: object, expected: dict) -> None:
    assert isinstance(result, NumericStatistics)
    assert result.sample_count == expected["sample_count"]
    assert result.values is not None
    assert [value.id for value in result.values] == [value["id"] for value in expected["values"]]
    for got_value, expected_value in zip(result.values, expected["values"], strict=True):
        assert got_value.type == "scalar"
        assert got_value.sample_count == expected_value.get("sample_count")
        if expected_value["value"] is None:
            assert got_value.value is None
        else:
            assert got_value.value == pytest.approx(expected_value["value"], abs=_TOL)

    for key, expected_legacy in expected["legacy"].items():
        got_legacy = getattr(result, key)
        if expected_legacy is None:
            assert got_legacy is None
        else:
            assert got_legacy == pytest.approx(expected_legacy, abs=_TOL)


@pytest.mark.parametrize("case", _FIXTURES["statistics_cases"], ids=lambda c: c["name"])
def test_statistics_conformance(case: dict) -> None:
    specs = [_SPEC_ADAPTER.validate_python(spec) for spec in case["specs"]]
    result = compute_statistics(case["scores"], specs, metadata_values=case.get("metadata"))
    _assert_numeric_case(result, case["expected"])


@pytest.mark.parametrize("case", _FIXTURES["pass_cases"], ids=lambda c: c["name"])
def test_pass_statistics_conformance(case: dict) -> None:
    # Pass statistics (pass@k / pass^k) group the scores by record: ``record_keys`` carries each
    # score's record id (absent means every score is its own record).
    specs = [_SPEC_ADAPTER.validate_python(spec) for spec in case["specs"]]
    result = compute_statistics(
        case["scores"],
        specs,
        metadata_values=case.get("metadata"),
        record_keys=case.get("record_keys"),
        generation_keys=case.get("generation_keys"),
    )
    _assert_numeric_case(result, case["expected"])
