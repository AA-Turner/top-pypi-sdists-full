from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_segment_fields_scope import CampaignSegmentFieldsScope

if TYPE_CHECKING:
    from ..models.campaign_segment_field import CampaignSegmentField
    from ..models.campaign_segment_fields_choices import CampaignSegmentFieldsChoices


T = TypeVar("T", bound="CampaignSegmentFields")


@_attrs_define
class CampaignSegmentFields:
    """
    Attributes:
        fields (list[CampaignSegmentField]):
        choices (CampaignSegmentFieldsChoices): Live value lists, restricted to your own population.
        merge_tags (list[str]): The magic tags a template may use. Every one resolves to a STRING for every recipient —
            never null, never absent, so no message can begin "Hi ,".
        scope (CampaignSegmentFieldsScope):
        org_id (UUID):
    """

    fields: list[CampaignSegmentField]
    choices: CampaignSegmentFieldsChoices
    merge_tags: list[str]
    scope: CampaignSegmentFieldsScope
    org_id: UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fields = []
        for fields_item_data in self.fields:
            fields_item = fields_item_data.to_dict()
            fields.append(fields_item)

        choices = self.choices.to_dict()

        merge_tags = self.merge_tags

        scope = self.scope.value

        org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fields": fields,
                "choices": choices,
                "merge_tags": merge_tags,
                "scope": scope,
                "org_id": org_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_segment_field import CampaignSegmentField  # noqa: PLC0415
        from ..models.campaign_segment_fields_choices import CampaignSegmentFieldsChoices  # noqa: PLC0415

        d = dict(src_dict)
        fields = []
        _fields = d.pop("fields")
        for fields_item_data in _fields:
            fields_item = CampaignSegmentField.from_dict(fields_item_data)

            fields.append(fields_item)

        choices = CampaignSegmentFieldsChoices.from_dict(d.pop("choices"))

        merge_tags = cast(list[str], d.pop("merge_tags"))

        scope = CampaignSegmentFieldsScope(d.pop("scope"))

        org_id = UUID(d.pop("org_id"))

        campaign_segment_fields = cls(
            fields=fields,
            choices=choices,
            merge_tags=merge_tags,
            scope=scope,
            org_id=org_id,
        )

        campaign_segment_fields.additional_properties = d
        return campaign_segment_fields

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
