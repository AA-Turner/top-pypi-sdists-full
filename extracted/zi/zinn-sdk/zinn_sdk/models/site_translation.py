from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_translation_state import SiteTranslationState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_translation_locale import SiteTranslationLocale
    from ..models.site_translation_measure import SiteTranslationMeasure
    from ..models.site_translation_tier import SiteTranslationTier
    from ..models.site_translation_tryout import SiteTranslationTryout


T = TypeVar("T", bound="SiteTranslation")


@_attrs_define
class SiteTranslation:
    """One site's translation state. A site that has not bought this is still a `200`, with `state: disabled` and `tier:
    null` — the screen renders the offer from it.

        Attributes:
            site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            state (SiteTranslationState): ⛔ `paused_standing` is its own state, not a flavour of `disabled` — the remedies
                differ and only one of them is the customer's to act on.
            tier (None | SiteTranslationTier):
            available_tiers (list[SiteTranslationTier]): The ladder, so the screen never hardcodes a price.
            word_count (int): Translatable words measured at the last read.
            document_count (int):
            locales (list[SiteTranslationLocale]):
            tryout (SiteTranslationTryout): The free 2,000-word try-out, one per account. `available` is the cheap reading
                (no plan on this site, not used by this account); the multi-account guard and good standing are asked by
                `startSiteTranslationTryout`.
            last_extracted_at (datetime.datetime | None | Unset): When we last successfully read the site. ⛔ Distinct from
                the attempt cursor the sweep keeps: a failed pass advances that and must not move this, or the screen would
                report a site as freshly read when nothing was read.
            last_error (str | Unset): Why the last pass did nothing, in words the customer can act on.
            measure (None | SiteTranslationMeasure | Unset): The words measured before purchase; `null` until
                `measureSiteTranslation` is called for this site.
    """

    site_id: UUID
    state: SiteTranslationState
    tier: None | SiteTranslationTier
    available_tiers: list[SiteTranslationTier]
    word_count: int
    document_count: int
    locales: list[SiteTranslationLocale]
    tryout: SiteTranslationTryout
    last_extracted_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    measure: None | SiteTranslationMeasure | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_translation_measure import SiteTranslationMeasure  # noqa: PLC0415
        from ..models.site_translation_tier import SiteTranslationTier  # noqa: PLC0415

        site_id = str(self.site_id)

        state = self.state.value

        tier: dict[str, Any] | None
        if isinstance(self.tier, SiteTranslationTier):
            tier = self.tier.to_dict()
        else:
            tier = self.tier

        available_tiers = []
        for available_tiers_item_data in self.available_tiers:
            available_tiers_item = available_tiers_item_data.to_dict()
            available_tiers.append(available_tiers_item)

        word_count = self.word_count

        document_count = self.document_count

        locales = []
        for locales_item_data in self.locales:
            locales_item = locales_item_data.to_dict()
            locales.append(locales_item)

        tryout = self.tryout.to_dict()

        last_extracted_at: None | str | Unset
        if isinstance(self.last_extracted_at, Unset):
            last_extracted_at = UNSET
        elif isinstance(self.last_extracted_at, datetime.datetime):
            last_extracted_at = self.last_extracted_at.isoformat()
        else:
            last_extracted_at = self.last_extracted_at

        last_error = self.last_error

        measure: dict[str, Any] | None | Unset
        if isinstance(self.measure, Unset):
            measure = UNSET
        elif isinstance(self.measure, SiteTranslationMeasure):
            measure = self.measure.to_dict()
        else:
            measure = self.measure

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "state": state,
                "tier": tier,
                "available_tiers": available_tiers,
                "word_count": word_count,
                "document_count": document_count,
                "locales": locales,
                "tryout": tryout,
            }
        )
        if last_extracted_at is not UNSET:
            field_dict["last_extracted_at"] = last_extracted_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if measure is not UNSET:
            field_dict["measure"] = measure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_translation_locale import SiteTranslationLocale  # noqa: PLC0415
        from ..models.site_translation_measure import SiteTranslationMeasure  # noqa: PLC0415
        from ..models.site_translation_tier import SiteTranslationTier  # noqa: PLC0415
        from ..models.site_translation_tryout import SiteTranslationTryout  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        state = SiteTranslationState(d.pop("state"))

        def _parse_tier(data: object) -> None | SiteTranslationTier:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                tier_type_1 = SiteTranslationTier.from_dict(data)

                return tier_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteTranslationTier, data)

        tier = _parse_tier(d.pop("tier"))

        available_tiers = []
        _available_tiers = d.pop("available_tiers")
        for available_tiers_item_data in _available_tiers:
            available_tiers_item = SiteTranslationTier.from_dict(available_tiers_item_data)

            available_tiers.append(available_tiers_item)

        word_count = d.pop("word_count")

        document_count = d.pop("document_count")

        locales = []
        _locales = d.pop("locales")
        for locales_item_data in _locales:
            locales_item = SiteTranslationLocale.from_dict(locales_item_data)

            locales.append(locales_item)

        tryout = SiteTranslationTryout.from_dict(d.pop("tryout"))

        def _parse_last_extracted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_extracted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_extracted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_extracted_at = _parse_last_extracted_at(d.pop("last_extracted_at", UNSET))

        last_error = d.pop("last_error", UNSET)

        def _parse_measure(data: object) -> None | SiteTranslationMeasure | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                measure_type_1 = SiteTranslationMeasure.from_dict(data)

                return measure_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteTranslationMeasure | Unset, data)

        measure = _parse_measure(d.pop("measure", UNSET))

        site_translation = cls(
            site_id=site_id,
            state=state,
            tier=tier,
            available_tiers=available_tiers,
            word_count=word_count,
            document_count=document_count,
            locales=locales,
            tryout=tryout,
            last_extracted_at=last_extracted_at,
            last_error=last_error,
            measure=measure,
        )

        return site_translation
