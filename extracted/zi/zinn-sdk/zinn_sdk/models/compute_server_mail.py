from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_mail_reason_type_1 import ComputeServerMailReasonType1
from ..models.compute_server_mail_reason_type_2_type_1 import ComputeServerMailReasonType2Type1
from ..models.compute_server_mail_reason_type_3_type_1 import ComputeServerMailReasonType3Type1

if TYPE_CHECKING:
    from ..models.compute_server_mail_domains_item import ComputeServerMailDomainsItem
    from ..models.compute_server_mail_totals import ComputeServerMailTotals


T = TypeVar("T", bound="ComputeServerMail")


@_attrs_define
class ComputeServerMail:
    """The email a managed server carries, one row per site domain on it (DAY-1097).

    Attributes:
        managed (bool): True when the platform runs this server as a site host.
        mail_visible (bool): True when the caller may view mail; false rows carry the domains only.
        domains (list[ComputeServerMailDomainsItem]):
        totals (ComputeServerMailTotals):
        relay_host (str): The sending pool outbound mail from the server relays through.
        on_box_mail_offered (bool): True when the org may run a domain's mail on the server itself; false under a white-
            label entitlement with no reseller mail brand, where only Google Workspace, Microsoft 365 or the org's own
            provider are offered.
        reason (ComputeServerMailReasonType1 | ComputeServerMailReasonType2Type1 | ComputeServerMailReasonType3Type1 |
            None): Why there is no reading; null on a reading.
    """

    managed: bool
    mail_visible: bool
    domains: list[ComputeServerMailDomainsItem]
    totals: ComputeServerMailTotals
    relay_host: str
    on_box_mail_offered: bool
    reason: ComputeServerMailReasonType1 | ComputeServerMailReasonType2Type1 | ComputeServerMailReasonType3Type1 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        managed = self.managed

        mail_visible = self.mail_visible

        domains = []
        for domains_item_data in self.domains:
            domains_item = domains_item_data.to_dict()
            domains.append(domains_item)

        totals = self.totals.to_dict()

        relay_host = self.relay_host

        on_box_mail_offered = self.on_box_mail_offered

        reason: None | str
        if isinstance(self.reason, ComputeServerMailReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerMailReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeServerMailReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "managed": managed,
                "mail_visible": mail_visible,
                "domains": domains,
                "totals": totals,
                "relay_host": relay_host,
                "on_box_mail_offered": on_box_mail_offered,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_mail_domains_item import ComputeServerMailDomainsItem  # noqa: PLC0415
        from ..models.compute_server_mail_totals import ComputeServerMailTotals  # noqa: PLC0415

        d = dict(src_dict)
        managed = d.pop("managed")

        mail_visible = d.pop("mail_visible")

        domains = []
        _domains = d.pop("domains")
        for domains_item_data in _domains:
            domains_item = ComputeServerMailDomainsItem.from_dict(domains_item_data)

            domains.append(domains_item)

        totals = ComputeServerMailTotals.from_dict(d.pop("totals"))

        relay_host = d.pop("relay_host")

        on_box_mail_offered = d.pop("on_box_mail_offered")

        def _parse_reason(
            data: object,
        ) -> (
            ComputeServerMailReasonType1 | ComputeServerMailReasonType2Type1 | ComputeServerMailReasonType3Type1 | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = ComputeServerMailReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = ComputeServerMailReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = ComputeServerMailReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerMailReasonType1
                | ComputeServerMailReasonType2Type1
                | ComputeServerMailReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        compute_server_mail = cls(
            managed=managed,
            mail_visible=mail_visible,
            domains=domains,
            totals=totals,
            relay_host=relay_host,
            on_box_mail_offered=on_box_mail_offered,
            reason=reason,
        )

        compute_server_mail.additional_properties = d
        return compute_server_mail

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
