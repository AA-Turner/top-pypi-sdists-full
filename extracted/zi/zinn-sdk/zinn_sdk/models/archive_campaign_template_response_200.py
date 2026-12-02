from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ArchiveCampaignTemplateResponse200")


@_attrs_define
class ArchiveCampaignTemplateResponse200:
    """
    Attributes:
        archived (bool):
        sources_retired (int):
    """

    archived: bool
    sources_retired: int

    def to_dict(self) -> dict[str, Any]:
        archived = self.archived

        sources_retired = self.sources_retired

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "archived": archived,
                "sources_retired": sources_retired,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        archived = d.pop("archived")

        sources_retired = d.pop("sources_retired")

        archive_campaign_template_response_200 = cls(
            archived=archived,
            sources_retired=sources_retired,
        )

        return archive_campaign_template_response_200
