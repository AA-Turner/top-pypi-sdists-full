from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_smart_update_run_items_item_kind import SiteSmartUpdateRunItemsItemKind

T = TypeVar("T", bound="SiteSmartUpdateRunItemsItem")


@_attrs_define
class SiteSmartUpdateRunItemsItem:
    """
    Attributes:
        kind (SiteSmartUpdateRunItemsItemKind): `php` = a smart PHP update: the copy ran `to_version` before live
            switched.
        name (str):
        from_version (str): Installed version, or empty when unknown.
        to_version (str): Version updated to, or empty when unknown.
    """

    kind: SiteSmartUpdateRunItemsItemKind
    name: str
    from_version: str
    to_version: str

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        name = self.name

        from_version = self.from_version

        to_version = self.to_version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "kind": kind,
                "name": name,
                "from_version": from_version,
                "to_version": to_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SiteSmartUpdateRunItemsItemKind(d.pop("kind"))

        name = d.pop("name")

        from_version = d.pop("from_version")

        to_version = d.pop("to_version")

        site_smart_update_run_items_item = cls(
            kind=kind,
            name=name,
            from_version=from_version,
            to_version=to_version,
        )

        return site_smart_update_run_items_item
