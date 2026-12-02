from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.adhoc_charge import AdhocCharge
    from ..models.adhoc_unpaid_total import AdhocUnpaidTotal
    from ..models.list_adhoc_charges_response_200_org_names import ListAdhocChargesResponse200OrgNames


T = TypeVar("T", bound="ListAdhocChargesResponse200")


@_attrs_define
class ListAdhocChargesResponse200:
    """
    Attributes:
        data (list[AdhocCharge]):
        total (int):
        statuses (list[str]): Every status the filter accepts, for the screen's tabs.
        recurrences (list[str]): Every cadence the platform bills on, for the form's picker.
        unpaid (list[AdhocUnpaidTotal]): Outstanding ad-hoc money, one row per currency. Never summed across currencies.
        org_names (ListAdhocChargesResponse200OrgNames): {org_id: name} for the rows on this page — a UUID is not a
            customer.
    """

    data: list[AdhocCharge]
    total: int
    statuses: list[str]
    recurrences: list[str]
    unpaid: list[AdhocUnpaidTotal]
    org_names: ListAdhocChargesResponse200OrgNames
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        statuses = self.statuses

        recurrences = self.recurrences

        unpaid = []
        for unpaid_item_data in self.unpaid:
            unpaid_item = unpaid_item_data.to_dict()
            unpaid.append(unpaid_item)

        org_names = self.org_names.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "statuses": statuses,
                "recurrences": recurrences,
                "unpaid": unpaid,
                "org_names": org_names,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.adhoc_charge import AdhocCharge  # noqa: PLC0415
        from ..models.adhoc_unpaid_total import AdhocUnpaidTotal  # noqa: PLC0415
        from ..models.list_adhoc_charges_response_200_org_names import ListAdhocChargesResponse200OrgNames  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdhocCharge.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        statuses = cast(list[str], d.pop("statuses"))

        recurrences = cast(list[str], d.pop("recurrences"))

        unpaid = []
        _unpaid = d.pop("unpaid")
        for unpaid_item_data in _unpaid:
            unpaid_item = AdhocUnpaidTotal.from_dict(unpaid_item_data)

            unpaid.append(unpaid_item)

        org_names = ListAdhocChargesResponse200OrgNames.from_dict(d.pop("org_names"))

        list_adhoc_charges_response_200 = cls(
            data=data,
            total=total,
            statuses=statuses,
            recurrences=recurrences,
            unpaid=unpaid,
            org_names=org_names,
        )

        list_adhoc_charges_response_200.additional_properties = d
        return list_adhoc_charges_response_200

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
