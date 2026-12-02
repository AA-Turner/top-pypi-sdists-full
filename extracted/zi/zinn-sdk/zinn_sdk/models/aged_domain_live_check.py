from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.aged_domain_live_check_state import AgedDomainLiveCheckState

T = TypeVar("T", bound="AgedDomainLiveCheck")


@_attrs_define
class AgedDomainLiveCheck:
    """
    Attributes:
        state (AgedDomainLiveCheckState): The last live answer. `held` — another customer's open order holds it;
            `unknown` — the supplier did not answer (never read as sold); null — never checked.
        message (str):
        checked_at (datetime.datetime | None):
        checking (bool): A check asked for has not answered yet.
    """

    state: AgedDomainLiveCheckState
    message: str
    checked_at: datetime.datetime | None
    checking: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        message = self.message

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        checking = self.checking

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "message": message,
                "checked_at": checked_at,
                "checking": checking,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = AgedDomainLiveCheckState(d.pop("state"))

        message = d.pop("message")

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

        checking = d.pop("checking")

        aged_domain_live_check = cls(
            state=state,
            message=message,
            checked_at=checked_at,
            checking=checking,
        )

        aged_domain_live_check.additional_properties = d
        return aged_domain_live_check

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
