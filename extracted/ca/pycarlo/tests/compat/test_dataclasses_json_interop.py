"""
Pins how downstream ``dataclasses-json`` classes behave on top of pycarlo classes.

data-collector and monolith-django still use ``dataclasses-json`` themselves and build their
classes on pycarlo's filter classes. The fixtures below copy their real shapes:

- data-collector ``SnowflakeMetadataExtractorLimits``
  (lambdas/extractors/metadata/snowflake.py): undecorated, bases
  ``(MetadataFiltersContainer, BaseJobLimits, DataClassJsonMixin)``. pycarlo's mixin comes first
  in its MRO, so pycarlo's methods serialize the whole class.
- data-collector ``JobLimits`` classes decorated with ``@dataclass_json`` or
  ``@dataclass_json(undefined=Undefined.EXCLUDE)`` (e.g. lambdas/extractors/reports/tableau.py).
  The decorator installs dataclasses-json's own methods, which then walk the nested pycarlo
  fields using pycarlo's field metadata.
- monolith ``AssetCollectionPreferenceEntry`` (monolith/service/collection_management.py): a
  dataclasses-json class with ``rules: List[FilterRule] | None``.

The expected values were recorded while pycarlo itself still used dataclasses-json 0.6.7.
``dataclasses-json`` is a test-only dependency (requirements-dev.txt).
"""

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from uuid import UUID

import pytest
from dataclasses_json import DataClassJsonMixin, Undefined, dataclass_json
from dataclasses_json import config as dj_config

from pycarlo.features.metadata import (
    AssetFiltersContainer,
    FilterEffectType,
    MetadataFilter,
    MetadataFiltersContainer,
)
from pycarlo.features.metadata.base_allow_block_list import FilterRule, RuleCondition

from ..serialization.golden import assert_golden, normalize


@dataclass_json
@dataclass
class WhitelistedTable:
    project: Optional[str]
    dataset: Optional[str]
    table_name: str


@dataclass
class BaseJobLimits(DataClassJsonMixin):
    custom_rule: Optional[Dict] = None
    tables_whitelist: Optional[List[WhitelistedTable]] = None


@dataclass
class SnowflakeTableMappings(DataClassJsonMixin):
    account_usage_columns: Optional[str] = field(default=None, metadata={"job_types": ["metadata"]})
    account_usage_views: Optional[str] = field(
        default="SNOWFLAKE.ACCOUNT_USAGE.VIEWS", metadata={"job_types": ["metadata"]}
    )


@dataclass
class SnowflakeLikeLimits(MetadataFiltersContainer, BaseJobLimits, DataClassJsonMixin):
    table_mappings: Optional[SnowflakeTableMappings] = field(default_factory=SnowflakeTableMappings)
    skip_describe_table_for_column_types: bool = field(
        metadata=dj_config(field_name="snowflake_skip_describe_table_for_column_types"),
        default=False,
    )
    schema_batch_size: Optional[int] = field(default=None)
    include_information_schema: Optional[List[str]] = field(default_factory=list)
    snowflake_metadata_batch_size: int = 5000


@dataclass_json
@dataclass
class DecoratedMetadataLimits(MetadataFiltersContainer):
    batch_size: int = 100
    skip_views: Optional[bool] = None


@dataclass_json(undefined=Undefined.EXCLUDE)
@dataclass
class DecoratedAssetLimits(AssetFiltersContainer):
    tableau_api_size: int = 50
    skip_failed_tableau_gql_batch: Optional[bool] = True


@dataclass
class AssetCollectionPreferenceEntry(DataClassJsonMixin):
    resource_id: UUID
    asset_type: str
    rules: Optional[List[FilterRule]]
    default_effect: Optional[FilterEffectType] = None


_SNOWFLAKE_INPUT: Dict[str, Any] = {
    "metadata_filters": {
        "filters": [
            {"project": "db", "dataset": "sch", "effect": "allow"},
            {"table_name": "tmp_", "type": "prefix", "effect": "block"},
        ],
        "default_effect": "block",
    },
    "custom_rule": {"rule": "x"},
    "tables_whitelist": [{"project": "db", "dataset": "sch", "table_name": "t"}],
    "table_mappings": {"account_usage_columns": "X.Y.COLUMNS"},
    "snowflake_skip_describe_table_for_column_types": True,
    "schema_batch_size": "25",
    "snowflake_metadata_batch_size": "50",
    "unknown_key": 1,
}


def _record(obj: Any) -> Dict[str, Any]:
    return {
        "repr": repr(obj),
        "to_dict": normalize(obj.to_dict()),
        "to_dict_encode_json": normalize(obj.to_dict(encode_json=True)),
        "to_json": obj.to_json(),
    }


def test_snowflake_shape_from_dict():
    limits = SnowflakeLikeLimits.from_dict(_SNOWFLAKE_INPUT)
    assert isinstance(limits.tables_whitelist, list)
    assert isinstance(limits.tables_whitelist[0], WhitelistedTable)
    assert isinstance(limits.table_mappings, SnowflakeTableMappings)
    assert limits.skip_describe_table_for_column_types is True
    assert limits.schema_batch_size == 25
    assert limits.snowflake_metadata_batch_size == 50
    assert isinstance(limits.metadata_filters.filters[0], MetadataFilter)
    assert_golden("compat_snowflake_from_dict", _record(limits))


def test_snowflake_shape_round_trips():
    limits = SnowflakeLikeLimits.from_dict(_SNOWFLAKE_INPUT)
    again = SnowflakeLikeLimits.from_json(limits.to_json())
    assert_golden("compat_snowflake_round_trip", _record(again))


def test_snowflake_shape_defaults_like_get_job_limits():
    # data-collector api_lambdas/get_job_limits.py: from_dict({}) then json.loads(to_json())
    limits = SnowflakeLikeLimits.from_dict({})
    assert_golden("compat_snowflake_defaults", json.loads(limits.to_json()))


def test_snowflake_shape_renamed_key_is_emitted():
    limits = SnowflakeLikeLimits(skip_describe_table_for_column_types=True)
    data = limits.to_dict()
    assert data["snowflake_skip_describe_table_for_column_types"] is True
    assert "skip_describe_table_for_column_types" not in data


def test_decorated_metadata_shape():
    limits = DecoratedMetadataLimits.from_dict(
        {
            "metadata_filters": {"filters": [{"project": "p", "effect": "allow"}]},
            "expensive_collection_filters": {"filters": [{"table_name": "big"}]},
            "batch_size": "7",
        }
    )
    assert isinstance(limits.metadata_filters.filters[0], MetadataFilter)
    assert limits.batch_size == 7
    assert_golden("compat_decorated_metadata", _record(limits))
    assert_golden(
        "compat_decorated_metadata_round_trip",
        _record(DecoratedMetadataLimits.from_json(limits.to_json())),
    )


def test_decorated_asset_shape_excludes_unknown_keys():
    limits = DecoratedAssetLimits.from_dict(
        {
            "asset_filters": [
                {
                    "asset_type": "workbook",
                    "rules": [
                        {
                            "conditions": [{"attribute_name": "name", "value": "fin"}],
                            "effect": "allow",
                        }
                    ],
                    "default_effect": "block",
                }
            ],
            "tableau_api_size": 10,
            "not_a_field": True,
        }
    )
    assert limits.tableau_api_size == 10
    assert_golden("compat_decorated_asset", _record(limits))


def test_monolith_shape_nested_filter_rules():
    entry = AssetCollectionPreferenceEntry.from_dict(
        {
            "resource_id": "12345678-1234-5678-1234-567812345678",
            "asset_type": "workbook",
            "rules": [
                {
                    "conditions": [
                        {"attribute_name": "name", "value": "x", "comparison_type": "prefix"}
                    ],
                    "effect": "allow",
                },
                {"conditions": None, "effect": "block"},
            ],
            "default_effect": "allow",
        }
    )
    assert entry.rules is not None
    assert isinstance(entry.rules[0], FilterRule)
    assert isinstance(entry.rules[0].conditions[0], RuleCondition)  # type: ignore[index]
    assert_golden("compat_monolith_entry", _record(entry))
    assert_golden(
        "compat_monolith_entry_round_trip",
        _record(AssetCollectionPreferenceEntry.from_json(entry.to_json())),
    )


def test_monolith_shape_nested_metadata_filter_excludes_none():
    @dataclass
    class Holder(DataClassJsonMixin):
        rules: List[MetadataFilter]

    holder = Holder(rules=[MetadataFilter(project="p")])
    data: Dict[str, Any] = holder.to_dict()
    assert "dataset" not in data["rules"][0]
    assert_golden("compat_nested_metadata_filter", _record(holder))


def _from_dict_owner(cls: type) -> type:
    return next(base for base in cls.__mro__ if "from_dict" in vars(base))


def test_snowflake_shape_uses_pycarlo_from_dict():
    # Undecorated: the first from_dict in the MRO comes from pycarlo, not from dataclasses-json.
    assert _from_dict_owner(SnowflakeLikeLimits).__module__.startswith("pycarlo.")


@pytest.mark.parametrize("cls", [DecoratedMetadataLimits, DecoratedAssetLimits])
def test_decorated_shapes_use_dataclasses_json_from_dict(cls: type):
    # @dataclass_json installs dataclasses-json's own methods directly on the class.
    assert _from_dict_owner(cls) is cls
    assert cls.from_dict.__func__ is DataClassJsonMixin.from_dict.__func__
