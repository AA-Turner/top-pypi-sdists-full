from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.local_rankings_overview_allowances_fastest_frequency_type_1 import (
    LocalRankingsOverviewAllowancesFastestFrequencyType1,
)
from ..models.local_rankings_overview_allowances_fastest_frequency_type_2_type_1 import (
    LocalRankingsOverviewAllowancesFastestFrequencyType2Type1,
)
from ..models.local_rankings_overview_allowances_fastest_frequency_type_3_type_1 import (
    LocalRankingsOverviewAllowancesFastestFrequencyType3Type1,
)

if TYPE_CHECKING:
    from ..models.local_allowance import LocalAllowance


T = TypeVar("T", bound="LocalRankingsOverviewAllowances")


@_attrs_define
class LocalRankingsOverviewAllowances:
    """
    Attributes:
        businesses (LocalAllowance):
        places_per_business (LocalAllowance):
        keywords (LocalAllowance):
        checks (LocalAllowance):
        fastest_frequency (LocalRankingsOverviewAllowancesFastestFrequencyType1 |
            LocalRankingsOverviewAllowancesFastestFrequencyType2Type1 |
            LocalRankingsOverviewAllowancesFastestFrequencyType3Type1 | None):
    """

    businesses: LocalAllowance
    places_per_business: LocalAllowance
    keywords: LocalAllowance
    checks: LocalAllowance
    fastest_frequency: (
        LocalRankingsOverviewAllowancesFastestFrequencyType1
        | LocalRankingsOverviewAllowancesFastestFrequencyType2Type1
        | LocalRankingsOverviewAllowancesFastestFrequencyType3Type1
        | None
    )
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        businesses = self.businesses.to_dict()

        places_per_business = self.places_per_business.to_dict()

        keywords = self.keywords.to_dict()

        checks = self.checks.to_dict()

        fastest_frequency: None | str
        if isinstance(self.fastest_frequency, LocalRankingsOverviewAllowancesFastestFrequencyType1):
            fastest_frequency = self.fastest_frequency.value
        elif isinstance(self.fastest_frequency, LocalRankingsOverviewAllowancesFastestFrequencyType2Type1):
            fastest_frequency = self.fastest_frequency.value
        elif isinstance(self.fastest_frequency, LocalRankingsOverviewAllowancesFastestFrequencyType3Type1):
            fastest_frequency = self.fastest_frequency.value
        else:
            fastest_frequency = self.fastest_frequency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "businesses": businesses,
                "places_per_business": places_per_business,
                "keywords": keywords,
                "checks": checks,
                "fastest_frequency": fastest_frequency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.local_allowance import LocalAllowance  # noqa: PLC0415

        d = dict(src_dict)
        businesses = LocalAllowance.from_dict(d.pop("businesses"))

        places_per_business = LocalAllowance.from_dict(d.pop("places_per_business"))

        keywords = LocalAllowance.from_dict(d.pop("keywords"))

        checks = LocalAllowance.from_dict(d.pop("checks"))

        def _parse_fastest_frequency(
            data: object,
        ) -> (
            LocalRankingsOverviewAllowancesFastestFrequencyType1
            | LocalRankingsOverviewAllowancesFastestFrequencyType2Type1
            | LocalRankingsOverviewAllowancesFastestFrequencyType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                fastest_frequency_type_1 = LocalRankingsOverviewAllowancesFastestFrequencyType1(data)

                return fastest_frequency_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                fastest_frequency_type_2_type_1 = LocalRankingsOverviewAllowancesFastestFrequencyType2Type1(data)

                return fastest_frequency_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                fastest_frequency_type_3_type_1 = LocalRankingsOverviewAllowancesFastestFrequencyType3Type1(data)

                return fastest_frequency_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                LocalRankingsOverviewAllowancesFastestFrequencyType1
                | LocalRankingsOverviewAllowancesFastestFrequencyType2Type1
                | LocalRankingsOverviewAllowancesFastestFrequencyType3Type1
                | None,
                data,
            )

        fastest_frequency = _parse_fastest_frequency(d.pop("fastest_frequency"))

        local_rankings_overview_allowances = cls(
            businesses=businesses,
            places_per_business=places_per_business,
            keywords=keywords,
            checks=checks,
            fastest_frequency=fastest_frequency,
        )

        local_rankings_overview_allowances.additional_properties = d
        return local_rankings_overview_allowances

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
