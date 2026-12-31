from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.campaign_sheet_columns_item import CampaignSheetColumnsItem
    from ..models.campaign_sheet_rows_item import CampaignSheetRowsItem
    from ..models.campaign_sheet_tabs_item import CampaignSheetTabsItem
    from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping


T = TypeVar("T", bound="CampaignSheet")


@_attrs_define
class CampaignSheet:
    """
    Attributes:
        sheet_id (str):
        title (str):
        tab_id (int):
        tabs (list[CampaignSheetTabsItem]):
        columns (list[CampaignSheetColumnsItem]):
        mapping (CampaignSiteSourceMapping): Which table and columns of the site hold the people. `id` and either
            `email` or `json` are required; `json_*` name keys inside the JSON column; `eav` joins a key/value table
            (Gravity Forms). Every identifier is checked against the site's real schema.
        rows (list[CampaignSheetRowsItem]):
    """

    sheet_id: str
    title: str
    tab_id: int
    tabs: list[CampaignSheetTabsItem]
    columns: list[CampaignSheetColumnsItem]
    mapping: CampaignSiteSourceMapping
    rows: list[CampaignSheetRowsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sheet_id = self.sheet_id

        title = self.title

        tab_id = self.tab_id

        tabs = []
        for tabs_item_data in self.tabs:
            tabs_item = tabs_item_data.to_dict()
            tabs.append(tabs_item)

        columns = []
        for columns_item_data in self.columns:
            columns_item = columns_item_data.to_dict()
            columns.append(columns_item)

        mapping = self.mapping.to_dict()

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sheet_id": sheet_id,
                "title": title,
                "tab_id": tab_id,
                "tabs": tabs,
                "columns": columns,
                "mapping": mapping,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_sheet_columns_item import CampaignSheetColumnsItem  # noqa: PLC0415
        from ..models.campaign_sheet_rows_item import CampaignSheetRowsItem  # noqa: PLC0415
        from ..models.campaign_sheet_tabs_item import CampaignSheetTabsItem  # noqa: PLC0415
        from ..models.campaign_site_source_mapping import CampaignSiteSourceMapping  # noqa: PLC0415

        d = dict(src_dict)
        sheet_id = d.pop("sheet_id")

        title = d.pop("title")

        tab_id = d.pop("tab_id")

        tabs = []
        _tabs = d.pop("tabs")
        for tabs_item_data in _tabs:
            tabs_item = CampaignSheetTabsItem.from_dict(tabs_item_data)

            tabs.append(tabs_item)

        columns = []
        _columns = d.pop("columns")
        for columns_item_data in _columns:
            columns_item = CampaignSheetColumnsItem.from_dict(columns_item_data)

            columns.append(columns_item)

        mapping = CampaignSiteSourceMapping.from_dict(d.pop("mapping"))

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = CampaignSheetRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        campaign_sheet = cls(
            sheet_id=sheet_id,
            title=title,
            tab_id=tab_id,
            tabs=tabs,
            columns=columns,
            mapping=mapping,
            rows=rows,
        )

        campaign_sheet.additional_properties = d
        return campaign_sheet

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
