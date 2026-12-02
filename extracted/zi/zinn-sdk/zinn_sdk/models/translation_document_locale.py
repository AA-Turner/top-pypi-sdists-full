from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.coverage_counts import CoverageCounts


T = TypeVar("T", bound="TranslationDocumentLocale")


@_attrs_define
class TranslationDocumentLocale:
    """One document in one locale.

    Attributes:
        locale (str):  Example: de.
        counts (CoverageCounts): A tally of locales by translation status for one (surface, locale) group. Every status
            of `TranslationStatus` appears, always — the engine derives this from `StatusCounts.as_payload()` rather than
            enumerating keys per call site.
        complete (bool): Every string of this document is `up_to_date` in this locale.
        served (bool): The site would serve this document in this locale. `complete: true, served: false` is the exact
            shape this whole endpoint exists to surface.
        surfaces (list[str]):
    """

    locale: str
    counts: CoverageCounts
    complete: bool
    served: bool
    surfaces: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        counts = self.counts.to_dict()

        complete = self.complete

        served = self.served

        surfaces = self.surfaces

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locale": locale,
                "counts": counts,
                "complete": complete,
                "served": served,
                "surfaces": surfaces,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.coverage_counts import CoverageCounts  # noqa: PLC0415

        d = dict(src_dict)
        locale = d.pop("locale")

        counts = CoverageCounts.from_dict(d.pop("counts"))

        complete = d.pop("complete")

        served = d.pop("served")

        surfaces = cast(list[str], d.pop("surfaces"))

        translation_document_locale = cls(
            locale=locale,
            counts=counts,
            complete=complete,
            served=served,
            surfaces=surfaces,
        )

        translation_document_locale.additional_properties = d
        return translation_document_locale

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
