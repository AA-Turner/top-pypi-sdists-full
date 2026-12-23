from typing import Any

from statsig_python_core import StatsigOptions, StatsigUser


def test_recursive_custom_fields() -> None:
    fields: dict[str, Any] = {"profile": {"active": True, "limits": [1, None, 3]}}
    options = StatsigOptions(global_custom_fields=fields)
    assert options.global_custom_fields == fields
    assert StatsigUser("user", custom=fields).custom == fields
