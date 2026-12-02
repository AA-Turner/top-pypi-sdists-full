from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="WorkloadMemory")


@_attrs_define
class WorkloadMemory:
    """One pod's memory against the limit it will be OOM-killed at.

    Attributes:
        namespace (str):
        pod (str):
        used_fraction (float): Working set over memory limit, from the `zinn:pod_memory_limit_fraction` recording rule
            the memory alerts themselves fire on.
        at_risk (bool): At or past `memory_warn_fraction`.
        critical (bool): At or past `memory_critical_fraction`.
    """

    namespace: str
    pod: str
    used_fraction: float
    at_risk: bool
    critical: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        namespace = self.namespace

        pod = self.pod

        used_fraction = self.used_fraction

        at_risk = self.at_risk

        critical = self.critical

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "namespace": namespace,
                "pod": pod,
                "used_fraction": used_fraction,
                "at_risk": at_risk,
                "critical": critical,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        namespace = d.pop("namespace")

        pod = d.pop("pod")

        used_fraction = d.pop("used_fraction")

        at_risk = d.pop("at_risk")

        critical = d.pop("critical")

        workload_memory = cls(
            namespace=namespace,
            pod=pod,
            used_fraction=used_fraction,
            at_risk=at_risk,
            critical=critical,
        )

        workload_memory.additional_properties = d
        return workload_memory

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
