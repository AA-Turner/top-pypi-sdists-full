from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.aged_domain_order_staff_checks_item_stage import AgedDomainOrderStaffChecksItemStage
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgedDomainOrderStaffChecksItem")


@_attrs_define
class AgedDomainOrderStaffChecksItem:
    """
    Attributes:
        at (datetime.datetime | Unset):
        stage (AgedDomainOrderStaffChecksItemStage | Unset):
        state (str | Unset):
        price_minor (int | None | Unset):
    """

    at: datetime.datetime | Unset = UNSET
    stage: AgedDomainOrderStaffChecksItemStage | Unset = UNSET
    state: str | Unset = UNSET
    price_minor: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        stage: str | Unset = UNSET
        if not isinstance(self.stage, Unset):
            stage = self.stage.value

        state = self.state

        price_minor: int | None | Unset
        if isinstance(self.price_minor, Unset):
            price_minor = UNSET
        else:
            price_minor = self.price_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if at is not UNSET:
            field_dict["at"] = at
        if stage is not UNSET:
            field_dict["stage"] = stage
        if state is not UNSET:
            field_dict["state"] = state
        if price_minor is not UNSET:
            field_dict["price_minor"] = price_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        _stage = d.pop("stage", UNSET)
        stage: AgedDomainOrderStaffChecksItemStage | Unset
        if isinstance(_stage, Unset):
            stage = UNSET
        else:
            stage = AgedDomainOrderStaffChecksItemStage(_stage)

        state = d.pop("state", UNSET)

        def _parse_price_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        price_minor = _parse_price_minor(d.pop("price_minor", UNSET))

        aged_domain_order_staff_checks_item = cls(
            at=at,
            stage=stage,
            state=state,
            price_minor=price_minor,
        )

        aged_domain_order_staff_checks_item.additional_properties = d
        return aged_domain_order_staff_checks_item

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
