from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_surge_boost_prices_usd_cents import SiteSurgeBoostPricesUsdCents
    from ..models.surge_episode import SurgeEpisode


T = TypeVar("T", bound="SiteSurgeBoost")


@_attrs_define
class SiteSurgeBoost:
    """Surge autoboost for one website (P7-260).

    Attributes:
        offered (bool):
        enabled (bool):
        level (int):
        monthly_cap_usd_cents (int):
        default_cap_usd_cents (int):
        max_cap_usd_cents (int):
        prices_usd_cents (SiteSurgeBoostPricesUsdCents): Price of one boosted day per level ("1" to "3"), USD cents. A
            level with no active catalogue row is absent and is never boosted.
        month_spend_usd_cents (int):
        live_level (int): The level boosting the website now; 0 when none.
        episodes (list[SurgeEpisode]):
    """

    offered: bool
    enabled: bool
    level: int
    monthly_cap_usd_cents: int
    default_cap_usd_cents: int
    max_cap_usd_cents: int
    prices_usd_cents: SiteSurgeBoostPricesUsdCents
    month_spend_usd_cents: int
    live_level: int
    episodes: list[SurgeEpisode]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offered = self.offered

        enabled = self.enabled

        level = self.level

        monthly_cap_usd_cents = self.monthly_cap_usd_cents

        default_cap_usd_cents = self.default_cap_usd_cents

        max_cap_usd_cents = self.max_cap_usd_cents

        prices_usd_cents = self.prices_usd_cents.to_dict()

        month_spend_usd_cents = self.month_spend_usd_cents

        live_level = self.live_level

        episodes = []
        for episodes_item_data in self.episodes:
            episodes_item = episodes_item_data.to_dict()
            episodes.append(episodes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offered": offered,
                "enabled": enabled,
                "level": level,
                "monthly_cap_usd_cents": monthly_cap_usd_cents,
                "default_cap_usd_cents": default_cap_usd_cents,
                "max_cap_usd_cents": max_cap_usd_cents,
                "prices_usd_cents": prices_usd_cents,
                "month_spend_usd_cents": month_spend_usd_cents,
                "live_level": live_level,
                "episodes": episodes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_surge_boost_prices_usd_cents import SiteSurgeBoostPricesUsdCents  # noqa: PLC0415
        from ..models.surge_episode import SurgeEpisode  # noqa: PLC0415

        d = dict(src_dict)
        offered = d.pop("offered")

        enabled = d.pop("enabled")

        level = d.pop("level")

        monthly_cap_usd_cents = d.pop("monthly_cap_usd_cents")

        default_cap_usd_cents = d.pop("default_cap_usd_cents")

        max_cap_usd_cents = d.pop("max_cap_usd_cents")

        prices_usd_cents = SiteSurgeBoostPricesUsdCents.from_dict(d.pop("prices_usd_cents"))

        month_spend_usd_cents = d.pop("month_spend_usd_cents")

        live_level = d.pop("live_level")

        episodes = []
        _episodes = d.pop("episodes")
        for episodes_item_data in _episodes:
            episodes_item = SurgeEpisode.from_dict(episodes_item_data)

            episodes.append(episodes_item)

        site_surge_boost = cls(
            offered=offered,
            enabled=enabled,
            level=level,
            monthly_cap_usd_cents=monthly_cap_usd_cents,
            default_cap_usd_cents=default_cap_usd_cents,
            max_cap_usd_cents=max_cap_usd_cents,
            prices_usd_cents=prices_usd_cents,
            month_spend_usd_cents=month_spend_usd_cents,
            live_level=live_level,
            episodes=episodes,
        )

        site_surge_boost.additional_properties = d
        return site_surge_boost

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
