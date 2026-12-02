from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.pbs_kit_summary_tier import PbsKitSummaryTier
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.pbs_kit_summary_fonts import PbsKitSummaryFonts
    from ..models.pbs_kit_summary_pages_item import PbsKitSummaryPagesItem
    from ..models.pbs_kit_summary_palette import PbsKitSummaryPalette
    from ..models.pbs_kit_summary_preview import PbsKitSummaryPreview


T = TypeVar("T", bound="PbsKitSummary")


@_attrs_define
class PbsKitSummary:
    """
    Attributes:
        slug (str):
        name (str):
        niche (str):
        category (str):
        tier (PbsKitSummaryTier):
        locked (bool): A Pro kit this caller cannot import.
        pages (list[PbsKitSummaryPagesItem]):
        description (str | Unset):
        palette (PbsKitSummaryPalette | Unset):
        fonts (PbsKitSummaryFonts | Unset):
        preview (PbsKitSummaryPreview | Unset):
        version (int | Unset):
    """

    slug: str
    name: str
    niche: str
    category: str
    tier: PbsKitSummaryTier
    locked: bool
    pages: list[PbsKitSummaryPagesItem]
    description: str | Unset = UNSET
    palette: PbsKitSummaryPalette | Unset = UNSET
    fonts: PbsKitSummaryFonts | Unset = UNSET
    preview: PbsKitSummaryPreview | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        name = self.name

        niche = self.niche

        category = self.category

        tier = self.tier.value

        locked = self.locked

        pages = []
        for pages_item_data in self.pages:
            pages_item = pages_item_data.to_dict()
            pages.append(pages_item)

        description = self.description

        palette: dict[str, Any] | Unset = UNSET
        if not isinstance(self.palette, Unset):
            palette = self.palette.to_dict()

        fonts: dict[str, Any] | Unset = UNSET
        if not isinstance(self.fonts, Unset):
            fonts = self.fonts.to_dict()

        preview: dict[str, Any] | Unset = UNSET
        if not isinstance(self.preview, Unset):
            preview = self.preview.to_dict()

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "name": name,
                "niche": niche,
                "category": category,
                "tier": tier,
                "locked": locked,
                "pages": pages,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if palette is not UNSET:
            field_dict["palette"] = palette
        if fonts is not UNSET:
            field_dict["fonts"] = fonts
        if preview is not UNSET:
            field_dict["preview"] = preview
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbs_kit_summary_fonts import PbsKitSummaryFonts  # noqa: PLC0415
        from ..models.pbs_kit_summary_pages_item import PbsKitSummaryPagesItem  # noqa: PLC0415
        from ..models.pbs_kit_summary_palette import PbsKitSummaryPalette  # noqa: PLC0415
        from ..models.pbs_kit_summary_preview import PbsKitSummaryPreview  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        niche = d.pop("niche")

        category = d.pop("category")

        tier = PbsKitSummaryTier(d.pop("tier"))

        locked = d.pop("locked")

        pages = []
        _pages = d.pop("pages")
        for pages_item_data in _pages:
            pages_item = PbsKitSummaryPagesItem.from_dict(pages_item_data)

            pages.append(pages_item)

        description = d.pop("description", UNSET)

        _palette = d.pop("palette", UNSET)
        palette: PbsKitSummaryPalette | Unset
        if isinstance(_palette, Unset):
            palette = UNSET
        else:
            palette = PbsKitSummaryPalette.from_dict(_palette)

        _fonts = d.pop("fonts", UNSET)
        fonts: PbsKitSummaryFonts | Unset
        if isinstance(_fonts, Unset):
            fonts = UNSET
        else:
            fonts = PbsKitSummaryFonts.from_dict(_fonts)

        _preview = d.pop("preview", UNSET)
        preview: PbsKitSummaryPreview | Unset
        if isinstance(_preview, Unset):
            preview = UNSET
        else:
            preview = PbsKitSummaryPreview.from_dict(_preview)

        version = d.pop("version", UNSET)

        pbs_kit_summary = cls(
            slug=slug,
            name=name,
            niche=niche,
            category=category,
            tier=tier,
            locked=locked,
            pages=pages,
            description=description,
            palette=palette,
            fonts=fonts,
            preview=preview,
            version=version,
        )

        pbs_kit_summary.additional_properties = d
        return pbs_kit_summary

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
