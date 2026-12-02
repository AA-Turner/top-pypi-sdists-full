from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.conversions_report_products_item_kind import ConversionsReportProductsItemKind

T = TypeVar("T", bound="ConversionsReportProductsItem")


@_attrs_define
class ConversionsReportProductsItem:
    """
    Attributes:
        slug (str):
        title (str):
        kind (ConversionsReportProductsItemKind):
        external_id (int):
        active (bool):
        last_synced_at (datetime.datetime | None):
        last_error (str):
    """

    slug: str
    title: str
    kind: ConversionsReportProductsItemKind
    external_id: int
    active: bool
    last_synced_at: datetime.datetime | None
    last_error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        title = self.title

        kind = self.kind.value

        external_id = self.external_id

        active = self.active

        last_synced_at: None | str
        if isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "title": title,
                "kind": kind,
                "external_id": external_id,
                "active": active,
                "last_synced_at": last_synced_at,
                "last_error": last_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        title = d.pop("title")

        kind = ConversionsReportProductsItemKind(d.pop("kind"))

        external_id = d.pop("external_id")

        active = d.pop("active")

        def _parse_last_synced_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at"))

        last_error = d.pop("last_error")

        conversions_report_products_item = cls(
            slug=slug,
            title=title,
            kind=kind,
            external_id=external_id,
            active=active,
            last_synced_at=last_synced_at,
            last_error=last_error,
        )

        conversions_report_products_item.additional_properties = d
        return conversions_report_products_item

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
