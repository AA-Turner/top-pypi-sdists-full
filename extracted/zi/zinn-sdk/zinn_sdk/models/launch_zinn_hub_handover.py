from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.launch_zinn_hub_handover_reason_code import LaunchZinnHubHandoverReasonCode

T = TypeVar("T", bound="LaunchZinnHubHandover")


@_attrs_define
class LaunchZinnHubHandover:
    """
    Attributes:
        url (None | str):
        filled_in (bool): False when the link opens Zinn Hub®'s own form with only the address filled in.
        expires_at (datetime.datetime | None):
        agreed_at (datetime.datetime | None): When the customer agreed, as Zinn Hub® was told. Null when no facts were
            sent.
        options_ignored (list[str]): Extras Zinn Hub® does not sell for this website, by their key.
        reason_code (LaunchZinnHubHandoverReasonCode):
    """

    url: None | str
    filled_in: bool
    expires_at: datetime.datetime | None
    agreed_at: datetime.datetime | None
    options_ignored: list[str]
    reason_code: LaunchZinnHubHandoverReasonCode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url: None | str
        url = self.url

        filled_in = self.filled_in

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        agreed_at: None | str
        if isinstance(self.agreed_at, datetime.datetime):
            agreed_at = self.agreed_at.isoformat()
        else:
            agreed_at = self.agreed_at

        options_ignored = self.options_ignored

        reason_code = self.reason_code.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "filled_in": filled_in,
                "expires_at": expires_at,
                "agreed_at": agreed_at,
                "options_ignored": options_ignored,
                "reason_code": reason_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        url = _parse_url(d.pop("url"))

        filled_in = d.pop("filled_in")

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        def _parse_agreed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                agreed_at_type_0 = datetime.datetime.fromisoformat(data)

                return agreed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        agreed_at = _parse_agreed_at(d.pop("agreed_at"))

        options_ignored = cast(list[str], d.pop("options_ignored"))

        reason_code = LaunchZinnHubHandoverReasonCode(d.pop("reason_code"))

        launch_zinn_hub_handover = cls(
            url=url,
            filled_in=filled_in,
            expires_at=expires_at,
            agreed_at=agreed_at,
            options_ignored=options_ignored,
            reason_code=reason_code,
        )

        launch_zinn_hub_handover.additional_properties = d
        return launch_zinn_hub_handover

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
