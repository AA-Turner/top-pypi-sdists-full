from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminBusinessLiveSummaryHostingFunnelsRowsItem")


@_attrs_define
class AdminBusinessLiveSummaryHostingFunnelsRowsItem:
    """
    Attributes:
        product (str):
        name (str):
        visits (int | None):
        checkout_started (int | None):
        checkout_abandoned (int | None):
        trials (int):
        activated (int):
        paid (int):
    """

    product: str
    name: str
    visits: int | None
    checkout_started: int | None
    checkout_abandoned: int | None
    trials: int
    activated: int
    paid: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product = self.product

        name = self.name

        visits: int | None
        visits = self.visits

        checkout_started: int | None
        checkout_started = self.checkout_started

        checkout_abandoned: int | None
        checkout_abandoned = self.checkout_abandoned

        trials = self.trials

        activated = self.activated

        paid = self.paid

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product": product,
                "name": name,
                "visits": visits,
                "checkout_started": checkout_started,
                "checkout_abandoned": checkout_abandoned,
                "trials": trials,
                "activated": activated,
                "paid": paid,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product = d.pop("product")

        name = d.pop("name")

        def _parse_visits(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        visits = _parse_visits(d.pop("visits"))

        def _parse_checkout_started(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        checkout_started = _parse_checkout_started(d.pop("checkout_started"))

        def _parse_checkout_abandoned(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        checkout_abandoned = _parse_checkout_abandoned(d.pop("checkout_abandoned"))

        trials = d.pop("trials")

        activated = d.pop("activated")

        paid = d.pop("paid")

        admin_business_live_summary_hosting_funnels_rows_item = cls(
            product=product,
            name=name,
            visits=visits,
            checkout_started=checkout_started,
            checkout_abandoned=checkout_abandoned,
            trials=trials,
            activated=activated,
            paid=paid,
        )

        admin_business_live_summary_hosting_funnels_rows_item.additional_properties = d
        return admin_business_live_summary_hosting_funnels_rows_item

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
