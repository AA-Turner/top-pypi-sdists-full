from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_data_account_status import SeoDataAccountStatus

if TYPE_CHECKING:
    from ..models.seo_data_account_allowance import SeoDataAccountAllowance


T = TypeVar("T", bound="SeoDataAccount")


@_attrs_define
class SeoDataAccount:
    """
    Attributes:
        vendor (str):
        key_hint (str): The last four characters of the key — never more.
        status (SeoDataAccountStatus):
        status_reason (str):
        allowance (SeoDataAccountAllowance): What the vendor last reported for free, read at `checked_at`.
        checked_at (datetime.datetime | None):
        connected_at (datetime.datetime | None):
    """

    vendor: str
    key_hint: str
    status: SeoDataAccountStatus
    status_reason: str
    allowance: SeoDataAccountAllowance
    checked_at: datetime.datetime | None
    connected_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vendor = self.vendor

        key_hint = self.key_hint

        status = self.status.value

        status_reason = self.status_reason

        allowance = self.allowance.to_dict()

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        connected_at: None | str
        if isinstance(self.connected_at, datetime.datetime):
            connected_at = self.connected_at.isoformat()
        else:
            connected_at = self.connected_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vendor": vendor,
                "key_hint": key_hint,
                "status": status,
                "status_reason": status_reason,
                "allowance": allowance,
                "checked_at": checked_at,
                "connected_at": connected_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_data_account_allowance import SeoDataAccountAllowance  # noqa: PLC0415

        d = dict(src_dict)
        vendor = d.pop("vendor")

        key_hint = d.pop("key_hint")

        status = SeoDataAccountStatus(d.pop("status"))

        status_reason = d.pop("status_reason")

        allowance = SeoDataAccountAllowance.from_dict(d.pop("allowance"))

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

        def _parse_connected_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connected_at_type_0 = datetime.datetime.fromisoformat(data)

                return connected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        connected_at = _parse_connected_at(d.pop("connected_at"))

        seo_data_account = cls(
            vendor=vendor,
            key_hint=key_hint,
            status=status,
            status_reason=status_reason,
            allowance=allowance,
            checked_at=checked_at,
            connected_at=connected_at,
        )

        seo_data_account.additional_properties = d
        return seo_data_account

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
