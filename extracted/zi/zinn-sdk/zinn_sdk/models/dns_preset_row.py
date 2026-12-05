from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.dns_preset_row_action import DnsPresetRowAction
from ..models.dns_preset_row_result import DnsPresetRowResult
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dns_preset_row_refusal_type_0 import DnsPresetRowRefusalType0


T = TypeVar("T", bound="DnsPresetRow")


@_attrs_define
class DnsPresetRow:
    """
    Attributes:
        type_ (str):
        name (str): Relative to the zone; `@` is the apex.
        value (str):
        action (DnsPresetRowAction):
        reason (str): A refusal key for conflict/blocked, else empty.
        existing (list[str]): For a conflict, the records already at that name.
        priority (int | None | Unset):
        result (DnsPresetRowResult | Unset):
        refusal (DnsPresetRowRefusalType0 | None | Unset):
        detail (str | Unset):
    """

    type_: str
    name: str
    value: str
    action: DnsPresetRowAction
    reason: str
    existing: list[str]
    priority: int | None | Unset = UNSET
    result: DnsPresetRowResult | Unset = UNSET
    refusal: DnsPresetRowRefusalType0 | None | Unset = UNSET
    detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.dns_preset_row_refusal_type_0 import DnsPresetRowRefusalType0  # noqa: PLC0415

        type_ = self.type_

        name = self.name

        value = self.value

        action = self.action.value

        reason = self.reason

        existing = self.existing

        priority: int | None | Unset
        if isinstance(self.priority, Unset):
            priority = UNSET
        else:
            priority = self.priority

        result: str | Unset = UNSET
        if not isinstance(self.result, Unset):
            result = self.result.value

        refusal: dict[str, Any] | None | Unset
        if isinstance(self.refusal, Unset):
            refusal = UNSET
        elif isinstance(self.refusal, DnsPresetRowRefusalType0):
            refusal = self.refusal.to_dict()
        else:
            refusal = self.refusal

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "name": name,
                "value": value,
                "action": action,
                "reason": reason,
                "existing": existing,
            }
        )
        if priority is not UNSET:
            field_dict["priority"] = priority
        if result is not UNSET:
            field_dict["result"] = result
        if refusal is not UNSET:
            field_dict["refusal"] = refusal
        if detail is not UNSET:
            field_dict["detail"] = detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dns_preset_row_refusal_type_0 import DnsPresetRowRefusalType0  # noqa: PLC0415

        d = dict(src_dict)
        type_ = d.pop("type")

        name = d.pop("name")

        value = d.pop("value")

        action = DnsPresetRowAction(d.pop("action"))

        reason = d.pop("reason")

        existing = cast(list[str], d.pop("existing"))

        def _parse_priority(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        priority = _parse_priority(d.pop("priority", UNSET))

        _result = d.pop("result", UNSET)
        result: DnsPresetRowResult | Unset
        if isinstance(_result, Unset):
            result = UNSET
        else:
            result = DnsPresetRowResult(_result)

        def _parse_refusal(data: object) -> DnsPresetRowRefusalType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                refusal_type_0 = DnsPresetRowRefusalType0.from_dict(data)

                return refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(DnsPresetRowRefusalType0 | None | Unset, data)

        refusal = _parse_refusal(d.pop("refusal", UNSET))

        detail = d.pop("detail", UNSET)

        dns_preset_row = cls(
            type_=type_,
            name=name,
            value=value,
            action=action,
            reason=reason,
            existing=existing,
            priority=priority,
            result=result,
            refusal=refusal,
            detail=detail,
        )

        dns_preset_row.additional_properties = d
        return dns_preset_row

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
