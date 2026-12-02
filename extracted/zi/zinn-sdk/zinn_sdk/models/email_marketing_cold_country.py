from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_country_default_rule import EmailMarketingColdCountryDefaultRule
from ..models.email_marketing_cold_country_override_rule import EmailMarketingColdCountryOverrideRule
from ..models.email_marketing_cold_country_rule import EmailMarketingColdCountryRule
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdCountry")


@_attrs_define
class EmailMarketingColdCountry:
    """
    Attributes:
        country (str):
        default_rule (EmailMarketingColdCountryDefaultRule):
        rule (EmailMarketingColdCountryRule):
        basis (str | Unset):
        override_rule (EmailMarketingColdCountryOverrideRule | Unset):
        acknowledged_at (datetime.datetime | None | Unset):
    """

    country: str
    default_rule: EmailMarketingColdCountryDefaultRule
    rule: EmailMarketingColdCountryRule
    basis: str | Unset = UNSET
    override_rule: EmailMarketingColdCountryOverrideRule | Unset = UNSET
    acknowledged_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        country = self.country

        default_rule = self.default_rule.value

        rule = self.rule.value

        basis = self.basis

        override_rule: str | Unset = UNSET
        if not isinstance(self.override_rule, Unset):
            override_rule = self.override_rule.value

        acknowledged_at: None | str | Unset
        if isinstance(self.acknowledged_at, Unset):
            acknowledged_at = UNSET
        elif isinstance(self.acknowledged_at, datetime.datetime):
            acknowledged_at = self.acknowledged_at.isoformat()
        else:
            acknowledged_at = self.acknowledged_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "country": country,
                "default_rule": default_rule,
                "rule": rule,
            }
        )
        if basis is not UNSET:
            field_dict["basis"] = basis
        if override_rule is not UNSET:
            field_dict["override_rule"] = override_rule
        if acknowledged_at is not UNSET:
            field_dict["acknowledged_at"] = acknowledged_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        country = d.pop("country")

        default_rule = EmailMarketingColdCountryDefaultRule(d.pop("default_rule"))

        rule = EmailMarketingColdCountryRule(d.pop("rule"))

        basis = d.pop("basis", UNSET)

        _override_rule = d.pop("override_rule", UNSET)
        override_rule: EmailMarketingColdCountryOverrideRule | Unset
        if isinstance(_override_rule, Unset):
            override_rule = UNSET
        else:
            override_rule = EmailMarketingColdCountryOverrideRule(_override_rule)

        def _parse_acknowledged_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                acknowledged_at_type_0 = datetime.datetime.fromisoformat(data)

                return acknowledged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        acknowledged_at = _parse_acknowledged_at(d.pop("acknowledged_at", UNSET))

        email_marketing_cold_country = cls(
            country=country,
            default_rule=default_rule,
            rule=rule,
            basis=basis,
            override_rule=override_rule,
            acknowledged_at=acknowledged_at,
        )

        email_marketing_cold_country.additional_properties = d
        return email_marketing_cold_country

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
