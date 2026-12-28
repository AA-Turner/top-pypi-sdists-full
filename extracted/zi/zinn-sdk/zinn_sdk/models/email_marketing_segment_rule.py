from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_segment_rule_field import EmailMarketingSegmentRuleField
from ..models.email_marketing_segment_rule_op import EmailMarketingSegmentRuleOp
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingSegmentRule")


@_attrs_define
class EmailMarketingSegmentRule:
    """One rule. `opened` / `clicked` / `added` take a number of days (1-3650) with `within` or `not_within`; `language` a
    language code (`ar` also matches `ar-SA`); `status` a contact status; `tag` / `list` an id; `consent` a channel
    (`email`, `sms`, `whatsapp`); `attribute` a custom field `key` with `is`, `is_not` or `contains`. A segment naming a
    tag or list that no longer exists matches nobody.

        Attributes:
            field (EmailMarketingSegmentRuleField):
            op (EmailMarketingSegmentRuleOp):
            value (str):
            key (str | Unset): `attribute` only: the custom field name, exactly as the contacts carry it.
    """

    field: EmailMarketingSegmentRuleField
    op: EmailMarketingSegmentRuleOp
    value: str
    key: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field = self.field.value

        op = self.op.value

        value = self.value

        key = self.key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "field": field,
                "op": op,
                "value": value,
            }
        )
        if key is not UNSET:
            field_dict["key"] = key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field = EmailMarketingSegmentRuleField(d.pop("field"))

        op = EmailMarketingSegmentRuleOp(d.pop("op"))

        value = d.pop("value")

        key = d.pop("key", UNSET)

        email_marketing_segment_rule = cls(
            field=field,
            op=op,
            value=value,
            key=key,
        )

        email_marketing_segment_rule.additional_properties = d
        return email_marketing_segment_rule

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
