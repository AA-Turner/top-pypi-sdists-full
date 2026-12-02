from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="CdnConfigUnmanagedType1")


@_attrs_define
class CdnConfigUnmanagedType1:
    """
    Attributes:
        network (str): The CDN network's display name, e.g. `Cloudflare`.
        account_label (str): The account's login as it was when disconnected; may be blank.
        disconnected_at (str): ISO-8601 time of the disconnect.
    """

    network: str
    account_label: str
    disconnected_at: str

    def to_dict(self) -> dict[str, Any]:
        network = self.network

        account_label = self.account_label

        disconnected_at = self.disconnected_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "network": network,
                "account_label": account_label,
                "disconnected_at": disconnected_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        network = d.pop("network")

        account_label = d.pop("account_label")

        disconnected_at = d.pop("disconnected_at")

        cdn_config_unmanaged_type_1 = cls(
            network=network,
            account_label=account_label,
            disconnected_at=disconnected_at,
        )

        return cdn_config_unmanaged_type_1
