from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.accelerate_wp_status import AccelerateWpStatus
from ..models.accelerate_wp_tier import AccelerateWpTier

T = TypeVar("T", bound="AccelerateWp")


@_attrs_define
class AccelerateWp:
    """
    Attributes:
        premium_available (bool): Whether Premium may be bought right now. When false, `PUT` with `accelerate_wp_tier:
            premium` answers `409 ACCELERATE_WP_PREMIUM_UNAVAILABLE` and no trial starts. It is false while the premium
            features cannot run on the hosting fleet (W43-38).
        tier (AccelerateWpTier): The AccelerateWP tier. `free` is the absence of the upsell, not a tier of it — the free
            cache layers are separate booleans on `SitePerformance`.
        status (AccelerateWpStatus): Where the premium subscription sits in its lifecycle. Distinct from the tier,
            because a site can be on the premium tier while still in its trial.
        trial_ends_at (datetime.datetime | None): End of the per-site trial while trialing, else null.
        price_minor (int): Monthly price in integer minor units (CLAUDE.md §2.8). A flat integer plus code pair rather
            than a nested `MoneyAmount`, matching the shape the dashboard already consumes (docs/40 §7.3). Converted from
            the USD catalog price into the caller's currency.
        currency (str): ISO-4217 code the price_minor above is expressed in.
        features (list[str]): Stable machine identifiers for the premium features, localized by the client. Never human-
            readable text — that would put untranslatable English in front of every non-English locale (CLAUDE.md §2.7).
    """

    premium_available: bool
    tier: AccelerateWpTier
    status: AccelerateWpStatus
    trial_ends_at: datetime.datetime | None
    price_minor: int
    currency: str
    features: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        premium_available = self.premium_available

        tier = self.tier.value

        status = self.status.value

        trial_ends_at: None | str
        if isinstance(self.trial_ends_at, datetime.datetime):
            trial_ends_at = self.trial_ends_at.isoformat()
        else:
            trial_ends_at = self.trial_ends_at

        price_minor = self.price_minor

        currency = self.currency

        features = self.features

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "premium_available": premium_available,
                "tier": tier,
                "status": status,
                "trial_ends_at": trial_ends_at,
                "price_minor": price_minor,
                "currency": currency,
                "features": features,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        premium_available = d.pop("premium_available")

        tier = AccelerateWpTier(d.pop("tier"))

        status = AccelerateWpStatus(d.pop("status"))

        def _parse_trial_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return trial_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        trial_ends_at = _parse_trial_ends_at(d.pop("trial_ends_at"))

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        features = cast(list[str], d.pop("features"))

        accelerate_wp = cls(
            premium_available=premium_available,
            tier=tier,
            status=status,
            trial_ends_at=trial_ends_at,
            price_minor=price_minor,
            currency=currency,
            features=features,
        )

        accelerate_wp.additional_properties = d
        return accelerate_wp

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
