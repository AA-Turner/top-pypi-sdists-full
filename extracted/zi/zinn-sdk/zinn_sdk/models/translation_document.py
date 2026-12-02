from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.coverage_counts import CoverageCounts


T = TypeVar("T", bound="TranslationDocument")


@_attrs_define
class TranslationDocument:
    """One translatable document, rolled up across every locale it has rows in.

    Attributes:
        object_ref (str):  Example: page:pricing.
        strings (int): Source strings the document has, in any surface.
        locales (int):
        locales_complete (int): Locales in which every one of the document's strings is `up_to_date`.
        locales_served (int): Locales the site would actually serve this document in. Reported BESIDE
            `locales_complete`, never instead of it — they differ exactly where the defect lives.
        counts (CoverageCounts): A tally of locales by translation status for one (surface, locale) group. Every status
            of `TranslationStatus` appears, always — the engine derives this from `StatusCounts.as_payload()` rather than
            enumerating keys per call site.
    """

    object_ref: str
    strings: int
    locales: int
    locales_complete: int
    locales_served: int
    counts: CoverageCounts
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        object_ref = self.object_ref

        strings = self.strings

        locales = self.locales

        locales_complete = self.locales_complete

        locales_served = self.locales_served

        counts = self.counts.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "object_ref": object_ref,
                "strings": strings,
                "locales": locales,
                "locales_complete": locales_complete,
                "locales_served": locales_served,
                "counts": counts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.coverage_counts import CoverageCounts  # noqa: PLC0415

        d = dict(src_dict)
        object_ref = d.pop("object_ref")

        strings = d.pop("strings")

        locales = d.pop("locales")

        locales_complete = d.pop("locales_complete")

        locales_served = d.pop("locales_served")

        counts = CoverageCounts.from_dict(d.pop("counts"))

        translation_document = cls(
            object_ref=object_ref,
            strings=strings,
            locales=locales,
            locales_complete=locales_complete,
            locales_served=locales_served,
            counts=counts,
        )

        translation_document.additional_properties = d
        return translation_document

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
