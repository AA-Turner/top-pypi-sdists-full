from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_panel_session_create_tool import SitePanelSessionCreateTool

T = TypeVar("T", bound="SitePanelSessionCreate")


@_attrs_define
class SitePanelSessionCreate:
    """Which of the site's three per-site tools to open.

    Attributes:
        tool (SitePanelSessionCreateTool): `phpmyadmin` opens the site's own database; `filemanager` opens the site's
            own home directory; `web_ide` opens VS Code in the browser against the site's files. A closed set on purpose —
            the value selects a driver method, and an open one would be a way to reach arbitrary driver attributes.
    """

    tool: SitePanelSessionCreateTool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tool = self.tool.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tool": tool,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tool = SitePanelSessionCreateTool(d.pop("tool"))

        site_panel_session_create = cls(
            tool=tool,
        )

        site_panel_session_create.additional_properties = d
        return site_panel_session_create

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
