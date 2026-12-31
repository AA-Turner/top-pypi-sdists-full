from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mail_deliverability_wrong_records_item_action import MailDeliverabilityWrongRecordsItemAction

T = TypeVar("T", bound="MailDeliverabilityWrongRecordsItem")


@_attrs_define
class MailDeliverabilityWrongRecordsItem:
    """
    Attributes:
        action (MailDeliverabilityWrongRecordsItemAction):
        type_ (str):
        name (str):
        found (str): Empty when nothing is published there.
        value (str):
    """

    action: MailDeliverabilityWrongRecordsItemAction
    type_: str
    name: str
    found: str
    value: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        type_ = self.type_

        name = self.name

        found = self.found

        value = self.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "type": type_,
                "name": name,
                "found": found,
                "value": value,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = MailDeliverabilityWrongRecordsItemAction(d.pop("action"))

        type_ = d.pop("type")

        name = d.pop("name")

        found = d.pop("found")

        value = d.pop("value")

        mail_deliverability_wrong_records_item = cls(
            action=action,
            type_=type_,
            name=name,
            found=found,
            value=value,
        )

        mail_deliverability_wrong_records_item.additional_properties = d
        return mail_deliverability_wrong_records_item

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
