from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RegistrarFreeTransferOffer")


@_attrs_define
class RegistrarFreeTransferOffer:
    """The live free transfer-in offer for the caller's own organization, read from the offer row. Premium names are never
    covered.

        Attributes:
            all_free (bool): Every name is covered (the organization has paid us before).
            names_left (int | None): Free names left before the first payment; `null` when `all_free`.
            allowance (int | None): Free names before the first payment.
            ceiling_minor (int | None): The most of our registrar cost the offer covers per name; `null` = no ceiling.
            ceiling_currency (str):
            excluded_tlds (list[str]): Extensions the offer never covers.
    """

    all_free: bool
    names_left: int | None
    allowance: int | None
    ceiling_minor: int | None
    ceiling_currency: str
    excluded_tlds: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        all_free = self.all_free

        names_left: int | None
        names_left = self.names_left

        allowance: int | None
        allowance = self.allowance

        ceiling_minor: int | None
        ceiling_minor = self.ceiling_minor

        ceiling_currency = self.ceiling_currency

        excluded_tlds = self.excluded_tlds

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "all_free": all_free,
                "names_left": names_left,
                "allowance": allowance,
                "ceiling_minor": ceiling_minor,
                "ceiling_currency": ceiling_currency,
                "excluded_tlds": excluded_tlds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        all_free = d.pop("all_free")

        def _parse_names_left(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        names_left = _parse_names_left(d.pop("names_left"))

        def _parse_allowance(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        allowance = _parse_allowance(d.pop("allowance"))

        def _parse_ceiling_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ceiling_minor = _parse_ceiling_minor(d.pop("ceiling_minor"))

        ceiling_currency = d.pop("ceiling_currency")

        excluded_tlds = cast(list[str], d.pop("excluded_tlds"))

        registrar_free_transfer_offer = cls(
            all_free=all_free,
            names_left=names_left,
            allowance=allowance,
            ceiling_minor=ceiling_minor,
            ceiling_currency=ceiling_currency,
            excluded_tlds=excluded_tlds,
        )

        registrar_free_transfer_offer.additional_properties = d
        return registrar_free_transfer_offer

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
