from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.partner_panel_access_invitation_type_1 import PartnerPanelAccessInvitationType1


T = TypeVar("T", bound="PartnerPanelAccess")


@_attrs_define
class PartnerPanelAccess:
    """
    Attributes:
        member (bool): The linked e-mail already belongs to the customer's organization.
        email (str):
        panel_url (str): The control-panel address to give the customer.
        invitation (None | PartnerPanelAccessInvitationType1):
    """

    member: bool
    email: str
    panel_url: str
    invitation: None | PartnerPanelAccessInvitationType1
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.partner_panel_access_invitation_type_1 import PartnerPanelAccessInvitationType1  # noqa: PLC0415

        member = self.member

        email = self.email

        panel_url = self.panel_url

        invitation: dict[str, Any] | None
        if isinstance(self.invitation, PartnerPanelAccessInvitationType1):
            invitation = self.invitation.to_dict()
        else:
            invitation = self.invitation

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "member": member,
                "email": email,
                "panel_url": panel_url,
                "invitation": invitation,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_panel_access_invitation_type_1 import PartnerPanelAccessInvitationType1  # noqa: PLC0415

        d = dict(src_dict)
        member = d.pop("member")

        email = d.pop("email")

        panel_url = d.pop("panel_url")

        def _parse_invitation(data: object) -> None | PartnerPanelAccessInvitationType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                invitation_type_1 = PartnerPanelAccessInvitationType1.from_dict(data)

                return invitation_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerPanelAccessInvitationType1, data)

        invitation = _parse_invitation(d.pop("invitation"))

        partner_panel_access = cls(
            member=member,
            email=email,
            panel_url=panel_url,
            invitation=invitation,
        )

        partner_panel_access.additional_properties = d
        return partner_panel_access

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
