from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_narrative_status import AdsAnalyticsNarrativeStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_narrative_fact import AdsNarrativeFact
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AdsAnalyticsNarrative")


@_attrs_define
class AdsAnalyticsNarrative:
    """za-285: the period narrative. `status` `empty` carries only `status` and `cached`. `text` is empty unless `status`
    is `written`. `facts` are the cited facts (figures as the strings shown).

        Attributes:
            status (AdsAnalyticsNarrativeStatus):
            cached (bool):
            id (UUID | Unset):
            first_day (datetime.date | Unset):
            last_day (datetime.date | Unset):
            text (str | Unset):
            locale (str | Unset):
            cites (list[str] | Unset):
            facts (list[AdsNarrativeFact] | Unset):
            model (str | Unset):
            funding (str | Unset):
            failure (None | Unset | VendorFailure):
            can_buy (bool | Unset):
            error_code (str | Unset):
            created_at (datetime.datetime | Unset):
            updated_at (datetime.datetime | None | Unset):
    """

    status: AdsAnalyticsNarrativeStatus
    cached: bool
    id: UUID | Unset = UNSET
    first_day: datetime.date | Unset = UNSET
    last_day: datetime.date | Unset = UNSET
    text: str | Unset = UNSET
    locale: str | Unset = UNSET
    cites: list[str] | Unset = UNSET
    facts: list[AdsNarrativeFact] | Unset = UNSET
    model: str | Unset = UNSET
    funding: str | Unset = UNSET
    failure: None | Unset | VendorFailure = UNSET
    can_buy: bool | Unset = UNSET
    error_code: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        status = self.status.value

        cached = self.cached

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        first_day: str | Unset = UNSET
        if not isinstance(self.first_day, Unset):
            first_day = self.first_day.isoformat()

        last_day: str | Unset = UNSET
        if not isinstance(self.last_day, Unset):
            last_day = self.last_day.isoformat()

        text = self.text

        locale = self.locale

        cites: list[str] | Unset = UNSET
        if not isinstance(self.cites, Unset):
            cites = self.cites

        facts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.facts, Unset):
            facts = []
            for facts_item_data in self.facts:
                facts_item = facts_item_data.to_dict()
                facts.append(facts_item)

        model = self.model

        funding = self.funding

        failure: dict[str, Any] | None | Unset
        if isinstance(self.failure, Unset):
            failure = UNSET
        elif isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        can_buy = self.can_buy

        error_code = self.error_code

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "cached": cached,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if first_day is not UNSET:
            field_dict["first_day"] = first_day
        if last_day is not UNSET:
            field_dict["last_day"] = last_day
        if text is not UNSET:
            field_dict["text"] = text
        if locale is not UNSET:
            field_dict["locale"] = locale
        if cites is not UNSET:
            field_dict["cites"] = cites
        if facts is not UNSET:
            field_dict["facts"] = facts
        if model is not UNSET:
            field_dict["model"] = model
        if funding is not UNSET:
            field_dict["funding"] = funding
        if failure is not UNSET:
            field_dict["failure"] = failure
        if can_buy is not UNSET:
            field_dict["can_buy"] = can_buy
        if error_code is not UNSET:
            field_dict["error_code"] = error_code
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_narrative_fact import AdsNarrativeFact  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        status = AdsAnalyticsNarrativeStatus(d.pop("status"))

        cached = d.pop("cached")

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        _first_day = d.pop("first_day", UNSET)
        first_day: datetime.date | Unset
        if isinstance(_first_day, Unset):
            first_day = UNSET
        else:
            first_day = datetime.date.fromisoformat(_first_day)

        _last_day = d.pop("last_day", UNSET)
        last_day: datetime.date | Unset
        if isinstance(_last_day, Unset):
            last_day = UNSET
        else:
            last_day = datetime.date.fromisoformat(_last_day)

        text = d.pop("text", UNSET)

        locale = d.pop("locale", UNSET)

        cites = cast(list[str], d.pop("cites", UNSET))

        _facts = d.pop("facts", UNSET)
        facts: list[AdsNarrativeFact] | Unset = UNSET
        if _facts is not UNSET:
            facts = []
            for facts_item_data in _facts:
                facts_item = AdsNarrativeFact.from_dict(facts_item_data)

                facts.append(facts_item)

        model = d.pop("model", UNSET)

        funding = d.pop("funding", UNSET)

        def _parse_failure(data: object) -> None | Unset | VendorFailure:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_0 = VendorFailure.from_dict(data)

                return failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | VendorFailure, data)

        failure = _parse_failure(d.pop("failure", UNSET))

        can_buy = d.pop("can_buy", UNSET)

        error_code = d.pop("error_code", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        ads_analytics_narrative = cls(
            status=status,
            cached=cached,
            id=id,
            first_day=first_day,
            last_day=last_day,
            text=text,
            locale=locale,
            cites=cites,
            facts=facts,
            model=model,
            funding=funding,
            failure=failure,
            can_buy=can_buy,
            error_code=error_code,
            created_at=created_at,
            updated_at=updated_at,
        )

        ads_analytics_narrative.additional_properties = d
        return ads_analytics_narrative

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
