from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DomainEmailRoutingImpact")


@_attrs_define
class DomainEmailRoutingImpact:
    """What turning routing on would replace, measured against the zone's live records.

    Attributes:
        safe (bool): `false` both when the zone already receives mail elsewhere **and** when the zone could not be read.
            "We could not look" must never render as "nothing would be lost", so it is never `true` by default. Example:
            True.
        reason (str):
        existing_apex_mx (list[str]): Every apex `MX` currently published, in the order the provider returned them.
        foreign_mx (list[str]): The apex `MX` targets that are not the routing provider's — the reason for a refusal.
        foreign_spf_includes (list[str]): `include:` mechanisms in the current apex SPF that the new record would drop.
            Any service sending as this domain through those needs adding again afterwards.
        would_delete (list[str]): The records enabling would remove or replace, as `NAME TYPE VALUE`.
        zone_unreadable (bool): Reported separately from `safe` because the two need completely different copy — one is
            "fix your delegation", the other is "you will lose Google Workspace". Example: False.
        warnings (list[str]):
    """

    safe: bool
    reason: str
    existing_apex_mx: list[str]
    foreign_mx: list[str]
    foreign_spf_includes: list[str]
    would_delete: list[str]
    zone_unreadable: bool
    warnings: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        safe = self.safe

        reason = self.reason

        existing_apex_mx = self.existing_apex_mx

        foreign_mx = self.foreign_mx

        foreign_spf_includes = self.foreign_spf_includes

        would_delete = self.would_delete

        zone_unreadable = self.zone_unreadable

        warnings = self.warnings

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "safe": safe,
                "reason": reason,
                "existing_apex_mx": existing_apex_mx,
                "foreign_mx": foreign_mx,
                "foreign_spf_includes": foreign_spf_includes,
                "would_delete": would_delete,
                "zone_unreadable": zone_unreadable,
                "warnings": warnings,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        safe = d.pop("safe")

        reason = d.pop("reason")

        existing_apex_mx = cast(list[str], d.pop("existing_apex_mx"))

        foreign_mx = cast(list[str], d.pop("foreign_mx"))

        foreign_spf_includes = cast(list[str], d.pop("foreign_spf_includes"))

        would_delete = cast(list[str], d.pop("would_delete"))

        zone_unreadable = d.pop("zone_unreadable")

        warnings = cast(list[str], d.pop("warnings"))

        domain_email_routing_impact = cls(
            safe=safe,
            reason=reason,
            existing_apex_mx=existing_apex_mx,
            foreign_mx=foreign_mx,
            foreign_spf_includes=foreign_spf_includes,
            would_delete=would_delete,
            zone_unreadable=zone_unreadable,
            warnings=warnings,
        )

        domain_email_routing_impact.additional_properties = d
        return domain_email_routing_impact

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
