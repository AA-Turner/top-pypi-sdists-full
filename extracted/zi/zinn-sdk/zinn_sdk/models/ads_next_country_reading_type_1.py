from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_next_country_reading_type_1_basis import AdsNextCountryReadingType1Basis
from ..models.ads_next_country_reading_type_1_state import AdsNextCountryReadingType1State
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_next_country_reading_type_1_countries_item import AdsNextCountryReadingType1CountriesItem
    from ..models.ads_next_country_reading_type_1_proposal_type_0 import AdsNextCountryReadingType1ProposalType0


T = TypeVar("T", bound="AdsNextCountryReadingType1")


@_attrs_define
class AdsNextCountryReadingType1:
    """
    Attributes:
        state (AdsNextCountryReadingType1State):
        day (datetime.date):
        window_days (int):
        buying_only (bool):
        basis (AdsNextCountryReadingType1Basis):
        evidence_currency (str): Currency of `revenue_minor`.
        account_currency (str): Currency of `cpc_micros`.
        countries (list[AdsNextCountryReadingType1CountriesItem]):
        account_cpc_micros (int | Unset):
        core_campaign (str | Unset):
        ad_language (str | Unset):
        proposal (AdsNextCountryReadingType1ProposalType0 | None | Unset):
    """

    state: AdsNextCountryReadingType1State
    day: datetime.date
    window_days: int
    buying_only: bool
    basis: AdsNextCountryReadingType1Basis
    evidence_currency: str
    account_currency: str
    countries: list[AdsNextCountryReadingType1CountriesItem]
    account_cpc_micros: int | Unset = UNSET
    core_campaign: str | Unset = UNSET
    ad_language: str | Unset = UNSET
    proposal: AdsNextCountryReadingType1ProposalType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_next_country_reading_type_1_proposal_type_0 import AdsNextCountryReadingType1ProposalType0  # noqa: PLC0415

        state = self.state.value

        day = self.day.isoformat()

        window_days = self.window_days

        buying_only = self.buying_only

        basis = self.basis.value

        evidence_currency = self.evidence_currency

        account_currency = self.account_currency

        countries = []
        for countries_item_data in self.countries:
            countries_item = countries_item_data.to_dict()
            countries.append(countries_item)

        account_cpc_micros = self.account_cpc_micros

        core_campaign = self.core_campaign

        ad_language = self.ad_language

        proposal: dict[str, Any] | None | Unset
        if isinstance(self.proposal, Unset):
            proposal = UNSET
        elif isinstance(self.proposal, AdsNextCountryReadingType1ProposalType0):
            proposal = self.proposal.to_dict()
        else:
            proposal = self.proposal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "day": day,
                "window_days": window_days,
                "buying_only": buying_only,
                "basis": basis,
                "evidence_currency": evidence_currency,
                "account_currency": account_currency,
                "countries": countries,
            }
        )
        if account_cpc_micros is not UNSET:
            field_dict["account_cpc_micros"] = account_cpc_micros
        if core_campaign is not UNSET:
            field_dict["core_campaign"] = core_campaign
        if ad_language is not UNSET:
            field_dict["ad_language"] = ad_language
        if proposal is not UNSET:
            field_dict["proposal"] = proposal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_next_country_reading_type_1_countries_item import AdsNextCountryReadingType1CountriesItem  # noqa: PLC0415
        from ..models.ads_next_country_reading_type_1_proposal_type_0 import AdsNextCountryReadingType1ProposalType0  # noqa: PLC0415

        d = dict(src_dict)
        state = AdsNextCountryReadingType1State(d.pop("state"))

        day = datetime.date.fromisoformat(d.pop("day"))

        window_days = d.pop("window_days")

        buying_only = d.pop("buying_only")

        basis = AdsNextCountryReadingType1Basis(d.pop("basis"))

        evidence_currency = d.pop("evidence_currency")

        account_currency = d.pop("account_currency")

        countries = []
        _countries = d.pop("countries")
        for countries_item_data in _countries:
            countries_item = AdsNextCountryReadingType1CountriesItem.from_dict(countries_item_data)

            countries.append(countries_item)

        account_cpc_micros = d.pop("account_cpc_micros", UNSET)

        core_campaign = d.pop("core_campaign", UNSET)

        ad_language = d.pop("ad_language", UNSET)

        def _parse_proposal(data: object) -> AdsNextCountryReadingType1ProposalType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                proposal_type_0 = AdsNextCountryReadingType1ProposalType0.from_dict(data)

                return proposal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsNextCountryReadingType1ProposalType0 | None | Unset, data)

        proposal = _parse_proposal(d.pop("proposal", UNSET))

        ads_next_country_reading_type_1 = cls(
            state=state,
            day=day,
            window_days=window_days,
            buying_only=buying_only,
            basis=basis,
            evidence_currency=evidence_currency,
            account_currency=account_currency,
            countries=countries,
            account_cpc_micros=account_cpc_micros,
            core_campaign=core_campaign,
            ad_language=ad_language,
            proposal=proposal,
        )

        ads_next_country_reading_type_1.additional_properties = d
        return ads_next_country_reading_type_1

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
