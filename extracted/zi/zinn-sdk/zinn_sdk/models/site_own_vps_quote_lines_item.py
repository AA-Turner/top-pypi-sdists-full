from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_own_vps_quote_lines_item_kind import SiteOwnVpsQuoteLinesItemKind

T = TypeVar("T", bound="SiteOwnVpsQuoteLinesItem")


@_attrs_define
class SiteOwnVpsQuoteLinesItem:
    """
    Attributes:
        kind (SiteOwnVpsQuoteLinesItemKind):
        name (str):
        plan_code (str):
        extra_code (str):
        amount_minor (int):
        interval (str):
    """

    kind: SiteOwnVpsQuoteLinesItemKind
    name: str
    plan_code: str
    extra_code: str
    amount_minor: int
    interval: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        name = self.name

        plan_code = self.plan_code

        extra_code = self.extra_code

        amount_minor = self.amount_minor

        interval = self.interval

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "name": name,
                "plan_code": plan_code,
                "extra_code": extra_code,
                "amount_minor": amount_minor,
                "interval": interval,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SiteOwnVpsQuoteLinesItemKind(d.pop("kind"))

        name = d.pop("name")

        plan_code = d.pop("plan_code")

        extra_code = d.pop("extra_code")

        amount_minor = d.pop("amount_minor")

        interval = d.pop("interval")

        site_own_vps_quote_lines_item = cls(
            kind=kind,
            name=name,
            plan_code=plan_code,
            extra_code=extra_code,
            amount_minor=amount_minor,
            interval=interval,
        )

        site_own_vps_quote_lines_item.additional_properties = d
        return site_own_vps_quote_lines_item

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
