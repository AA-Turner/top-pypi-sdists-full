import json
from collections.abc import Iterator
from dataclasses import FrozenInstanceError

import dagster as dg
import ibis
import ibis.expr.types as ir
import pytest

import segmentstream as s
from segmentstream.authoring._native_inspection import describe_definitions

U = s.Partitioning.Unpartitioned
D = s.Partitioning.Daily(column="day", start_date="2026-01-01")


class RequiredConfig(s.Config):
    minimum: int


def source(key="orders", tier=s.Tier.Bronze, partitioning=U, **kwargs):
    @s.ingestion(tier=tier, key=key, partitioning=partitioning, **kwargs)
    def extract() -> ir.Table:
        raise AssertionError("Definition loading must not execute provider code")

    return extract


def model(key="report", partitioning=U, **kwargs):
    schema = {"amount": "int64"}
    if isinstance(partitioning, s.Partitioning.Daily):
        schema = {partitioning.column: "date", **schema}

    @s.model(tier=s.Tier.Gold, key=key, partitioning=partitioning, schema=schema, **kwargs)
    def transform(orders: ir.Table) -> ir.Table:
        return orders

    return transform


@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"tier": None},
        {"tier": "bronze"},
        {"tier": s.Tier.Bronze},
        {"tier": s.Tier.Bronze, "partitioning": None},
        {"tier": s.Tier.Bronze, "partitioning": s.Partitioning.Daily},
    ],
)
def test_identity_and_partitioning_are_required(kwargs):
    with pytest.raises(s.AuthoringError):
        s.ingestion(**kwargs)(lambda: None)


@pytest.mark.parametrize("limit", [True, False, 0, -1, 1.5, "7"])
def test_invalid_batch_limits(limit):
    with pytest.raises(s.AuthoringError):
        s.BatchBackfillPolicy(limit)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"start_date": "20260101"},
        {"start_date": "2026-02-30"},
        {"end_date": "2026-01-01"},
        {"timezone": "Nowhere/Here"},
        {"column": "bad/name"},
        {"backfill_policy": s.BatchBackfillPolicy},
    ],
)
def test_invalid_daily_declarations(kwargs):
    with pytest.raises(s.AuthoringError):
        s.Partitioning.Daily(**{"column": "day", "start_date": "2026-01-01", **kwargs})


def test_declarations_are_immutable_and_never_execute_during_resolution():
    orders = source()
    report = model()
    with pytest.raises(FrozenInstanceError):
        report.concept = "ingestion"
    with pytest.raises(TypeError):
        report.options.inputs["orders"] = "silver/orders"
    a = s.definitions(
        assets=[report, orders], jobs=[s.job("report", assets=[report], include_upstream=True)]
    )
    b = s.definitions(
        assets=[orders, report], jobs=[s.job("report", assets=[report], include_upstream=True)]
    )
    assert s.describe(a) == s.describe(b)
    item = s.describe(a)["assets"][1]
    assert item["key"] == "gold/report"
    assert item["inputs"] == {"orders": {"assetKey": "bronze/orders", "resolution": "inferred"}}
    assert item["partitioning"] == {"type": "unpartitioned"}
    assert item["backfillPolicy"] is None
    assert item["ioManagerKey"] == "warehouse_io"
    assert item["computeType"] == "sql"
    assert (
        s.describe(s.definitions(assets=[source("different")]))["diagnostics"][0]["code"]
        == "no_named_jobs"
    )
    assert callable(s.ingestion)
    assert report.function.__name__ == "transform"


@pytest.mark.parametrize("override", ["bronze/orders", "handle"])
def test_explicit_input_resolves_ambiguity(override):
    bronze, silver = source(), source(tier=s.Tier.Silver)
    report = model(inputs={"orders": bronze if override == "handle" else override})
    defs = s.definitions(assets=[silver, report, bronze])
    assert s.describe(defs)["assets"][1]["inputs"]["orders"] == {
        "assetKey": "bronze/orders",
        "resolution": "explicit",
    }


def test_ambiguous_and_missing_inputs_are_aggregated_with_source():
    with pytest.raises(s.AuthoringError) as failure:
        s.definitions(
            assets=[
                source(),
                source(tier=s.Tier.Silver),
                model(),
                model("other", inputs={"orders": "bronze/missing"}),
            ]
        )
    assert [issue.code for issue in failure.value.issues] == ["missing_input", "ambiguous_input"]
    issue = failure.value.issues[1]
    assert issue.asset_key == "gold/report"
    assert issue.parameter == "orders"
    assert issue.candidates == ("bronze/orders", "silver/orders")
    assert "test_authoring.py" in issue.source


def test_duplicate_keys_and_missing_handle_registration():
    orders = source()
    with pytest.raises(s.AuthoringError, match="more than once"):
        s.definitions(assets=[orders, orders])
    with pytest.raises(s.AuthoringError, match="not registered"):
        s.definitions(assets=[model(inputs={"orders": orders})])
    with pytest.raises(s.AuthoringError, match="exact 'tier/table'"):
        s.definitions(assets=[source(), model(inputs={"orders": "orders"})])


def test_cycle_path_includes_ordering_edges():
    a = source()
    report = model()

    @s.ingestion(tier=s.Tier.Bronze, key="orders", partitioning=U, deps=[report])
    def cyclic() -> ir.Table:
        return ibis.table({"id": "int64"})

    with pytest.raises(s.AuthoringError, match="bronze/orders -> gold/report -> bronze/orders"):
        s.definitions(assets=[cyclic, report])
    with pytest.raises(s.AuthoringError, match="Dependency cycle"):
        s.definitions(assets=[model(key="orders")])
    assert a.key.to_user_string() == "bronze/orders"


@pytest.mark.parametrize(
    "downstream",
    [
        U,
        s.Partitioning.Daily(column="day", start_date="2025-12-31"),
        s.Partitioning.Daily(column="day", start_date="2026-01-01", timezone="Europe/London"),
    ],
)
def test_partition_edges_require_compatible_calendars(downstream):
    with pytest.raises(s.AuthoringError) as failure:
        s.definitions(assets=[source(partitioning=D), model(partitioning=downstream)])
    assert failure.value.issues[0].code == "incompatible_partitioning"


def test_date_column_can_change_and_dimensions_can_join_daily_models():
    renamed = s.Partitioning.Daily(column="report_day", start_date="2026-01-01")
    defs = s.definitions(assets=[source(partitioning=D), model(partitioning=renamed)])
    assert s.describe(defs)["assets"][1]["partitioning"]["column"] == "report_day"
    s.definitions(assets=[source(), model(partitioning=D)])


@pytest.mark.parametrize(
    ("policy", "native"),
    [
        (None, 7),
        (s.BatchBackfillPolicy(30), 30),
        (s.BatchBackfillPolicy(1), "omit"),
        (s.PerPartitionBackfillPolicy(), "omit"),
        (s.SingleRunBackfillPolicy(), None),
    ],
)
def test_policy_defaults_and_native_mapping(policy, native):
    daily = s.Partitioning.Daily(column="day", start_date="2026-01-01", backfill_policy=policy)
    defs = s.definitions(assets=[source(partitioning=D), model(partitioning=daily)])
    assert defs.get_assets_def(dg.AssetKey(["bronze", "orders"])).backfill_policy is None
    actual = defs.get_assets_def(dg.AssetKey(["gold", "report"])).backfill_policy
    assert (actual.max_partitions_per_run if actual else "omit") == native


def test_external_table_and_native_interoperability():
    external = s.external_table(tier=s.Tier.Bronze, key="orders", partitioning=U)
    report = model()

    @dg.asset(
        key=["custom", "consumer"],
        ins={"report": dg.AssetIn(key=report.key)},
        op_tags={"compute_type": "sql"},
    )
    def native(report):
        return report

    defs = s.definitions(
        assets=[external, report, native],
        jobs=[s.job("report", assets=[native], include_upstream=True)],
        default_io_manager=False,
        engine=s.Engine.Dagster,
    )
    job = defs.resolve_job_def("report")
    assert job.asset_layer.executable_asset_keys == {report.key, native.key}
    assert (
        defs.get_assets_def(report.key).get_io_manager_key_for_asset_key(report.key)
        == "warehouse_io"
    )
    with pytest.raises(s.AuthoringError, match="cannot materialize external"):
        s.definitions(assets=[external], jobs=[s.job("bad", assets=[external])])


def test_named_job_configuration_and_redacted_inspection():
    @s.model(tier=s.Tier.Gold, partitioning=U, schema={"amount": "int64"})
    def report(orders: ir.Table, config: RequiredConfig) -> ir.Table:
        return orders.filter(orders.amount >= config.minimum)

    with pytest.raises(s.AuthoringError, match="missing or invalid configuration"):
        s.definitions(assets=[source(), report], jobs=[s.job("report", assets=[report])])
    defs = s.definitions(
        assets=[source(), report],
        jobs=[
            s.job(
                "report", assets=[report], config={"gold/report": RequiredConfig(minimum=9382146)}
            )
        ],
    )
    assert defs.resolve_job_def("report").run_config["ops"]["gold__report"]["config"] == {
        "minimum": 9382146
    }
    assert "9382146" not in json.dumps(s.describe(defs))
    for value in ({"unexpected": 3}, {"minimum": "invalid"}):
        with pytest.raises(s.AuthoringError, match="config does not match"):
            s.definitions(
                assets=[source(), report],
                jobs=[s.job("report", assets=[report], config={"gold/report": value})],
            )


@pytest.mark.parametrize("allowed", [False, True])
def test_job_app_run_permission_survives_compilation_and_inspection(allowed):
    orders = source()
    definition = s.definitions(
        assets=[orders],
        jobs=[s.job("refresh", assets=[orders], allow_app_runs=allowed)],
    )
    assert describe_definitions(definition)["jobs"][0]["allowAppRuns"] is allowed
    assert s.describe(definition)["jobs"][0]["allowAppRuns"] is allowed


def test_job_app_runs_are_denied_by_default_and_for_native_jobs():
    orders = source()
    declared = s.definitions(assets=[orders], jobs=[s.job("refresh", assets=[orders])])
    assert describe_definitions(declared)["jobs"][0]["allowAppRuns"] is False

    @dg.asset
    def native() -> None:
        raise AssertionError("Inspection must not execute assets")

    definitions = dg.Definitions(
        assets=[native], jobs=[dg.define_asset_job("refresh", selection="*")]
    )
    assert describe_definitions(definitions)["jobs"][0]["allowAppRuns"] is False


@pytest.mark.parametrize("allowed", [None, 0, 1, "true", []])
def test_job_app_run_permission_requires_a_boolean(allowed):
    with pytest.raises(s.AuthoringError, match="allow_app_runs must be a boolean"):
        s.job("refresh", assets=[source()], allow_app_runs=allowed)


def test_capability_union_and_reserved_metadata():
    with pytest.raises(s.AuthoringError, match="SDK-owned"):
        model(metadata={"segmentstream/runtime_requirements": {"secrets": []}})
    sources = []
    for index in range(2):

        @s.ingestion(
            tier=s.Tier.Bronze,
            key=f"source_{index}",
            partitioning=U,
            secrets=tuple(f"secret-{index}-{n}" for n in range(33)),
        )
        def extract() -> ir.Table:
            raise AssertionError()

        sources.append(extract)
    with pytest.raises(s.AuthoringError, match="more than 64"):
        s.definitions(assets=sources, jobs=[s.job("union", assets=sources)])
    with pytest.raises(s.AuthoringError, match="SDK-owned resources"):
        s.definitions(
            assets=[source()],
            resources={"warehouse_io": dg.mem_io_manager},
            engine=s.Engine.Dagster,
        )


def test_row_schema_validation_and_table_specific_options():
    def rows() -> Iterator[s.IngestionRow]:
        yield {"day": "2026-01-01"}

    for kwargs in (
        {},
        {"schema": None},
        {"schema": {"day": "timestamp"}},
        {"schema": {"day": "date"}, "primary_key": ["missing"]},
    ):
        with pytest.raises(s.AuthoringError):
            s.ingestion(tier=s.Tier.Bronze, partitioning=D, **kwargs)(rows)
    with pytest.raises(s.AuthoringError, match="row-loading options"):
        s.ingestion(tier=s.Tier.Bronze, partitioning=U, schema_evolution=s.SchemaEvolution.FREEZE)(
            source().function
        )


@pytest.mark.parametrize(
    "code",
    [
        "def bad(x: int): pass",
        "def bad(x=None): pass",
        "def bad(*args): pass",
        "def bad(**kwargs): pass",
        "def bad(x, /): pass",
        "async def bad(): pass",
        "def bad(config): pass",
        "def bad(warehouse): pass",
        "def bad(): yield {}",
        "def bad() -> int: return 1",
    ],
)
def test_invalid_model_signatures(code):
    namespace = {}
    exec(code, namespace)
    with pytest.raises(s.AuthoringError):
        s.model(tier=s.Tier.Gold, partitioning=U, schema={"id": "int64"})(namespace["bad"])


def test_forward_annotations_and_module_registration_are_order_independent():
    namespace = {"s": s, "ir": ir, "__name__": __name__}
    exec(
        "from __future__ import annotations\n"
        "@s.model(tier=s.Tier.Gold, partitioning=s.Partitioning.Unpartitioned, "
        "schema={'id': 'int64'})\n"
        "def report(orders: ir.Table) -> ir.Table:\n    return orders\n",
        namespace,
    )
    assert s.definitions(assets=[namespace["report"], source()]).get_assets_def(
        dg.AssetKey(["gold", "report"])
    )


def test_metadata_is_snapshotted_and_nested_values_cannot_change_declarations():
    metadata = {"business": {"owners": ["analytics"]}}
    report = model(metadata=metadata)
    metadata["business"]["owners"].append("later")
    with pytest.raises(TypeError):
        report.options.metadata["business"]["owners"] = []
    defs = s.definitions(assets=[source(), report])
    assert defs.get_assets_def(report.key).metadata_by_key[report.key]["business"] == {
        "owners": ["analytics"]
    }


@pytest.mark.parametrize("option", ["connections", "secrets", "deps"])
def test_sequence_options_do_not_treat_a_string_as_individual_names(option):
    with pytest.raises(s.AuthoringError, match="must be a sequence"):
        model(**{option: "orders"})


def test_none_input_override_is_not_silently_inferred():
    with pytest.raises(s.AuthoringError, match="exact 'tier/table'"):
        s.definitions(assets=[source(), model(inputs={"orders": None})])


def test_native_operation_collisions_are_reported():
    @dg.asset(key=["gold__a", "b"], op_tags={"compute_type": "sql"})
    def native():
        return ibis.table({"id": "int64"})

    @s.model(tier=s.Tier.Gold, key="a__b", partitioning=U, schema={"id": "int64"})
    def high_level() -> ir.Table:
        return ibis.table({"id": "int64"})

    with pytest.raises(s.AuthoringError, match="operation name"):
        s.definitions(assets=[native, high_level], engine=s.Engine.Dagster)


def test_native_multi_asset_requires_a_qualified_override():
    @dg.multi_asset(
        outs={
            "one": dg.AssetOut(key=["bronze", "orders"]),
            "two": dg.AssetOut(key=["bronze", "customers"]),
        },
        op_tags={"compute_type": "python"},
    )
    def native():
        return ibis.table({"id": "int64"}), ibis.table({"id": "int64"})

    with pytest.raises(s.AuthoringError, match="multi-assets require"):
        s.definitions(assets=[native, model(inputs={"orders": native})], engine=s.Engine.Dagster)
    defs = s.definitions(
        assets=[native, model(inputs={"orders": "bronze/orders"})], engine=s.Engine.Dagster
    )
    assert defs.get_assets_def(dg.AssetKey(["gold", "report"]))


def test_missing_partitioning_error_contains_author_source():
    with pytest.raises(s.AuthoringError) as failure:
        s.model(tier=s.Tier.Gold)(source().function)
    issue = failure.value.issues[0]
    assert issue.asset_key == "gold/extract"
    assert issue.parameter == "partitioning"
    assert "test_authoring.py" in issue.source


def test_describe_distinguishes_ordering_dependencies_from_loaded_tables():
    marker = source("import_complete")
    report = model(deps=[marker])
    defs = s.definitions(assets=[source(), marker, report])
    item = next(asset for asset in s.describe(defs)["assets"] if asset["key"] == "gold/report")
    assert item["inputs"] == {"orders": {"assetKey": "bronze/orders", "resolution": "inferred"}}
    assert item["deps"] == ["bronze/import_complete"]


def test_group_defaults_to_legacy_names_without_connections():
    assert source().options.group == "ingestion"
    assert model().options.group == "transformation"


def test_group_defaults_to_the_first_declared_connection():
    assert source(connections=["google_ads", "analytics"]).options.group == "google_ads"
    assert model(connections=["warehouse_export"]).options.group == "warehouse_export"


def test_explicit_group_overrides_the_connection_default():
    declared = source(connections=["google_ads"], group="custom")
    assert declared.options.group == "custom"


def test_multi_segment_groups_flow_into_the_manifest():
    declared = source(connections=["google_ads"], group="google_ads/pmax")
    defs = s.definitions(assets=[declared])
    assert defs.get_assets_def(declared.key).group_names_by_key[declared.key] == "google_ads/pmax"
    item = s.describe(defs)["assets"][0]
    assert item["group"] == "google_ads/pmax"


def test_connection_derived_groups_flow_into_the_manifest():
    defs = s.definitions(assets=[source(connections=["google_ads"])])
    assert s.describe(defs)["assets"][0]["group"] == "google_ads"


@pytest.mark.parametrize(
    "group",
    [
        "",
        "a//b",
        "/a",
        "a/",
        "a-b",
        "a b",
        "a/b/c/d/e/f/g",
        "a" * 201,
        123,
    ],
)
def test_invalid_group_paths_are_rejected(group):
    with pytest.raises(s.AuthoringError) as failure:
        source(group=group)
    assert failure.value.issues[0].parameter == "group"
    with pytest.raises(s.AuthoringError):
        model(group=group)
    with pytest.raises(s.AuthoringError):
        s.external_table(tier=s.Tier.Bronze, key="orders", partitioning=U, group=group)


def test_external_table_accepts_multi_segment_groups():
    external = s.external_table(
        tier=s.Tier.Bronze, key="orders", partitioning=U, group="google_ads/pmax"
    )
    defs = s.definitions(assets=[external])
    assert s.describe(defs)["assets"][0]["group"] == "google_ads/pmax"


def group_diagnostics(defs):
    return [
        item for item in s.describe(defs)["diagnostics"] if item["code"] == "group_key_mismatch"
    ]


def test_group_key_mismatch_diagnostic_is_emitted():
    defs = s.definitions(assets=[source("campaigns", connections=["google_ads"])])
    diagnostics = group_diagnostics(defs)
    assert len(diagnostics) == 1
    assert "bronze/campaigns" in diagnostics[0]["message"]
    assert "google_ads" in diagnostics[0]["message"]


@pytest.mark.parametrize("key", ["google_ads_campaigns", "google_ads"])
def test_group_key_mismatch_diagnostic_skips_matching_tables(key):
    defs = s.definitions(assets=[source(key, connections=["google_ads"])])
    assert group_diagnostics(defs) == []


def test_group_key_mismatch_diagnostic_skips_legacy_and_unrelated_groups():
    defs = s.definitions(
        assets=[
            source("campaigns"),
            source("campaigns_custom", connections=["google_ads"], group="custom"),
        ]
    )
    assert group_diagnostics(defs) == []


def test_group_key_mismatch_diagnostic_uses_the_first_group_segment():
    declared = source("campaigns", connections=["google_ads"], group="google_ads/pmax")
    assert len(group_diagnostics(s.definitions(assets=[declared]))) == 1


def test_pool_assignment_compiles_to_the_native_pool():
    declared = source(connections=["meta_ads"], pool="meta_ads")
    assert declared.options.pool == "meta_ads"
    defs = s.definitions(assets=[declared], pools={"meta_ads": 4})
    assert defs.get_assets_def(declared.key).node_def.pool == "meta_ads"


def test_model_pool_assignment_compiles_to_the_native_pool():
    declared = model(pool="meta_ads")
    defs = s.definitions(assets=[source(), declared], pools={"meta_ads": 4})
    assert defs.get_assets_def(declared.key).node_def.pool == "meta_ads"


@pytest.mark.parametrize(
    "pool",
    ["", "Meta_ads", "meta-ads", "meta ads", "_meta_ads", "1meta_ads", "a" * 65, 64],
)
def test_invalid_pool_names_are_rejected(pool):
    with pytest.raises(s.AuthoringError) as failure:
        source(pool=pool)
    assert failure.value.issues[0].parameter == "pool"
    with pytest.raises(s.AuthoringError):
        model(pool=pool)


def test_undeclared_pool_references_are_rejected():
    declared = source(pool="meta_ads")
    for pools in ({"google_ads": 1}, None):
        with pytest.raises(s.AuthoringError) as failure:
            s.definitions(assets=[declared], pools=pools)
        issue = failure.value.issues[0]
        assert issue.code == "invalid_option"
        assert issue.asset_key == "bronze/orders"
        assert issue.parameter == "pool"


@pytest.mark.parametrize("limit", [0, -1, 1.5, "4", True])
def test_pool_limits_must_be_positive_integers(limit):
    with pytest.raises(s.AuthoringError) as failure:
        s.definitions(assets=[source(pool="meta_ads")], pools={"meta_ads": limit})
    assert failure.value.issues[0].parameter == "pools"


@pytest.mark.parametrize("name", ["Meta-Ads", "1meta", "a" * 65])
def test_pool_declaration_names_are_validated(name):
    with pytest.raises(s.AuthoringError) as failure:
        s.definitions(assets=[source()], pools={name: 1})
    assert failure.value.issues[0].parameter == "pools"


def test_manifest_exposes_pools_and_declared_limits():
    declared = source(connections=["meta_ads"], pool="meta_ads")
    defs = s.definitions(assets=[declared], pools={"meta_ads": 4})
    manifest = describe_definitions(defs)
    assert manifest["version"] == 15
    assert manifest["assets"][0]["pool"] == "meta_ads"
    assert manifest["poolLimits"] == {"meta_ads": 4}
    assert s.describe(defs)["assets"][0]["pool"] == "meta_ads"


def test_manifest_omits_pool_fields_without_pool_assignments():
    manifest = describe_definitions(s.definitions(assets=[source()]))
    assert manifest["version"] == 15
    assert "pool" not in manifest["assets"][0]
    assert "poolLimits" not in manifest


def test_definitions_pin_the_segmentstream_engine_by_default():
    defs = s.definitions(assets=[source()])
    manifest = describe_definitions(defs)
    assert manifest["version"] == 15
    assert manifest["engine"] == "segmentstream"
    assert s.describe(defs)["engine"] == "segmentstream"


def test_definitions_declare_the_dagster_engine_explicitly():
    defs = s.definitions(assets=[source()], engine=s.Engine.Dagster)
    manifest = describe_definitions(defs)
    assert manifest["version"] == 15
    assert manifest["engine"] == "dagster"
    assert s.describe(defs)["engine"] == "dagster"


def test_definitions_declare_the_segmentstream_engine_explicitly():
    defs = s.definitions(
        assets=[source(), model()],
        checks=[],
        jobs=[s.job("report", assets=["gold/report"], include_upstream=True)],
        engine=s.Engine.SegmentStream,
    )
    manifest = describe_definitions(defs)
    assert manifest["engine"] == "segmentstream"
    assert s.describe(defs)["engine"] == "segmentstream"


def test_native_definitions_without_the_assembly_read_as_dagster():
    @dg.asset(key=["bronze", "native"], op_tags={"compute_type": "sql"})
    def native() -> ir.Table:
        raise AssertionError("Definition loading must not execute assets")

    assert describe_definitions(dg.Definitions(assets=[native]))["engine"] == "dagster"


@pytest.mark.parametrize("engine", ["segmentstream", "dagster", None, 1, True])
def test_engine_must_be_an_engine_member(engine):
    with pytest.raises(s.AuthoringError) as failure:
        s.definitions(assets=[source()], engine=engine)
    assert failure.value.issues[0].parameter == "engine"


def test_segmentstream_engine_refuses_native_dagster_objects():
    @dg.asset(key=["bronze", "native"], op_tags={"compute_type": "sql"})
    def native() -> ir.Table:
        raise AssertionError("Definition loading must not execute assets")

    @dg.asset_check(asset=["bronze", "orders"])
    def native_check() -> dg.AssetCheckResult:
        raise AssertionError("Definition loading must not execute checks")

    refused = [
        {"assets": [source(), native]},
        {"assets": [source()], "checks": [native_check]},
        {"assets": [source()], "resources": {"client": object()}},
        {"assets": [source()], "default_io_manager": False},
    ]
    for arguments in refused:
        for declared in ({"engine": s.Engine.SegmentStream}, {}):
            with pytest.raises(s.AuthoringError) as failure:
                s.definitions(**declared, **arguments)
            assert failure.value.issues[0].parameter == "engine"
            # The refusal names both ways out, the engine first, and the guide to it.
            message = str(failure.value)
            assert "Rewrite them as SDK declarations" in message
            assert "docs/pipeline-engine-migration.md" in message
            assert message.index("Rewrite them") < message.index("declare engine=s.Engine.Dagster")
            assert "works until 2026-12-29" in message
    # The same objects are accepted on Dagster.
    s.definitions(assets=[source(), native], checks=[native_check], engine=s.Engine.Dagster)
