from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_campaigns_cold_country_rule_rule import ZinnCampaignsColdCountryRuleRule
from ..types import UNSET, Unset

T = TypeVar("T", bound="ZinnCampaignsColdCountryRule")


@_attrs_define
class ZinnCampaignsColdCountryRule:
    """
    Attributes:
        country (str):
        rule (ZinnCampaignsColdCountryRuleRule):
        basis (str):
        updated_at (datetime.datetime | None | Unset):
    """

    country: str
    rule: ZinnCampaignsColdCountryRuleRule
    basis: str
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        rule = self.rule.value

        basis = self.basis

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
                "country": country,
                "rule": rule,
                "basis": basis,
            }
        )
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        rule = ZinnCampaignsColdCountryRuleRule(d.pop("rule"))

        basis = d.pop("basis")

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

        zinn_campaigns_cold_country_rule = cls(
            country=country,
            rule=rule,
            basis=basis,
            updated_at=updated_at,
        )

        zinn_campaigns_cold_country_rule.additional_properties = d
        return zinn_campaigns_cold_country_rule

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
