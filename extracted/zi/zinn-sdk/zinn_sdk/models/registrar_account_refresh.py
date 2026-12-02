from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RegistrarAccountRefresh")


@_attrs_define
class RegistrarAccountRefresh:
    """
    Attributes:
        refused (str): Empty on success. Otherwise a machine reason (`listing_failed`, `no_driver`) — and when it is
            set, **every count below is 0 and nothing was retired**, because a failure to read is not a change to the
            portfolio.
        vendor (str):
        seen (int): Domains the registrar listed.
        created (int):
        updated (int):
        retired (int): Domains the account stopped listing, marked gone rather than deleted. ⛔ Shown to the customer,
            never swallowed: it is either a transfer they made or a key that lost access.
    """

    refused: str
    vendor: str
    seen: int
    created: int
    updated: int
    retired: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        refused = self.refused

        vendor = self.vendor

        seen = self.seen

        created = self.created

        updated = self.updated

        retired = self.retired

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "refused": refused,
                "vendor": vendor,
                "seen": seen,
                "created": created,
                "updated": updated,
                "retired": retired,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        refused = d.pop("refused")

        vendor = d.pop("vendor")

        seen = d.pop("seen")

        created = d.pop("created")

        updated = d.pop("updated")

        retired = d.pop("retired")

        registrar_account_refresh = cls(
            refused=refused,
            vendor=vendor,
            seen=seen,
            created=created,
            updated=updated,
            retired=retired,
        )

        registrar_account_refresh.additional_properties = d
        return registrar_account_refresh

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
