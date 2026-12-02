from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_site_move_tls_state import PartnerSiteMoveTlsState

T = TypeVar("T", bound="PartnerSiteMoveTls")


@_attrs_define
class PartnerSiteMoveTls:
    """
    Attributes:
        state (PartnerSiteMoveTlsState): The origin certificate for `domain`. `deferred` until the domain reaches us.
        detail (str):
    """

    state: PartnerSiteMoveTlsState
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = PartnerSiteMoveTlsState(d.pop("state"))

        detail = d.pop("detail")

        partner_site_move_tls = cls(
            state=state,
            detail=detail,
        )

        partner_site_move_tls.additional_properties = d
        return partner_site_move_tls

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
