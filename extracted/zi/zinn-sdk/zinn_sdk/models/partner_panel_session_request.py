from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_panel_session_request_next import PartnerPanelSessionRequestNext
from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerPanelSessionRequest")


@_attrs_define
class PartnerPanelSessionRequest:
    """
    Attributes:
        site_id (None | Unset | UUID): Open the session on this site (it must be in the customer's organization).
        next_ (PartnerPanelSessionRequestNext | Unset): Land on this page after sign-in instead of the dashboard
            (ignored when `site_id` is set) — for a line the partner does not sell itself (owner D7, 2026-10-06). A fixed
            allow-list; any other value is a `422` on `next`.
    """

    site_id: None | Unset | UUID = UNSET
    next_: PartnerPanelSessionRequestNext | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        next_: str | Unset = UNSET
        if not isinstance(self.next_, Unset):
            next_ = self.next_.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if next_ is not UNSET:
            field_dict["next"] = next_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        _next_ = d.pop("next", UNSET)
        next_: PartnerPanelSessionRequestNext | Unset
        if isinstance(_next_, Unset):
            next_ = UNSET
        else:
            next_ = PartnerPanelSessionRequestNext(_next_)

        partner_panel_session_request = cls(
            site_id=site_id,
            next_=next_,
        )

        partner_panel_session_request.additional_properties = d
        return partner_panel_session_request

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
