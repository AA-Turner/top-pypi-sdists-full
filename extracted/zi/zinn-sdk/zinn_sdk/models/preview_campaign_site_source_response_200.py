from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping
    from ..models.preview_campaign_site_source_response_200_rows_item import (
        PreviewCampaignSiteSourceResponse200RowsItem,
    )


T = TypeVar("T", bound="PreviewCampaignSiteSourceResponse200")


@_attrs_define
class PreviewCampaignSiteSourceResponse200:
    """
    Attributes:
        rows (list[PreviewCampaignSiteSourceResponse200RowsItem]):
        json_keys (list[str]):
        mapping (CampaignSiteSourceMapping): Which table and columns of the site hold the people. `id` and either
            `email` or `json` are required; `json_*` name keys inside the JSON column; `eav` joins a key/value table
            (Gravity Forms). Every identifier is checked against the site's real schema.
    """

    rows: list[PreviewCampaignSiteSourceResponse200RowsItem]
    json_keys: list[str]
    mapping: CampaignSiteSourceMapping
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        json_keys = self.json_keys

        mapping = self.mapping.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rows": rows,
                "json_keys": json_keys,
                "mapping": mapping,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping  # noqa: PLC0415
        from ..models.preview_campaign_site_source_response_200_rows_item import (
            PreviewCampaignSiteSourceResponse200RowsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = PreviewCampaignSiteSourceResponse200RowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        json_keys = cast(list[str], d.pop("json_keys"))

        mapping = CampaignSiteSourceMapping.from_dict(d.pop("mapping"))

        preview_campaign_site_source_response_200 = cls(
            rows=rows,
            json_keys=json_keys,
            mapping=mapping,
        )

        preview_campaign_site_source_response_200.additional_properties = d
        return preview_campaign_site_source_response_200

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
