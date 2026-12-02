from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_sender_dns_change import EmailMarketingSenderDnsChange
    from ..models.email_marketing_sender_dns_plan_refusal_type_0 import EmailMarketingSenderDnsPlanRefusalType0


T = TypeVar("T", bound="EmailMarketingSenderDnsPlan")


@_attrs_define
class EmailMarketingSenderDnsPlan:
    """
    Attributes:
        domain (str):
        zone (str):
        writable (bool): Whether we serve this zone's DNS and can write it.
        refusal (EmailMarketingSenderDnsPlanRefusalType0 | None): Why it is not writable, as a catalogue key the
            dashboard renders.
        changes (list[EmailMarketingSenderDnsChange]):
    """

    domain: str
    zone: str
    writable: bool
    refusal: EmailMarketingSenderDnsPlanRefusalType0 | None
    changes: list[EmailMarketingSenderDnsChange]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_sender_dns_plan_refusal_type_0 import EmailMarketingSenderDnsPlanRefusalType0  # noqa: PLC0415

        domain = self.domain

        zone = self.zone

        writable = self.writable

        refusal: dict[str, Any] | None
        if isinstance(self.refusal, EmailMarketingSenderDnsPlanRefusalType0):
            refusal = self.refusal.to_dict()
        else:
            refusal = self.refusal

        changes = []
        for changes_item_data in self.changes:
            changes_item = changes_item_data.to_dict()
            changes.append(changes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "zone": zone,
                "writable": writable,
                "refusal": refusal,
                "changes": changes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_sender_dns_change import EmailMarketingSenderDnsChange  # noqa: PLC0415
        from ..models.email_marketing_sender_dns_plan_refusal_type_0 import EmailMarketingSenderDnsPlanRefusalType0  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        zone = d.pop("zone")

        writable = d.pop("writable")

        def _parse_refusal(data: object) -> EmailMarketingSenderDnsPlanRefusalType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                refusal_type_0 = EmailMarketingSenderDnsPlanRefusalType0.from_dict(data)

                return refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingSenderDnsPlanRefusalType0 | None, data)

        refusal = _parse_refusal(d.pop("refusal"))

        changes = []
        _changes = d.pop("changes")
        for changes_item_data in _changes:
            changes_item = EmailMarketingSenderDnsChange.from_dict(changes_item_data)

            changes.append(changes_item)

        email_marketing_sender_dns_plan = cls(
            domain=domain,
            zone=zone,
            writable=writable,
            refusal=refusal,
            changes=changes,
        )

        email_marketing_sender_dns_plan.additional_properties = d
        return email_marketing_sender_dns_plan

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
