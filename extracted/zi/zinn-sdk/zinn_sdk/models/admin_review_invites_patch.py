from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_review_invites_patch_template_ids import AdminReviewInvitesPatchTemplateIds


T = TypeVar("T", bound="AdminReviewInvitesPatch")


@_attrs_define
class AdminReviewInvitesPatch:
    """
    Attributes:
        enabled (bool | Unset):
        bcc_address (str | Unset):
        message_ids (list[str] | Unset):
        template_ids (AdminReviewInvitesPatchTemplateIds | Unset):
    """

    enabled: bool | Unset = UNSET
    bcc_address: str | Unset = UNSET
    message_ids: list[str] | Unset = UNSET
    template_ids: AdminReviewInvitesPatchTemplateIds | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        bcc_address = self.bcc_address

        message_ids: list[str] | Unset = UNSET
        if not isinstance(self.message_ids, Unset):
            message_ids = self.message_ids

        template_ids: dict[str, Any] | Unset = UNSET
        if not isinstance(self.template_ids, Unset):
            template_ids = self.template_ids.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if bcc_address is not UNSET:
            field_dict["bcc_address"] = bcc_address
        if message_ids is not UNSET:
            field_dict["message_ids"] = message_ids
        if template_ids is not UNSET:
            field_dict["template_ids"] = template_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_review_invites_patch_template_ids import AdminReviewInvitesPatchTemplateIds  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        bcc_address = d.pop("bcc_address", UNSET)

        message_ids = cast(list[str], d.pop("message_ids", UNSET))

        _template_ids = d.pop("template_ids", UNSET)
        template_ids: AdminReviewInvitesPatchTemplateIds | Unset
        if isinstance(_template_ids, Unset):
            template_ids = UNSET
        else:
            template_ids = AdminReviewInvitesPatchTemplateIds.from_dict(_template_ids)

        admin_review_invites_patch = cls(
            enabled=enabled,
            bcc_address=bcc_address,
            message_ids=message_ids,
            template_ids=template_ids,
        )

        admin_review_invites_patch.additional_properties = d
        return admin_review_invites_patch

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
