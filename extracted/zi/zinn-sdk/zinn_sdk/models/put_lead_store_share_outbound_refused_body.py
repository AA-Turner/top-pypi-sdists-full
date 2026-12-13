from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.put_lead_store_share_outbound_refused_body_pool import PutLeadStoreShareOutboundRefusedBodyPool
from ..types import UNSET, Unset

T = TypeVar("T", bound="PutLeadStoreShareOutboundRefusedBody")


@_attrs_define
class PutLeadStoreShareOutboundRefusedBody:
    """
    Attributes:
        pool (PutLeadStoreShareOutboundRefusedBodyPool):
        countries (list[str]): ISO 3166-1 alpha-2 codes, any case.
        languages (list[str]): ISO 639 primary subtags, any case.
        reason (str | Unset):
    """

    pool: PutLeadStoreShareOutboundRefusedBodyPool
    countries: list[str]
    languages: list[str]
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pool = self.pool.value

        countries = self.countries

        languages = self.languages

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pool": pool,
                "countries": countries,
                "languages": languages,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pool = PutLeadStoreShareOutboundRefusedBodyPool(d.pop("pool"))

        countries = cast(list[str], d.pop("countries"))

        languages = cast(list[str], d.pop("languages"))

        reason = d.pop("reason", UNSET)

        put_lead_store_share_outbound_refused_body = cls(
            pool=pool,
            countries=countries,
            languages=languages,
            reason=reason,
        )

        put_lead_store_share_outbound_refused_body.additional_properties = d
        return put_lead_store_share_outbound_refused_body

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
