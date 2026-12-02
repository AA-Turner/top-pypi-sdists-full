from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminPlanRevisionRequestAllowLists")


@_attrs_define
class AdminPlanRevisionRequestAllowLists:
    """A PARTIAL map of ALLOW_LIST entitlement code to its members. Today the only key is `included_domain_tlds` — which
    TLDs this plan's free domain may be spent on (owner ruling 2026-08-14: a staff-editable eligible-TLD allow-list per
    plan).

    Members are normalised on write: lower-cased, stripped of a leading dot, and de-duplicated, so `.CO.UK` is stored as
    `co.uk` — the spelling the matcher compares against. A blank member is refused rather than dropped. The single
    member `*` is the wildcard meaning every TLD.

    ⛔ **An empty array means NO TLD is eligible**, which is a real and saveable decision, not a no-op. An omitted key is
    left as it is.

    """

    additional_properties: dict[str, list[str]] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        admin_plan_revision_request_allow_lists = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = cast(list[str], prop_dict)

            additional_properties[prop_name] = additional_property

        admin_plan_revision_request_allow_lists.additional_properties = additional_properties
        return admin_plan_revision_request_allow_lists

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> list[str]:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: list[str]) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
