from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.code_care_choose_result_switch import CodeCareChooseResultSwitch


T = TypeVar("T", bound="CodeCareChooseResult")


@_attrs_define
class CodeCareChooseResult:
    """
    Attributes:
        tier (str):
        scheduled (bool): True when a downgrade was set for the renewal.
        switch (CodeCareChooseResultSwitch | Unset):
        purchase_id (UUID | Unset):
        status (str | Unset):
        amount_minor (int | Unset):
        currency (str | Unset):
    """

    tier: str
    scheduled: bool
    switch: CodeCareChooseResultSwitch | Unset = UNSET
    purchase_id: UUID | Unset = UNSET
    status: str | Unset = UNSET
    amount_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier

        scheduled = self.scheduled

        switch: dict[str, Any] | Unset = UNSET
        if not isinstance(self.switch, Unset):
            switch = self.switch.to_dict()

        purchase_id: str | Unset = UNSET
        if not isinstance(self.purchase_id, Unset):
            purchase_id = str(self.purchase_id)

        status = self.status

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tier": tier,
                "scheduled": scheduled,
            }
        )
        if switch is not UNSET:
            field_dict["switch"] = switch
        if purchase_id is not UNSET:
            field_dict["purchase_id"] = purchase_id
        if status is not UNSET:
            field_dict["status"] = status
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.code_care_choose_result_switch import CodeCareChooseResultSwitch  # noqa: PLC0415

        d = dict(src_dict)
        tier = d.pop("tier")

        scheduled = d.pop("scheduled")

        _switch = d.pop("switch", UNSET)
        switch: CodeCareChooseResultSwitch | Unset
        if isinstance(_switch, Unset):
            switch = UNSET
        else:
            switch = CodeCareChooseResultSwitch.from_dict(_switch)

        _purchase_id = d.pop("purchase_id", UNSET)
        purchase_id: UUID | Unset
        if isinstance(_purchase_id, Unset):
            purchase_id = UNSET
        else:
            purchase_id = UUID(_purchase_id)

        status = d.pop("status", UNSET)

        amount_minor = d.pop("amount_minor", UNSET)

        currency = d.pop("currency", UNSET)

        code_care_choose_result = cls(
            tier=tier,
            scheduled=scheduled,
            switch=switch,
            purchase_id=purchase_id,
            status=status,
            amount_minor=amount_minor,
            currency=currency,
        )

        code_care_choose_result.additional_properties = d
        return code_care_choose_result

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
