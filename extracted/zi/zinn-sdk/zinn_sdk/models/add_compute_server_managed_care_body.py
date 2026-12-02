from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AddComputeServerManagedCareBody")


@_attrs_define
class AddComputeServerManagedCareBody:
    """
    Attributes:
        currency (str | Unset): Optional and only CHECKED: care is priced in the machine's billed currency; a value
            naming another is refused `422` (`refusal.compute.addOnBilledInOtherCurrency`), never converted.
    """

    currency: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency", UNSET)

        add_compute_server_managed_care_body = cls(
            currency=currency,
        )

        return add_compute_server_managed_care_body
