from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerHostingTrialSubscribe")


@_attrs_define
class PartnerHostingTrialSubscribe:
    """How the customer keeps the site: place an ordinary paid order (`createPartnerHostingOrder`, `trial` false,
    `trial_id` this trial, **no** `site`) for `plan_code` or any of `plan_codes` in one of `terms`, and send them its
    `pay_url`. Valid in every status but `converted` and `canceled`.

        Attributes:
            plan_code (str): The plan trialled — the default choice.
            plan_codes (list[str]): Every plan on the trial's product line orderable right now (e.g. Starter, Plus, Pro).
                The trial's site moves onto whichever is bought.
            terms (list[int]):
    """

    plan_code: str
    plan_codes: list[str]
    terms: list[int]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_codes = self.plan_codes

        terms = self.terms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_codes": plan_codes,
                "terms": terms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_codes = cast(list[str], d.pop("plan_codes"))

        terms = cast(list[int], d.pop("terms"))

        partner_hosting_trial_subscribe = cls(
            plan_code=plan_code,
            plan_codes=plan_codes,
            terms=terms,
        )

        partner_hosting_trial_subscribe.additional_properties = d
        return partner_hosting_trial_subscribe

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
