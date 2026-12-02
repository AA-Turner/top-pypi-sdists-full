from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MigrationDiscoveryCandidate")


@_attrs_define
class MigrationDiscoveryCandidate:
    """One possible source, with the evidence for it rather than a bare score, so a customer who disagrees with the answer
    can see what it rests on.

        Attributes:
            source (str):
            port (int):
            confidence (int):
            signals (list[str]): Machine codes from the evidence vocabulary — `panel_banner`, `panel_port`,
                `transport_port`, `ai_identified`. Localised by the client; never shown as-is.
    """

    source: str
    port: int
    confidence: int
    signals: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source

        port = self.port

        confidence = self.confidence

        signals = self.signals

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "port": port,
                "confidence": confidence,
                "signals": signals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = d.pop("source")

        port = d.pop("port")

        confidence = d.pop("confidence")

        signals = cast(list[str], d.pop("signals"))

        migration_discovery_candidate = cls(
            source=source,
            port=port,
            confidence=confidence,
            signals=signals,
        )

        migration_discovery_candidate.additional_properties = d
        return migration_discovery_candidate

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
