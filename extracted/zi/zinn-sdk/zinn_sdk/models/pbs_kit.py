from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.pbs_kit_format import PbsKitFormat
from ..models.pbs_kit_tier import PbsKitTier
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.pbs_kit_pages_item import PbsKitPagesItem


T = TypeVar("T", bound="PbsKit")


@_attrs_define
class PbsKit:
    """A `pbs-kit/1` document (docs/plugins-overhaul/pbs-cloud-library.md §3).

    Attributes:
        format_ (PbsKitFormat):
        slug (str):
        name (str):
        tier (PbsKitTier):
        pages (list[PbsKitPagesItem]):
        locale (str | Unset):
    """

    format_: PbsKitFormat
    slug: str
    name: str
    tier: PbsKitTier
    pages: list[PbsKitPagesItem]
    locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        format_ = self.format_.value

        slug = self.slug

        name = self.name

        tier = self.tier.value

        pages = []
        for pages_item_data in self.pages:
            pages_item = pages_item_data.to_dict()
            pages.append(pages_item)

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "format": format_,
                "slug": slug,
                "name": name,
                "tier": tier,
                "pages": pages,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbs_kit_pages_item import PbsKitPagesItem  # noqa: PLC0415

        d = dict(src_dict)
        format_ = PbsKitFormat(d.pop("format"))

        slug = d.pop("slug")

        name = d.pop("name")

        tier = PbsKitTier(d.pop("tier"))

        pages = []
        _pages = d.pop("pages")
        for pages_item_data in _pages:
            pages_item = PbsKitPagesItem.from_dict(pages_item_data)

            pages.append(pages_item)

        locale = d.pop("locale", UNSET)

        pbs_kit = cls(
            format_=format_,
            slug=slug,
            name=name,
            tier=tier,
            pages=pages,
            locale=locale,
        )

        pbs_kit.additional_properties = d
        return pbs_kit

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
