from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_review_invites_locales import AdminReviewInvitesLocales
    from ..models.admin_review_invites_stats import AdminReviewInvitesStats
    from ..models.admin_review_invites_template_ids import AdminReviewInvitesTemplateIds


T = TypeVar("T", bound="AdminReviewInvites")


@_attrs_define
class AdminReviewInvites:
    """
    Attributes:
        enabled (bool):
        bcc_address (str): The Trustpilot AFS address; empty when unset.
        live (bool): Switched on AND an address set — mails are being blind-copied.
        message_ids (list[str]):
        allowed_message_ids (list[str]):
        template_ids (AdminReviewInvitesTemplateIds):
        locales (AdminReviewInvitesLocales): Our locale to the Trustpilot invitation locale the snippet names.
        updated_by (str):
        stats (AdminReviewInvitesStats):
    """

    enabled: bool
    bcc_address: str
    live: bool
    message_ids: list[str]
    allowed_message_ids: list[str]
    template_ids: AdminReviewInvitesTemplateIds
    locales: AdminReviewInvitesLocales
    updated_by: str
    stats: AdminReviewInvitesStats
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        bcc_address = self.bcc_address

        live = self.live

        message_ids = self.message_ids

        allowed_message_ids = self.allowed_message_ids

        template_ids = self.template_ids.to_dict()

        locales = self.locales.to_dict()

        updated_by = self.updated_by

        stats = self.stats.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "bcc_address": bcc_address,
                "live": live,
                "message_ids": message_ids,
                "allowed_message_ids": allowed_message_ids,
                "template_ids": template_ids,
                "locales": locales,
                "updated_by": updated_by,
                "stats": stats,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_review_invites_locales import AdminReviewInvitesLocales  # noqa: PLC0415
        from ..models.admin_review_invites_stats import AdminReviewInvitesStats  # noqa: PLC0415
        from ..models.admin_review_invites_template_ids import AdminReviewInvitesTemplateIds  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        bcc_address = d.pop("bcc_address")

        live = d.pop("live")

        message_ids = cast(list[str], d.pop("message_ids"))

        allowed_message_ids = cast(list[str], d.pop("allowed_message_ids"))

        template_ids = AdminReviewInvitesTemplateIds.from_dict(d.pop("template_ids"))

        locales = AdminReviewInvitesLocales.from_dict(d.pop("locales"))

        updated_by = d.pop("updated_by")

        stats = AdminReviewInvitesStats.from_dict(d.pop("stats"))

        admin_review_invites = cls(
            enabled=enabled,
            bcc_address=bcc_address,
            live=live,
            message_ids=message_ids,
            allowed_message_ids=allowed_message_ids,
            template_ids=template_ids,
            locales=locales,
            updated_by=updated_by,
            stats=stats,
        )

        admin_review_invites.additional_properties = d
        return admin_review_invites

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
