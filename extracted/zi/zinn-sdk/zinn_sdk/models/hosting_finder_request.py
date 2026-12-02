from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="HostingFinderRequest")


@_attrs_define
class HostingFinderRequest:
    """The guided form's answers. **Every field is optional** — a half-filled form is a real and common answer, and
    refusing it would put a wall in front of the recommendation the form exists to give.

        Attributes:
            purpose (str | Unset): `single_site` | `store` | `app` | `developer` | `ai` | `lms` | `agency` | `reseller` |
                `pbn` | `server`; anything else is read as not answered. Each purpose admits only the kinds of plan made for it
                — a Footprint-Free plan is recommended for `pbn` and nothing else (D32720).
            cms (str | Unset): A key from `getPublicHostingFinderOptions`, or `static` / `none`.
            sites (int | Unset):
            monthly_visits (int | Unset):
            needs_email (bool | Unset):  Default: False.
            needs_domain (bool | Unset):  Default: False.
            needs_ssh (bool | Unset):  Default: False.
            budget_max_minor (int | Unset): A ceiling in the response currency's minor units. Over-budget plans are still
                returned, carrying an `over_budget` caveat: a finder that returns nothing because every plan is a pound over has
                answered nobody's question.
            limit (int | Unset): How many plans to return, best first. Up to 50, so a picker can list every plan that fits
                (a PBN has 42 tiers) rather than the first ten. Default: 3.
    """

    purpose: str | Unset = UNSET
    cms: str | Unset = UNSET
    sites: int | Unset = UNSET
    monthly_visits: int | Unset = UNSET
    needs_email: bool | Unset = False
    needs_domain: bool | Unset = False
    needs_ssh: bool | Unset = False
    budget_max_minor: int | Unset = UNSET
    limit: int | Unset = 3
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        purpose = self.purpose

        cms = self.cms

        sites = self.sites

        monthly_visits = self.monthly_visits

        needs_email = self.needs_email

        needs_domain = self.needs_domain

        needs_ssh = self.needs_ssh

        budget_max_minor = self.budget_max_minor

        limit = self.limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if purpose is not UNSET:
            field_dict["purpose"] = purpose
        if cms is not UNSET:
            field_dict["cms"] = cms
        if sites is not UNSET:
            field_dict["sites"] = sites
        if monthly_visits is not UNSET:
            field_dict["monthly_visits"] = monthly_visits
        if needs_email is not UNSET:
            field_dict["needs_email"] = needs_email
        if needs_domain is not UNSET:
            field_dict["needs_domain"] = needs_domain
        if needs_ssh is not UNSET:
            field_dict["needs_ssh"] = needs_ssh
        if budget_max_minor is not UNSET:
            field_dict["budget_max_minor"] = budget_max_minor
        if limit is not UNSET:
            field_dict["limit"] = limit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purpose = d.pop("purpose", UNSET)

        cms = d.pop("cms", UNSET)

        sites = d.pop("sites", UNSET)

        monthly_visits = d.pop("monthly_visits", UNSET)

        needs_email = d.pop("needs_email", UNSET)

        needs_domain = d.pop("needs_domain", UNSET)

        needs_ssh = d.pop("needs_ssh", UNSET)

        budget_max_minor = d.pop("budget_max_minor", UNSET)

        limit = d.pop("limit", UNSET)

        hosting_finder_request = cls(
            purpose=purpose,
            cms=cms,
            sites=sites,
            monthly_visits=monthly_visits,
            needs_email=needs_email,
            needs_domain=needs_domain,
            needs_ssh=needs_ssh,
            budget_max_minor=budget_max_minor,
            limit=limit,
        )

        hosting_finder_request.additional_properties = d
        return hosting_finder_request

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
