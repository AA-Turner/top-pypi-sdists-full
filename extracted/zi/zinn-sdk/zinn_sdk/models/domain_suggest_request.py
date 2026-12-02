from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainSuggestRequest")


@_attrs_define
class DomainSuggestRequest:
    """
    Attributes:
        query (str): The name the visitor searched — bare (`acme`) or full (`acme.com`).
        country (str | Unset): ISO-3166 alpha-2 **hint**, used only when the edge did not state the visitor's country.
            The `CF-IPCountry` header wins whenever it is present: it is set by the edge and cannot be forged by the
            browser, whereas this can.
        exclude (list[str] | Unset): Names the primary search already answered. Each suggestion costs a paid registrar
            call, so re-checking a name already on the visitor's screen is money spent to tell them what they can see.
        limit (int | Unset): Grid size. The maximum is the hard cap on anonymous vendor spend per request. Default: 8.
    """

    query: str
    country: str | Unset = UNSET
    exclude: list[str] | Unset = UNSET
    limit: int | Unset = 8
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        query = self.query

        country = self.country

        exclude: list[str] | Unset = UNSET
        if not isinstance(self.exclude, Unset):
            exclude = self.exclude

        limit = self.limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "query": query,
            }
        )
        if country is not UNSET:
            field_dict["country"] = country
        if exclude is not UNSET:
            field_dict["exclude"] = exclude
        if limit is not UNSET:
            field_dict["limit"] = limit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        query = d.pop("query")

        country = d.pop("country", UNSET)

        exclude = cast(list[str], d.pop("exclude", UNSET))

        limit = d.pop("limit", UNSET)

        domain_suggest_request = cls(
            query=query,
            country=country,
            exclude=exclude,
            limit=limit,
        )

        domain_suggest_request.additional_properties = d
        return domain_suggest_request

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
