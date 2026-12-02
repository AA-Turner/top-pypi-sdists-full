from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.kb_entry_map_list_data_item_locales import KbEntryMapListDataItemLocales


T = TypeVar("T", bound="KbEntryMapListDataItem")


@_attrs_define
class KbEntryMapListDataItem:
    """
    Attributes:
        slug (str): The ENGLISH slug, which is the article's identity in every other public payload — join on this, no
            second lookup needed. Example: my-site-is-slow.
        locales (KbEntryMapListDataItemLocales): `locale -> {title, summary}`. Every locale we serve is present, filled
            with the English where there is no up-to-date translation, so a caller never writes the fallback a second time.
            `body` is deliberately absent — see the endpoint description. Example: {'en': {'title': 'My site is slow',
            'summary': 'What to check first.'}, 'de': {'title': 'Meine Website ist langsam', 'summary': 'Was zuerst zu
            prüfen ist.'}}.
    """

    slug: str
    locales: KbEntryMapListDataItemLocales
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        locales = self.locales.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "locales": locales,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.kb_entry_map_list_data_item_locales import KbEntryMapListDataItemLocales  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        locales = KbEntryMapListDataItemLocales.from_dict(d.pop("locales"))

        kb_entry_map_list_data_item = cls(
            slug=slug,
            locales=locales,
        )

        kb_entry_map_list_data_item.additional_properties = d
        return kb_entry_map_list_data_item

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
