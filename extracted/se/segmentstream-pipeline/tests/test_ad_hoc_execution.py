import dagster as dg

from segmentstream._runtime_requirements import runtime_requirements
from segmentstream.authoring._native_inspection import describe_definitions


def _metadata(definitions):
    description = describe_definitions(definitions)
    assert description["version"] == 15
    assert description["executionCapabilities"] == {"assetRuns": True}
    return {item["key"]: item["adHocExecution"] for item in description["assets"]}


def test_no_named_jobs_and_external_assets_publish_explicit_eligibility():
    @dg.asset(deps=["existing"])
    def orders():
        raise AssertionError("Inspection must never execute assets")

    metadata = _metadata(dg.Definitions(assets=[orders, dg.AssetSpec("existing")]))
    assert metadata["orders"] == {
        "materializable": True,
        "requiredAssetKeys": ["orders"],
        "requiresRunConfig": False,
    }
    assert metadata["existing"] == {
        "materializable": False,
        "requiredAssetKeys": [],
        "requiresRunConfig": False,
    }


def test_non_subsettable_native_asset_required_set_is_published():
    @dg.multi_asset(outs={"a": dg.AssetOut(), "b": dg.AssetOut()})
    def both():
        raise AssertionError("Inspection must never execute assets")

    metadata = _metadata(dg.Definitions(assets=[both]))
    assert metadata["a"]["requiredAssetKeys"] == ["a", "b"]
    assert metadata["b"]["requiredAssetKeys"] == ["a", "b"]


def test_non_subsettable_check_execution_set_adds_its_other_target_assets():
    @dg.asset
    def a():
        pass

    @dg.asset
    def b():
        pass

    @dg.multi_asset_check(
        specs=[dg.AssetCheckSpec("valid", asset=a), dg.AssetCheckSpec("valid", asset=b)]
    )
    def both_checks():
        raise AssertionError("Inspection must not execute checks")

    metadata = _metadata(dg.Definitions(assets=[a, b], asset_checks=[both_checks]))
    assert metadata["a"]["requiredAssetKeys"] == ["a", "b"]
    assert metadata["b"]["requiredAssetKeys"] == ["a", "b"]


def test_required_native_config_is_not_inherited_from_named_job():
    @dg.asset(config_schema={"threshold": int})
    def orders(context):
        pass

    defs = dg.Definitions(
        assets=[orders],
        jobs=[
            dg.define_asset_job(
                "configured", config={"ops": {"orders": {"config": {"threshold": 1}}}}
            )
        ],
    )
    assert _metadata(defs)["orders"]["requiresRunConfig"] is True


def test_definition_defaults_and_environment_sources_are_validated_without_resolution(monkeypatch):
    monkeypatch.delenv("AD_HOC_TEST_CREDENTIAL", raising=False)

    @dg.resource(
        config_schema={
            "credential": dg.Field(dg.StringSource, default_value={"env": "AD_HOC_TEST_CREDENTIAL"})
        }
    )
    def connection(context):
        raise AssertionError("Inspection must never initialize resources")

    @dg.asset(
        config_schema={"limit": dg.Field(int, default_value=1)},
        required_resource_keys={"connection"},
    )
    def orders(context):
        pass

    metadata = _metadata(dg.Definitions(assets=[orders], resources={"connection": connection}))
    assert metadata["orders"]["requiresRunConfig"] is False


def test_check_config_and_undeclared_check_capabilities_block_ad_hoc():
    @dg.asset(metadata=runtime_requirements(connections=["warehouse"]))
    def orders():
        pass

    @dg.asset_check(
        asset=orders,
        config_schema={"threshold": int},
        metadata=runtime_requirements(secrets=["check-key"]),
    )
    def check(context, orders):
        raise AssertionError("Inspection must never execute checks")

    metadata = _metadata(dg.Definitions(assets=[orders], asset_checks=[check]))
    assert metadata["orders"]["requiresRunConfig"] is True
    assert metadata["orders"]["unavailableReason"] == "undeclared_check_capabilities"


def test_read_only_connection_policy_preserves_asset_and_check_capability_bounds():
    from segmentstream_connections import XeroConnection
    from segmentstream_connections._inspection import connections_manifest

    connection = XeroConnection(key="xero_read", read_only=True)

    @dg.asset(metadata=runtime_requirements(connections=[connection.key]))
    def invoices():
        raise AssertionError("Inspection must not call the provider")

    @dg.asset_check(asset=invoices, metadata=runtime_requirements(connections=[connection.key]))
    def checked(invoices):
        raise AssertionError("Inspection must not execute checks")

    definitions = dg.Definitions(assets=[invoices], asset_checks=[checked])
    asset = describe_definitions(definitions)["assets"][0]
    assert asset["adHocExecution"] == {
        "materializable": True,
        "requiredAssetKeys": ["invoices"],
        "requiresRunConfig": False,
    }
    assert asset["runtimeRequirements"] == {"connections": ["xero_read"], "secrets": []}
    declaration = connections_manifest((connection,))["connections"][0]
    assert declaration["readOnly"] is True
    assert declaration["key"] == "xero_read"


def test_native_config_mapping_is_marked_unavailable_without_execution():
    @dg.op
    def body():
        pass

    @dg.config_mapping(config_schema={})
    def config_mapping(_):
        raise AssertionError("Inspection must never invoke config mappings")

    @dg.graph(config=config_mapping)
    def mapped():
        return body()

    asset = dg.AssetsDefinition.from_graph(mapped)
    metadata = _metadata(dg.Definitions(assets=[asset]))
    assert metadata["mapped"]["unavailableReason"] == "unsupported_native_config"
