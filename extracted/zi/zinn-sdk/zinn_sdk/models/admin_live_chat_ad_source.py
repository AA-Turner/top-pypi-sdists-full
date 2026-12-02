from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_live_chat_ad_source_click_id_kind import AdminLiveChatAdSourceClickIdKind

T = TypeVar("T", bound="AdminLiveChatAdSource")


@_attrs_define
class AdminLiveChatAdSource:
    """Where the visitor came from, derived once (`tenancy.attribution.derive_channel`): a utm source wins; a
    Google/Microsoft/Meta/TikTok click id alone means that network's paid traffic; else the referring host; empty
    strings when nothing was captured.

        Attributes:
            source (str):
            medium (str):
            campaign (str):
            click_id (str):
            click_id_kind (AdminLiveChatAdSourceClickIdKind):
    """

    source: str
    medium: str
    campaign: str
    click_id: str
    click_id_kind: AdminLiveChatAdSourceClickIdKind
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source

        medium = self.medium

        campaign = self.campaign

        click_id = self.click_id

        click_id_kind = self.click_id_kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "medium": medium,
                "campaign": campaign,
                "click_id": click_id,
                "click_id_kind": click_id_kind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = d.pop("source")

        medium = d.pop("medium")

        campaign = d.pop("campaign")

        click_id = d.pop("click_id")

        click_id_kind = AdminLiveChatAdSourceClickIdKind(d.pop("click_id_kind"))

        admin_live_chat_ad_source = cls(
            source=source,
            medium=medium,
            campaign=campaign,
            click_id=click_id,
            click_id_kind=click_id_kind,
        )

        admin_live_chat_ad_source.additional_properties = d
        return admin_live_chat_ad_source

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
