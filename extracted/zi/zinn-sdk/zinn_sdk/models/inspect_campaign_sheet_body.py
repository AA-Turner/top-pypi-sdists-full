from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping


T = TypeVar("T", bound="InspectCampaignSheetBody")


@_attrs_define
class InspectCampaignSheetBody:
    """
    Attributes:
        sheet_url (str):
        tab_id (int | Unset):
        mapping (CampaignSiteSourceMapping | Unset): Which table and columns of the site hold the people. `id` and
            either `email` or `json` are required; `json_*` name keys inside the JSON column; `eav` joins a key/value table
            (Gravity Forms). Every identifier is checked against the site's real schema.
    """

    sheet_url: str
    tab_id: int | Unset = UNSET
    mapping: CampaignSiteSourceMapping | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sheet_url = self.sheet_url

        tab_id = self.tab_id

        mapping: dict[str, Any] | Unset = UNSET
        if not isinstance(self.mapping, Unset):
            mapping = self.mapping.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sheet_url": sheet_url,
            }
        )
        if tab_id is not UNSET:
            field_dict["tab_id"] = tab_id
        if mapping is not UNSET:
            field_dict["mapping"] = mapping

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping  # noqa: PLC0415

        d = dict(src_dict)
        sheet_url = d.pop("sheet_url")

        tab_id = d.pop("tab_id", UNSET)

        _mapping = d.pop("mapping", UNSET)
        mapping: CampaignSiteSourceMapping | Unset
        if isinstance(_mapping, Unset):
            mapping = UNSET
        else:
            mapping = CampaignSiteSourceMapping.from_dict(_mapping)

        inspect_campaign_sheet_body = cls(
            sheet_url=sheet_url,
            tab_id=tab_id,
            mapping=mapping,
        )

        inspect_campaign_sheet_body.additional_properties = d
        return inspect_campaign_sheet_body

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
