from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_deliverability_report_sending_address_state import MailDeliverabilityReportSendingAddressState

T = TypeVar("T", bound="MailDeliverabilityReportSendingAddress")


@_attrs_define
class MailDeliverabilityReportSendingAddress:
    """
    Attributes:
        shared (bool): Always true. The address is shared, so its reputation is shared.
        state (MailDeliverabilityReportSendingAddressState): `unknown` when it has never been checked or the last check
            could not read every list and found nothing on the ones it could; never reported as `clean`.
        listed_on (list[str]): The public blocklists that list it now.
        checked_at (datetime.datetime | None):
    """

    shared: bool
    state: MailDeliverabilityReportSendingAddressState
    listed_on: list[str]
    checked_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        shared = self.shared

        state = self.state.value

        listed_on = self.listed_on

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "shared": shared,
                "state": state,
                "listed_on": listed_on,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        shared = d.pop("shared")

        state = MailDeliverabilityReportSendingAddressState(d.pop("state"))

        listed_on = cast(list[str], d.pop("listed_on"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        mail_deliverability_report_sending_address = cls(
            shared=shared,
            state=state,
            listed_on=listed_on,
            checked_at=checked_at,
        )

        mail_deliverability_report_sending_address.additional_properties = d
        return mail_deliverability_report_sending_address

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
