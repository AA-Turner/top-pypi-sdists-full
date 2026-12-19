from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeReverseDnsRecord")


@_attrs_define
class ComputeReverseDnsRecord:
    """One public address and what its PTR currently says.

    ⛔⛔ **A blank `hostname` means the address has NO PTR — it does not mean "the supplier's default".** Measured across
    every machine on our own account: each IPv4 carries a supplier default and each IPv6 carries nothing at all. A
    screen that rendered the two alike would tell a customer their IPv6 leaks when it does not, and hide the address
    that does.

        Attributes:
            ip (str): The public address, IPv4 or IPv6, as the provider states it.
            hostname (str): The current PTR, or `""` when the address has none OR when it is still the supplier's own
                default (then `leaks_supplier` is `true`). ⛔ A supplier default is never returned verbatim: show it as "not
                set".
            leaks_supplier (bool): Whether this PTR still names the machine's **supplier** rather than the customer.

                ⛔ Computed by the engine, never by pattern-matching in a client: the shape of a supplier default is a fact about
                the supplier, and a client-side regex goes stale in silence the day it changes — leaving a leaking machine
                rendered as clean.
    """

    ip: str
    hostname: str
    leaks_supplier: bool

    def to_dict(self) -> dict[str, Any]:
        ip = self.ip

        hostname = self.hostname

        leaks_supplier = self.leaks_supplier

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "ip": ip,
                "hostname": hostname,
                "leaks_supplier": leaks_supplier,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ip = d.pop("ip")

        hostname = d.pop("hostname")

        leaks_supplier = d.pop("leaks_supplier")

        compute_reverse_dns_record = cls(
            ip=ip,
            hostname=hostname,
            leaks_supplier=leaks_supplier,
        )

        return compute_reverse_dns_record
