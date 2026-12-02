from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.content_campaign_targets_kind import ContentCampaignTargetsKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContentCampaignTargets")


@_attrs_define
class ContentCampaignTargets:
    """
    Attributes:
        kind (ContentCampaignTargetsKind):
        site_ids (list[str]):
        domains (list[str]): The sites that will receive posts, for the confirm step.
        skipped_not_publishable (int): In the group or the id list, but not in a state that can receive a post. Always
            present, including at zero: *"12 sites"* and *"12 of your 40"* need different actions from the customer, and a
            field that appeared only when non-zero would make those two render identically.
        group_id (None | str | Unset):
    """

    kind: ContentCampaignTargetsKind
    site_ids: list[str]
    domains: list[str]
    skipped_not_publishable: int
    group_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        site_ids = self.site_ids

        domains = self.domains

        skipped_not_publishable = self.skipped_not_publishable

        group_id: None | str | Unset
        if isinstance(self.group_id, Unset):
            group_id = UNSET
        else:
            group_id = self.group_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "site_ids": site_ids,
                "domains": domains,
                "skipped_not_publishable": skipped_not_publishable,
            }
        )
        if group_id is not UNSET:
            field_dict["group_id"] = group_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = ContentCampaignTargetsKind(d.pop("kind"))

        site_ids = cast(list[str], d.pop("site_ids"))

        domains = cast(list[str], d.pop("domains"))

        skipped_not_publishable = d.pop("skipped_not_publishable")

        def _parse_group_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        group_id = _parse_group_id(d.pop("group_id", UNSET))

        content_campaign_targets = cls(
            kind=kind,
            site_ids=site_ids,
            domains=domains,
            skipped_not_publishable=skipped_not_publishable,
            group_id=group_id,
        )

        content_campaign_targets.additional_properties = d
        return content_campaign_targets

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
