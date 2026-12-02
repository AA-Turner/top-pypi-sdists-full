from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_sender_dns_change import EmailMarketingSenderDnsChange
    from ..models.email_marketing_sender_health import EmailMarketingSenderHealth


T = TypeVar("T", bound="ApplyEmailMarketingSenderDnsResponse200")


@_attrs_define
class ApplyEmailMarketingSenderDnsResponse200:
    """
    Attributes:
        domain (str):
        zone (str):
        changes (list[EmailMarketingSenderDnsChange]):
        written (int):
        health (EmailMarketingSenderHealth | None):
    """

    domain: str
    zone: str
    changes: list[EmailMarketingSenderDnsChange]
    written: int
    health: EmailMarketingSenderHealth | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_sender_health import EmailMarketingSenderHealth  # noqa: PLC0415

        domain = self.domain

        zone = self.zone

        changes = []
        for changes_item_data in self.changes:
            changes_item = changes_item_data.to_dict()
            changes.append(changes_item)

        written = self.written

        health: dict[str, Any] | None
        if isinstance(self.health, EmailMarketingSenderHealth):
            health = self.health.to_dict()
        else:
            health = self.health

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "zone": zone,
                "changes": changes,
                "written": written,
                "health": health,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_sender_dns_change import EmailMarketingSenderDnsChange  # noqa: PLC0415
        from ..models.email_marketing_sender_health import EmailMarketingSenderHealth  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        zone = d.pop("zone")

        changes = []
        _changes = d.pop("changes")
        for changes_item_data in _changes:
            changes_item = EmailMarketingSenderDnsChange.from_dict(changes_item_data)

            changes.append(changes_item)

        written = d.pop("written")

        def _parse_health(data: object) -> EmailMarketingSenderHealth | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                health_type_1 = EmailMarketingSenderHealth.from_dict(data)

                return health_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingSenderHealth | None, data)

        health = _parse_health(d.pop("health"))

        apply_email_marketing_sender_dns_response_200 = cls(
            domain=domain,
            zone=zone,
            changes=changes,
            written=written,
            health=health,
        )

        apply_email_marketing_sender_dns_response_200.additional_properties = d
        return apply_email_marketing_sender_dns_response_200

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
