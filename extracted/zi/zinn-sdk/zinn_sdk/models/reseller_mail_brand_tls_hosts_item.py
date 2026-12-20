from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_mail_brand_tls_hosts_item_state import ResellerMailBrandTlsHostsItemState
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerMailBrandTlsHostsItem")


@_attrs_define
class ResellerMailBrandTlsHostsItem:
    """
    Attributes:
        host (str):
        state (ResellerMailBrandTlsHostsItemState):
        point_at (list[str] | Unset): Present on the webmail hostname only: the addresses its A record must point at
            (webmail is served elsewhere than the mail apps' hosts). Addresses only; empty when the host is not waiting.
    """

    host: str
    state: ResellerMailBrandTlsHostsItemState
    point_at: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        state = self.state.value

        point_at: list[str] | Unset = UNSET
        if not isinstance(self.point_at, Unset):
            point_at = self.point_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
                "state": state,
            }
        )
        if point_at is not UNSET:
            field_dict["point_at"] = point_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        state = ResellerMailBrandTlsHostsItemState(d.pop("state"))

        point_at = cast(list[str], d.pop("point_at", UNSET))

        reseller_mail_brand_tls_hosts_item = cls(
            host=host,
            state=state,
            point_at=point_at,
        )

        reseller_mail_brand_tls_hosts_item.additional_properties = d
        return reseller_mail_brand_tls_hosts_item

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
