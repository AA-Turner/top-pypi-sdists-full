from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_translation_measure_status import SiteTranslationMeasureStatus

T = TypeVar("T", bound="SiteTranslationMeasure")


@_attrs_define
class SiteTranslationMeasure:
    """One pre-purchase measurement of a site's translatable words. `unreadable` means no CMS connection we can read;
    `too_large` means more pages than one translation pass covers; `failed` means the CMS refused the read.

        Attributes:
            status (SiteTranslationMeasureStatus):
            words (int):
            documents (int):
            measured_at (datetime.datetime | None):
            fits_tier (None | str): The smallest tier whose allowance covers `words`; `null` when not `ready` or when the
                site is larger than every tier (never softened into the dearest one).
    """

    status: SiteTranslationMeasureStatus
    words: int
    documents: int
    measured_at: datetime.datetime | None
    fits_tier: None | str

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        words = self.words

        documents = self.documents

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        fits_tier: None | str
        fits_tier = self.fits_tier

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "status": status,
                "words": words,
                "documents": documents,
                "measured_at": measured_at,
                "fits_tier": fits_tier,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = SiteTranslationMeasureStatus(d.pop("status"))

        words = d.pop("words")

        documents = d.pop("documents")

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        def _parse_fits_tier(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        fits_tier = _parse_fits_tier(d.pop("fits_tier"))

        site_translation_measure = cls(
            status=status,
            words=words,
            documents=documents,
            measured_at=measured_at,
            fits_tier=fits_tier,
        )

        return site_translation_measure
