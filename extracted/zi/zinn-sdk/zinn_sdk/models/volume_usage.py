from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="VolumeUsage")


@_attrs_define
class VolumeUsage:
    """One PersistentVolumeClaim's disk.

    Attributes:
        namespace (str):
        claim (str): The PersistentVolumeClaim name, as `kubectl get pvc` shows it.
        used_bytes (int):
        capacity_bytes (int):
        used_fraction (float): Used over capacity. **Zero when `measurable` is false** - an unreadable volume is not an
            empty one, and the two must not be confused by a caller sorting on this field.
        measurable (bool): False when capacity reads as zero, i.e. the volume cannot be sized.
        at_risk (bool): At or past `volume_warn_fraction`, and measurable.
    """

    namespace: str
    claim: str
    used_bytes: int
    capacity_bytes: int
    used_fraction: float
    measurable: bool
    at_risk: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        namespace = self.namespace

        claim = self.claim

        used_bytes = self.used_bytes

        capacity_bytes = self.capacity_bytes

        used_fraction = self.used_fraction

        measurable = self.measurable

        at_risk = self.at_risk

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "namespace": namespace,
                "claim": claim,
                "used_bytes": used_bytes,
                "capacity_bytes": capacity_bytes,
                "used_fraction": used_fraction,
                "measurable": measurable,
                "at_risk": at_risk,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        namespace = d.pop("namespace")

        claim = d.pop("claim")

        used_bytes = d.pop("used_bytes")

        capacity_bytes = d.pop("capacity_bytes")

        used_fraction = d.pop("used_fraction")

        measurable = d.pop("measurable")

        at_risk = d.pop("at_risk")

        volume_usage = cls(
            namespace=namespace,
            claim=claim,
            used_bytes=used_bytes,
            capacity_bytes=capacity_bytes,
            used_fraction=used_fraction,
            measurable=measurable,
            at_risk=at_risk,
        )

        volume_usage.additional_properties = d
        return volume_usage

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
