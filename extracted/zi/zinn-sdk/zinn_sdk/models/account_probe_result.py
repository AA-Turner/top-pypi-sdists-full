from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AccountProbeResult")


@_attrs_define
class AccountProbeResult:
    """The outcome of a real authenticated call against one account. `capabilities` is what the probe PROVED; `unverified`
    is what the provider would not enumerate (amber — render as "verified on first use", never as a green tick);
    `missing` is what the probe asked for and did NOT find (red — "connected, cannot X").

        Attributes:
            reachable (bool):
            account_ref (str): The account identity the provider reported — discovered, not assumed.
            capabilities (list[str]):
            unverified (list[str]):
            missing (list[str]):
            detail (str):
    """

    reachable: bool
    account_ref: str
    capabilities: list[str]
    unverified: list[str]
    missing: list[str]
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reachable = self.reachable

        account_ref = self.account_ref

        capabilities = self.capabilities

        unverified = self.unverified

        missing = self.missing

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reachable": reachable,
                "account_ref": account_ref,
                "capabilities": capabilities,
                "unverified": unverified,
                "missing": missing,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reachable = d.pop("reachable")

        account_ref = d.pop("account_ref")

        capabilities = cast(list[str], d.pop("capabilities"))

        unverified = cast(list[str], d.pop("unverified"))

        missing = cast(list[str], d.pop("missing"))

        detail = d.pop("detail")

        account_probe_result = cls(
            reachable=reachable,
            account_ref=account_ref,
            capabilities=capabilities,
            unverified=unverified,
            missing=missing,
            detail=detail,
        )

        account_probe_result.additional_properties = d
        return account_probe_result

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
