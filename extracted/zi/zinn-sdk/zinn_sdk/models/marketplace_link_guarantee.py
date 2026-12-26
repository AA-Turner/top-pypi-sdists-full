from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_link_guarantee_last_result_type_1 import MarketplaceLinkGuaranteeLastResultType1
from ..models.marketplace_link_guarantee_last_result_type_2_type_1 import MarketplaceLinkGuaranteeLastResultType2Type1
from ..models.marketplace_link_guarantee_last_result_type_3_type_1 import MarketplaceLinkGuaranteeLastResultType3Type1
from ..models.marketplace_link_guarantee_state import MarketplaceLinkGuaranteeState
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceLinkGuarantee")


@_attrs_define
class MarketplaceLinkGuarantee:
    """The page a guaranteed link sale is watched on, and what the last read found (owner [A282]/[A283]). Read once a day;
    two failed reads 6 hours apart put the seller on a 14-day clock (`replace_by`).

        Attributes:
            state (MarketplaceLinkGuaranteeState): `credited` (S3): the 14 days passed with no replacement; the buyer was
                given the price back as Zinn® credit and it was taken from the seller's next earnings. `closed_no_credit_due`:
                the 14 days passed with no replacement but there was nothing to give back (the buyer paid nothing, or the
                invoice is already fully credited). Final; no money moved and the seller got no strike.
            live_url (str):
            target_url (str):
            replacements (int):
            guaranteed (bool | Unset): `False` = monitored only: the sale carries no guarantee term, so a dead link tells
                buyer and seller (`marketplace_sale.monitored_link_down`) but no 14-day clock and no credit start; it stays
                `failing` until it reads again.
            starts_at (datetime.datetime | None | Unset):
            ends_at (datetime.datetime | None | Unset): null = lifetime (or the term has not started).
            last_checked_at (datetime.datetime | None | Unset):
            last_result (MarketplaceLinkGuaranteeLastResultType1 | MarketplaceLinkGuaranteeLastResultType2Type1 |
                MarketplaceLinkGuaranteeLastResultType3Type1 | None | Unset):
            down_since (datetime.datetime | None | Unset):
            replace_by (datetime.datetime | None | Unset):
            credited_at (datetime.datetime | None | Unset):
            credit_minor (int | None | Unset): What the buyer was given back as Zinn® credit (minor units).
            credit_currency (None | str | Unset):
            clawback_minor (int | None | Unset): SELLER rows only. Taken from the seller's next earnings (USD minor, the
                full price incl. commission, [A290]); 0 on a first-party sale.
            strike (int | None | Unset): SELLER rows only. The seller's credited guarantees in 12 months, this one included
                ([A291]).
            chances_left (int | None | Unset): SELLER rows only. Strikes left before a take-down review (0 = under review).
    """

    state: MarketplaceLinkGuaranteeState
    live_url: str
    target_url: str
    replacements: int
    guaranteed: bool | Unset = UNSET
    starts_at: datetime.datetime | None | Unset = UNSET
    ends_at: datetime.datetime | None | Unset = UNSET
    last_checked_at: datetime.datetime | None | Unset = UNSET
    last_result: (
        MarketplaceLinkGuaranteeLastResultType1
        | MarketplaceLinkGuaranteeLastResultType2Type1
        | MarketplaceLinkGuaranteeLastResultType3Type1
        | None
        | Unset
    ) = UNSET
    down_since: datetime.datetime | None | Unset = UNSET
    replace_by: datetime.datetime | None | Unset = UNSET
    credited_at: datetime.datetime | None | Unset = UNSET
    credit_minor: int | None | Unset = UNSET
    credit_currency: None | str | Unset = UNSET
    clawback_minor: int | None | Unset = UNSET
    strike: int | None | Unset = UNSET
    chances_left: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        live_url = self.live_url

        target_url = self.target_url

        replacements = self.replacements

        guaranteed = self.guaranteed

        starts_at: None | str | Unset
        if isinstance(self.starts_at, Unset):
            starts_at = UNSET
        elif isinstance(self.starts_at, datetime.datetime):
            starts_at = self.starts_at.isoformat()
        else:
            starts_at = self.starts_at

        ends_at: None | str | Unset
        if isinstance(self.ends_at, Unset):
            ends_at = UNSET
        elif isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        last_checked_at: None | str | Unset
        if isinstance(self.last_checked_at, Unset):
            last_checked_at = UNSET
        elif isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        last_result: None | str | Unset
        if isinstance(self.last_result, Unset):
            last_result = UNSET
        elif isinstance(self.last_result, MarketplaceLinkGuaranteeLastResultType1):
            last_result = self.last_result.value
        elif isinstance(self.last_result, MarketplaceLinkGuaranteeLastResultType2Type1):
            last_result = self.last_result.value
        elif isinstance(self.last_result, MarketplaceLinkGuaranteeLastResultType3Type1):
            last_result = self.last_result.value
        else:
            last_result = self.last_result

        down_since: None | str | Unset
        if isinstance(self.down_since, Unset):
            down_since = UNSET
        elif isinstance(self.down_since, datetime.datetime):
            down_since = self.down_since.isoformat()
        else:
            down_since = self.down_since

        replace_by: None | str | Unset
        if isinstance(self.replace_by, Unset):
            replace_by = UNSET
        elif isinstance(self.replace_by, datetime.datetime):
            replace_by = self.replace_by.isoformat()
        else:
            replace_by = self.replace_by

        credited_at: None | str | Unset
        if isinstance(self.credited_at, Unset):
            credited_at = UNSET
        elif isinstance(self.credited_at, datetime.datetime):
            credited_at = self.credited_at.isoformat()
        else:
            credited_at = self.credited_at

        credit_minor: int | None | Unset
        if isinstance(self.credit_minor, Unset):
            credit_minor = UNSET
        else:
            credit_minor = self.credit_minor

        credit_currency: None | str | Unset
        if isinstance(self.credit_currency, Unset):
            credit_currency = UNSET
        else:
            credit_currency = self.credit_currency

        clawback_minor: int | None | Unset
        if isinstance(self.clawback_minor, Unset):
            clawback_minor = UNSET
        else:
            clawback_minor = self.clawback_minor

        strike: int | None | Unset
        if isinstance(self.strike, Unset):
            strike = UNSET
        else:
            strike = self.strike

        chances_left: int | None | Unset
        if isinstance(self.chances_left, Unset):
            chances_left = UNSET
        else:
            chances_left = self.chances_left

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "live_url": live_url,
                "target_url": target_url,
                "replacements": replacements,
            }
        )
        if guaranteed is not UNSET:
            field_dict["guaranteed"] = guaranteed
        if starts_at is not UNSET:
            field_dict["starts_at"] = starts_at
        if ends_at is not UNSET:
            field_dict["ends_at"] = ends_at
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at
        if last_result is not UNSET:
            field_dict["last_result"] = last_result
        if down_since is not UNSET:
            field_dict["down_since"] = down_since
        if replace_by is not UNSET:
            field_dict["replace_by"] = replace_by
        if credited_at is not UNSET:
            field_dict["credited_at"] = credited_at
        if credit_minor is not UNSET:
            field_dict["credit_minor"] = credit_minor
        if credit_currency is not UNSET:
            field_dict["credit_currency"] = credit_currency
        if clawback_minor is not UNSET:
            field_dict["clawback_minor"] = clawback_minor
        if strike is not UNSET:
            field_dict["strike"] = strike
        if chances_left is not UNSET:
            field_dict["chances_left"] = chances_left

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = MarketplaceLinkGuaranteeState(d.pop("state"))

        live_url = d.pop("live_url")

        target_url = d.pop("target_url")

        replacements = d.pop("replacements")

        guaranteed = d.pop("guaranteed", UNSET)

        def _parse_starts_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                starts_at_type_0 = datetime.datetime.fromisoformat(data)

                return starts_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        starts_at = _parse_starts_at(d.pop("starts_at", UNSET))

        def _parse_ends_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ends_at = _parse_ends_at(d.pop("ends_at", UNSET))

        def _parse_last_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at", UNSET))

        def _parse_last_result(
            data: object,
        ) -> (
            MarketplaceLinkGuaranteeLastResultType1
            | MarketplaceLinkGuaranteeLastResultType2Type1
            | MarketplaceLinkGuaranteeLastResultType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_result_type_1 = MarketplaceLinkGuaranteeLastResultType1(data)

                return last_result_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_result_type_2_type_1 = MarketplaceLinkGuaranteeLastResultType2Type1(data)

                return last_result_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_result_type_3_type_1 = MarketplaceLinkGuaranteeLastResultType3Type1(data)

                return last_result_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                MarketplaceLinkGuaranteeLastResultType1
                | MarketplaceLinkGuaranteeLastResultType2Type1
                | MarketplaceLinkGuaranteeLastResultType3Type1
                | None
                | Unset,
                data,
            )

        last_result = _parse_last_result(d.pop("last_result", UNSET))

        def _parse_down_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                down_since_type_0 = datetime.datetime.fromisoformat(data)

                return down_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        down_since = _parse_down_since(d.pop("down_since", UNSET))

        def _parse_replace_by(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                replace_by_type_0 = datetime.datetime.fromisoformat(data)

                return replace_by_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        replace_by = _parse_replace_by(d.pop("replace_by", UNSET))

        def _parse_credited_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                credited_at_type_0 = datetime.datetime.fromisoformat(data)

                return credited_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        credited_at = _parse_credited_at(d.pop("credited_at", UNSET))

        def _parse_credit_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        credit_minor = _parse_credit_minor(d.pop("credit_minor", UNSET))

        def _parse_credit_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        credit_currency = _parse_credit_currency(d.pop("credit_currency", UNSET))

        def _parse_clawback_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        clawback_minor = _parse_clawback_minor(d.pop("clawback_minor", UNSET))

        def _parse_strike(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        strike = _parse_strike(d.pop("strike", UNSET))

        def _parse_chances_left(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        chances_left = _parse_chances_left(d.pop("chances_left", UNSET))

        marketplace_link_guarantee = cls(
            state=state,
            live_url=live_url,
            target_url=target_url,
            replacements=replacements,
            guaranteed=guaranteed,
            starts_at=starts_at,
            ends_at=ends_at,
            last_checked_at=last_checked_at,
            last_result=last_result,
            down_since=down_since,
            replace_by=replace_by,
            credited_at=credited_at,
            credit_minor=credit_minor,
            credit_currency=credit_currency,
            clawback_minor=clawback_minor,
            strike=strike,
            chances_left=chances_left,
        )

        marketplace_link_guarantee.additional_properties = d
        return marketplace_link_guarantee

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
