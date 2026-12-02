from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_summary_payment_method import SeoClientSummaryPaymentMethod
from ..models.seo_client_summary_state import SeoClientSummaryState
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientSummary")


@_attrs_define
class SeoClientSummary:
    """
    Attributes:
        id (UUID):
        name (str):
        website (str):
        state (SeoClientSummaryState):
        fee_minor (int): Monthly fee in minor units.
        currency (str):
        start_date (datetime.date):
        keyword_count (int):
        country (str | Unset):
        payment_method (SeoClientSummaryPaymentMethod | Unset):
        client_org_id (None | Unset | UUID): The customer org linked to this client (client portal), or null.
        baseline_taken_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    name: str
    website: str
    state: SeoClientSummaryState
    fee_minor: int
    currency: str
    start_date: datetime.date
    keyword_count: int
    country: str | Unset = UNSET
    payment_method: SeoClientSummaryPaymentMethod | Unset = UNSET
    client_org_id: None | Unset | UUID = UNSET
    baseline_taken_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        website = self.website

        state = self.state.value

        fee_minor = self.fee_minor

        currency = self.currency

        start_date = self.start_date.isoformat()

        keyword_count = self.keyword_count

        country = self.country

        payment_method: str | Unset = UNSET
        if not isinstance(self.payment_method, Unset):
            payment_method = self.payment_method.value

        client_org_id: None | str | Unset
        if isinstance(self.client_org_id, Unset):
            client_org_id = UNSET
        elif isinstance(self.client_org_id, UUID):
            client_org_id = str(self.client_org_id)
        else:
            client_org_id = self.client_org_id

        baseline_taken_at: None | str | Unset
        if isinstance(self.baseline_taken_at, Unset):
            baseline_taken_at = UNSET
        elif isinstance(self.baseline_taken_at, datetime.datetime):
            baseline_taken_at = self.baseline_taken_at.isoformat()
        else:
            baseline_taken_at = self.baseline_taken_at

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "website": website,
                "state": state,
                "fee_minor": fee_minor,
                "currency": currency,
                "start_date": start_date,
                "keyword_count": keyword_count,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country
        if payment_method is not UNSET:
            field_dict["payment_method"] = payment_method
        if client_org_id is not UNSET:
            field_dict["client_org_id"] = client_org_id
        if baseline_taken_at is not UNSET:
            field_dict["baseline_taken_at"] = baseline_taken_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        website = d.pop("website")

        state = SeoClientSummaryState(d.pop("state"))

        fee_minor = d.pop("fee_minor")

        currency = d.pop("currency")

        start_date = datetime.date.fromisoformat(d.pop("start_date"))

        keyword_count = d.pop("keyword_count")

        country = d.pop("country", UNSET)

        _payment_method = d.pop("payment_method", UNSET)
        payment_method: SeoClientSummaryPaymentMethod | Unset
        if isinstance(_payment_method, Unset):
            payment_method = UNSET
        else:
            payment_method = SeoClientSummaryPaymentMethod(_payment_method)

        def _parse_client_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_org_id_type_0 = UUID(data)

                return client_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        client_org_id = _parse_client_org_id(d.pop("client_org_id", UNSET))

        def _parse_baseline_taken_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                baseline_taken_at_type_0 = datetime.datetime.fromisoformat(data)

                return baseline_taken_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        baseline_taken_at = _parse_baseline_taken_at(d.pop("baseline_taken_at", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        seo_client_summary = cls(
            id=id,
            name=name,
            website=website,
            state=state,
            fee_minor=fee_minor,
            currency=currency,
            start_date=start_date,
            keyword_count=keyword_count,
            country=country,
            payment_method=payment_method,
            client_org_id=client_org_id,
            baseline_taken_at=baseline_taken_at,
            created_at=created_at,
        )

        seo_client_summary.additional_properties = d
        return seo_client_summary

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
