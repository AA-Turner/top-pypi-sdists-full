import dagster as native

import segmentstream.dagster as supported


def test_supported_dagster_api_preserves_object_identity() -> None:
    for name in supported.__all__:
        assert getattr(supported, name) is getattr(native, name)


def test_unsupported_dagster_partition_and_automation_apis_are_not_exported() -> None:
    assert not hasattr(supported, "HourlyPartitionsDefinition")
    assert not hasattr(supported, "DynamicPartitionsDefinition")
    assert not hasattr(supported, "SensorDefinition")
    assert not hasattr(supported, "ScheduleDefinition")
