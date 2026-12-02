from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_panel_invite_status import PartnerPanelInviteStatus

T = TypeVar("T", bound="PartnerPanelInvite")


@_attrs_define
class PartnerPanelInvite:
    """
    Attributes:
        status (PartnerPanelInviteStatus):
        invitation_id (None | UUID):
        accept_url (str):
        email (str):
    """

    status: PartnerPanelInviteStatus
    invitation_id: None | UUID
    accept_url: str
    email: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        invitation_id: None | str
        if isinstance(self.invitation_id, UUID):
            invitation_id = str(self.invitation_id)
        else:
            invitation_id = self.invitation_id

        accept_url = self.accept_url

        email = self.email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "invitation_id": invitation_id,
                "accept_url": accept_url,
                "email": email,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = PartnerPanelInviteStatus(d.pop("status"))

        def _parse_invitation_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                invitation_id_type_0 = UUID(data)

                return invitation_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        invitation_id = _parse_invitation_id(d.pop("invitation_id"))

        accept_url = d.pop("accept_url")

        email = d.pop("email")

        partner_panel_invite = cls(
            status=status,
            invitation_id=invitation_id,
            accept_url=accept_url,
            email=email,
        )

        partner_panel_invite.additional_properties = d
        return partner_panel_invite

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
