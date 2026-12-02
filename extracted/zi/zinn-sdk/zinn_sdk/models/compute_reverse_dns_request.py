from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeReverseDnsRequest")


@_attrs_define
class ComputeReverseDnsRequest:
    """
    Attributes:
        ip (str): Which address to set. ⛔ Required and never inferred: a machine has an IPv4 and an IPv6 with different
            default states, so "set the PTR of this server" is not a well-formed request. An address the machine does not
            hold is `422`.
        hostname (str | Unset): The name to point at. **Empty resets the address to the provider's own default**, which
            is a real thing to want and is not the same as leaving it alone.

            ⛔ A non-empty name must already resolve forward to this address, and that is checked before anything is written.
            Receiving mail servers check forward-confirmed reverse DNS, so a PTR whose name does not point back looks
            configured and still fails delivery. Default: ''.
    """

    ip: str
    hostname: str | Unset = ""

    def to_dict(self) -> dict[str, Any]:
        ip = self.ip

        hostname = self.hostname

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "ip": ip,
            }
        )
        if hostname is not UNSET:
            field_dict["hostname"] = hostname

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ip = d.pop("ip")

        hostname = d.pop("hostname", UNSET)

        compute_reverse_dns_request = cls(
            ip=ip,
            hostname=hostname,
        )

        return compute_reverse_dns_request
