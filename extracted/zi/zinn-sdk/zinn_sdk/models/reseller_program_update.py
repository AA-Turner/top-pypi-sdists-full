from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerProgramUpdate")


@_attrs_define
class ResellerProgramUpdate:
    """
    Attributes:
        billing_day (int | Unset):
        default_markup_bps (int | Unset):
        bills_clients_directly (bool | Unset): Turn on to invoice your own clients yourself — we stop issuing to them
            from the next run. Nothing already issued changes: an invoice is immutable. Turning it back off resumes issuing,
            including for orders placed while it was on.
        collect_on_platform_gateway (bool | Unset): Turn OFF to refuse your clients' payments rather than let them
            settle on Zinn®'s account while you have no gateway connected. Your clients then cannot buy until you connect
            one; leave it on unless you must be the sole merchant of record.
        client_free_domain (bool | Unset): Turn on to give your clients the free first-year domain their annual plan
            includes; each one is billed to you at the domain price less your reseller domain discount. Turning it off
            refuses the next claim; a domain already given is never taken back.
    """

    billing_day: int | Unset = UNSET
    default_markup_bps: int | Unset = UNSET
    bills_clients_directly: bool | Unset = UNSET
    collect_on_platform_gateway: bool | Unset = UNSET
    client_free_domain: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        billing_day = self.billing_day

        default_markup_bps = self.default_markup_bps

        bills_clients_directly = self.bills_clients_directly

        collect_on_platform_gateway = self.collect_on_platform_gateway

        client_free_domain = self.client_free_domain

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if billing_day is not UNSET:
            field_dict["billing_day"] = billing_day
        if default_markup_bps is not UNSET:
            field_dict["default_markup_bps"] = default_markup_bps
        if bills_clients_directly is not UNSET:
            field_dict["bills_clients_directly"] = bills_clients_directly
        if collect_on_platform_gateway is not UNSET:
            field_dict["collect_on_platform_gateway"] = collect_on_platform_gateway
        if client_free_domain is not UNSET:
            field_dict["client_free_domain"] = client_free_domain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        billing_day = d.pop("billing_day", UNSET)

        default_markup_bps = d.pop("default_markup_bps", UNSET)

        bills_clients_directly = d.pop("bills_clients_directly", UNSET)

        collect_on_platform_gateway = d.pop("collect_on_platform_gateway", UNSET)

        client_free_domain = d.pop("client_free_domain", UNSET)

        reseller_program_update = cls(
            billing_day=billing_day,
            default_markup_bps=default_markup_bps,
            bills_clients_directly=bills_clients_directly,
            collect_on_platform_gateway=collect_on_platform_gateway,
            client_free_domain=client_free_domain,
        )

        return reseller_program_update
