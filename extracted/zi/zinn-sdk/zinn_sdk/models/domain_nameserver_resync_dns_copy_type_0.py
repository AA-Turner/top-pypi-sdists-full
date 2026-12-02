from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="DomainNameserverResyncDnsCopyType0")


@_attrs_define
class DomainNameserverResyncDnsCopyType0:
    """What we copied of the domain's live DNS into our zone (a transfer-in, or the first "use our nameservers" press).
    `null` means never copied. `unsupported` lists records we SAW at the old DNS but could not copy (`CAA`, `SRV`, a
    record the provider refused), as `"<TYPE> <name> <value>"` — the customer adds these by hand before switching.

        Attributes:
            copied_at (datetime.datetime):
            copied (int):
            unsupported (list[str]):
    """

    copied_at: datetime.datetime
    copied: int
    unsupported: list[str]

    def to_dict(self) -> dict[str, Any]:
        copied_at = self.copied_at.isoformat()

        copied = self.copied

        unsupported = self.unsupported

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "copied_at": copied_at,
                "copied": copied,
                "unsupported": unsupported,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        copied_at = datetime.datetime.fromisoformat(d.pop("copied_at"))

        copied = d.pop("copied")

        unsupported = cast(list[str], d.pop("unsupported"))

        domain_nameserver_resync_dns_copy_type_0 = cls(
            copied_at=copied_at,
            copied=copied,
            unsupported=unsupported,
        )

        return domain_nameserver_resync_dns_copy_type_0
