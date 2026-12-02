from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.expiring_domain import ExpiringDomain


T = TypeVar("T", bound="ExpiringDomainPage")


@_attrs_define
class ExpiringDomainPage:
    """
    Attributes:
        items (list[ExpiringDomain]):
        window_days (int):
        total (int): Domains in the window across the whole estate. Returned beside `items` so a truncated page is
            distinguishable from a small estate — two states that render identically when only the page is reported.
        at_risk_on_page (int): How many rows **on this page** carry `at_risk`. Named for the page rather than the estate
            on purpose: a page figure read as an estate figure is how "nothing is at risk" becomes a false all-clear.
        unknown_expiry_count (int | Unset): Live domains with NO known term end. They cannot appear in any window, so
            this is stated beside the window rather than silently omitted — "nothing to do" and "could not see" must not
            render the same (W39-U, 2026-09-05).
        unknown_expiry_fqdns (list[str] | Unset): The first 50 of them, by name, so the record can be fixed.
    """

    items: list[ExpiringDomain]
    window_days: int
    total: int
    at_risk_on_page: int
    unknown_expiry_count: int | Unset = UNSET
    unknown_expiry_fqdns: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        window_days = self.window_days

        total = self.total

        at_risk_on_page = self.at_risk_on_page

        unknown_expiry_count = self.unknown_expiry_count

        unknown_expiry_fqdns: list[str] | Unset = UNSET
        if not isinstance(self.unknown_expiry_fqdns, Unset):
            unknown_expiry_fqdns = self.unknown_expiry_fqdns

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "window_days": window_days,
                "total": total,
                "at_risk_on_page": at_risk_on_page,
            }
        )
        if unknown_expiry_count is not UNSET:
            field_dict["unknown_expiry_count"] = unknown_expiry_count
        if unknown_expiry_fqdns is not UNSET:
            field_dict["unknown_expiry_fqdns"] = unknown_expiry_fqdns

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.expiring_domain import ExpiringDomain  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = ExpiringDomain.from_dict(items_item_data)

            items.append(items_item)

        window_days = d.pop("window_days")

        total = d.pop("total")

        at_risk_on_page = d.pop("at_risk_on_page")

        unknown_expiry_count = d.pop("unknown_expiry_count", UNSET)

        unknown_expiry_fqdns = cast(list[str], d.pop("unknown_expiry_fqdns", UNSET))

        expiring_domain_page = cls(
            items=items,
            window_days=window_days,
            total=total,
            at_risk_on_page=at_risk_on_page,
            unknown_expiry_count=unknown_expiry_count,
            unknown_expiry_fqdns=unknown_expiry_fqdns,
        )

        expiring_domain_page.additional_properties = d
        return expiring_domain_page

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
