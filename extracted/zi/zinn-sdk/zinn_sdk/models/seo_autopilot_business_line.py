from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_business_line_state import SeoAutopilotBusinessLineState

T = TypeVar("T", bound="SeoAutopilotBusinessLine")


@_attrs_define
class SeoAutopilotBusinessLine:
    """
    Attributes:
        phone_number (str): E.164; empty while the order is still being placed.
        country (str): ISO 3166-1 alpha-2.
        state (SeoAutopilotBusinessLineState):
        is_nap (bool): True when the line was rented before the first listing went out, so every listing shows it; false
            = used only to receive verification codes.
        forwards_to (str): The brand's own phone that calls to the line ring.
    """

    phone_number: str
    country: str
    state: SeoAutopilotBusinessLineState
    is_nap: bool
    forwards_to: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phone_number = self.phone_number

        country = self.country

        state = self.state.value

        is_nap = self.is_nap

        forwards_to = self.forwards_to

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phone_number": phone_number,
                "country": country,
                "state": state,
                "is_nap": is_nap,
                "forwards_to": forwards_to,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phone_number = d.pop("phone_number")

        country = d.pop("country")

        state = SeoAutopilotBusinessLineState(d.pop("state"))

        is_nap = d.pop("is_nap")

        forwards_to = d.pop("forwards_to")

        seo_autopilot_business_line = cls(
            phone_number=phone_number,
            country=country,
            state=state,
            is_nap=is_nap,
            forwards_to=forwards_to,
        )

        seo_autopilot_business_line.additional_properties = d
        return seo_autopilot_business_line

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
