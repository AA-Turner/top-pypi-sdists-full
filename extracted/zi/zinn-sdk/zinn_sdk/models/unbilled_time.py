from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.unbilled_time_billing_target import UnbilledTimeBillingTarget
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.unbilled_bucket import UnbilledBucket


T = TypeVar("T", bound="UnbilledTime")


@_attrs_define
class UnbilledTime:
    """
    Attributes:
        data (list[UnbilledBucket]):
        can_bill (bool): Whether the agency invoicing suite is reachable at all. Told to the console rather than
            discovered by pressing the button, so it never offers a Bill-now that can only refuse.
        billing_target (UnbilledTimeBillingTarget | Unset): Where Bill now sends the work. `platform_checkout` only for
            Zinn Digital®'s own organisation, whose client work is billed on Zinn®'s checkout (docs/670 §3).
        can_start_from_quote (bool | Unset): Whether this caller may list quote requests and start projects from them
            here — the issuer organisation AND the same `quotes.manage` staff permission the admin queue requires.
        can_manage_checkout_bills (bool | Unset): Whether this caller may send and void checkout bills here — the issuer
            organisation AND the same `billing.entitlement.manage` staff permission the admin console requires.
    """

    data: list[UnbilledBucket]
    can_bill: bool
    billing_target: UnbilledTimeBillingTarget | Unset = UNSET
    can_start_from_quote: bool | Unset = UNSET
    can_manage_checkout_bills: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        can_bill = self.can_bill

        billing_target: str | Unset = UNSET
        if not isinstance(self.billing_target, Unset):
            billing_target = self.billing_target.value

        can_start_from_quote = self.can_start_from_quote

        can_manage_checkout_bills = self.can_manage_checkout_bills

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "can_bill": can_bill,
            }
        )
        if billing_target is not UNSET:
            field_dict["billing_target"] = billing_target
        if can_start_from_quote is not UNSET:
            field_dict["can_start_from_quote"] = can_start_from_quote
        if can_manage_checkout_bills is not UNSET:
            field_dict["can_manage_checkout_bills"] = can_manage_checkout_bills

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.unbilled_bucket import UnbilledBucket  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = UnbilledBucket.from_dict(data_item_data)

            data.append(data_item)

        can_bill = d.pop("can_bill")

        _billing_target = d.pop("billing_target", UNSET)
        billing_target: UnbilledTimeBillingTarget | Unset
        if isinstance(_billing_target, Unset):
            billing_target = UNSET
        else:
            billing_target = UnbilledTimeBillingTarget(_billing_target)

        can_start_from_quote = d.pop("can_start_from_quote", UNSET)

        can_manage_checkout_bills = d.pop("can_manage_checkout_bills", UNSET)

        unbilled_time = cls(
            data=data,
            can_bill=can_bill,
            billing_target=billing_target,
            can_start_from_quote=can_start_from_quote,
            can_manage_checkout_bills=can_manage_checkout_bills,
        )

        unbilled_time.additional_properties = d
        return unbilled_time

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
