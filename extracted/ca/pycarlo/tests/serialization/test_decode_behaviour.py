"""
Pins how ``from_dict`` decodes input that isn't a clean round trip.

These expectations were taken from pycarlo while it still used ``dataclasses-json`` 0.6.7. The
in-repo replacement must keep every one of them, because job configs and API payloads are
decoded with these rules.
"""

import datetime
import warnings
from unittest import mock

import pytest

from pycarlo.features.dbt.dbt_importer import DbtArtifacts
from pycarlo.features.ingestion.etl.models import EtlGroup, Schedule
from pycarlo.features.ingestion.models import (
    AssetMetadata,
    AssetVolume,
    LineageAssetRef,
    QueryLogEntry,
    Tag,
)
from pycarlo.features.metadata import FilterEffectType, MetadataFiltersContainer
from pycarlo.features.pii import PiiFilterer
from pycarlo.features.pii.pii_filterer import PiiActiveFilter, PiiActiveFiltersConfig


def test_unknown_keys_are_ignored():
    group = EtlGroup.from_dict({"source_id": "g", "not_a_field": 1})
    assert group == EtlGroup(source_id="g")


def test_missing_required_key_raises_key_error():
    with pytest.raises(KeyError, match="source_id"):
        EtlGroup.from_dict({})


def test_none_for_optional_nested_dataclass():
    assert EtlGroup.from_dict({"source_id": "g", "schedule": None}).schedule is None


def test_missing_key_uses_field_default():
    container = MetadataFiltersContainer.from_dict({})
    assert container == MetadataFiltersContainer()


def test_string_is_coerced_to_int():
    assert AssetVolume.from_dict({"row_count": "50"}).row_count == 50


def test_none_for_non_optional_field_passes_through_with_warning():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        tag = Tag.from_dict({"key": None})
    assert tag.key is None
    assert [w.category for w in caught] == [RuntimeWarning]


def test_infer_missing_sets_missing_fields_to_none():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        tag = Tag.from_dict({}, infer_missing=True)
    assert tag == Tag(key=None)  # type: ignore[arg-type]
    assert [w.category for w in caught] == [RuntimeWarning]


def test_from_json_accepts_infer_missing():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert Tag.from_json("{}", infer_missing=True).key is None


def test_instance_passes_through_from_dict():
    group = EtlGroup(source_id="g")
    assert EtlGroup.from_dict(group) is group  # type: ignore[arg-type]


def test_nested_instance_passes_through_from_dict():
    schedule = Schedule(kind="manual")
    assert EtlGroup.from_dict({"source_id": "g", "schedule": schedule}).schedule is schedule


def test_field_decoder_is_skipped_for_values_of_the_field_type():
    start = datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone(datetime.timedelta(hours=3)))
    entry = QueryLogEntry.from_dict(
        {"start_time": start, "end_time": "2026-01-01T00:00:00Z", "query_text": "q"}
    )
    assert entry.start_time is start
    assert entry.end_time == datetime.datetime(2026, 1, 1, tzinfo=datetime.timezone.utc)


def test_enum_is_decoded_by_value():
    container = MetadataFiltersContainer.from_dict(
        {"metadata_filters": {"filters": [{"project": "p", "effect": "allow"}]}}
    )
    assert container.metadata_filters.filters[0].effect is FilterEffectType.ALLOW


def test_dbt_artifacts_decode_camel_case_keys():
    artifacts = DbtArtifacts.from_dict({"manifest": "m", "runResults": "r", "logs": None})
    assert artifacts == DbtArtifacts(manifest="m", run_results="r", logs=None)


def test_schema_is_required_for_lineage_asset_ref_and_asset_metadata():
    # Before pycarlo dropped dataclasses-json, the inherited DataClassJsonMixin.schema
    # classmethod silently became the default value of these `schema` fields, so leaving
    # `schema` out "worked".
    with pytest.raises(TypeError, match="schema"):
        LineageAssetRef(type="TABLE", name="n", database="d")  # type: ignore[call-arg]
    with pytest.raises(TypeError, match="schema"):
        AssetMetadata(name="n", database="d")  # type: ignore[call-arg]


# --- PII config: decoding must keep PII filtering fail-closed -----------------------------------


def test_pii_config_defaults_to_fail_closed_when_key_is_missing():
    config = PiiActiveFiltersConfig.from_dict({"active": [{"name": "n", "pattern": "a"}]})
    assert config.fail_closed is True
    assert config.active == [PiiActiveFilter(name="n", pattern="a")]
    assert isinstance(config.active[0], PiiActiveFilter)


def test_pii_config_keeps_explicit_fail_open():
    config = PiiActiveFiltersConfig.from_dict({"active": [], "fail_closed": False})
    assert config.fail_closed is False


def test_pii_config_to_dict():
    config = PiiActiveFiltersConfig(active=[PiiActiveFilter(name="n", pattern="a")])
    assert config.to_dict() == {"active": [{"name": "n", "pattern": "a"}], "fail_closed": True}


def test_pii_filterer_re_raises_when_config_omits_fail_closed():
    filterer = PiiFilterer({"active": [{"name": "n", "pattern": "a"}]})
    with mock.patch.object(PiiFilterer, "_filter_object", side_effect=RuntimeError("boom")):
        with pytest.raises(RuntimeError, match="boom"):
            filterer.filter_message({"k": "a"})


def test_pii_filterer_ignores_errors_when_fail_open():
    filterer = PiiFilterer({"active": [{"name": "n", "pattern": "a"}], "fail_closed": False})
    with mock.patch.object(PiiFilterer, "_filter_object", side_effect=RuntimeError("boom")):
        result = filterer.filter_message({"k": "a"})
    assert isinstance(result, dict)
    assert result["k"] == "a"
