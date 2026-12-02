from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_panel_access_invitation_type_1_status import PartnerPanelAccessInvitationType1Status

T = TypeVar("T", bound="PartnerPanelAccessInvitationType1")


@_attrs_define
class PartnerPanelAccessInvitationType1:
    """
    Attributes:
        status (PartnerPanelAccessInvitationType1Status):
        sent_at (datetime.datetime):
        expires_at (datetime.datetime):
        email (str):
    """

    status: PartnerPanelAccessInvitationType1Status
    sent_at: datetime.datetime
    expires_at: datetime.datetime
    email: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        sent_at = self.sent_at.isoformat()

        expires_at = self.expires_at.isoformat()

        email = self.email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "sent_at": sent_at,
                "expires_at": expires_at,
                "email": email,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = PartnerPanelAccessInvitationType1Status(d.pop("status"))

        sent_at = datetime.datetime.fromisoformat(d.pop("sent_at"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        email = d.pop("email")

        partner_panel_access_invitation_type_1 = cls(
            status=status,
            sent_at=sent_at,
            expires_at=expires_at,
            email=email,
        )

        partner_panel_access_invitation_type_1.additional_properties = d
        return partner_panel_access_invitation_type_1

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
