from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.outbound_mail_state_providers_item_fields_item import OutboundMailStateProvidersItemFieldsItem


T = TypeVar("T", bound="OutboundMailStateProvidersItem")


@_attrs_define
class OutboundMailStateProvidersItem:
    """
    Attributes:
        value (str):
        label (str):
        credential_label (str): What to call the secret on the form - "SMTP password" for SMTP, "Postmark server token"
            for Postmark. A field labelled wrongly is a support ticket.
        fields (list[OutboundMailStateProvidersItemFieldsItem]):
    """

    value: str
    label: str
    credential_label: str
    fields: list[OutboundMailStateProvidersItemFieldsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value

        label = self.label

        credential_label = self.credential_label

        fields = []
        for fields_item_data in self.fields:
            fields_item = fields_item_data.to_dict()
            fields.append(fields_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "label": label,
                "credential_label": credential_label,
                "fields": fields,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.outbound_mail_state_providers_item_fields_item import OutboundMailStateProvidersItemFieldsItem  # noqa: PLC0415

        d = dict(src_dict)
        value = d.pop("value")

        label = d.pop("label")

        credential_label = d.pop("credential_label")

        fields = []
        _fields = d.pop("fields")
        for fields_item_data in _fields:
            fields_item = OutboundMailStateProvidersItemFieldsItem.from_dict(fields_item_data)

            fields.append(fields_item)

        outbound_mail_state_providers_item = cls(
            value=value,
            label=label,
            credential_label=credential_label,
            fields=fields,
        )

        outbound_mail_state_providers_item.additional_properties = d
        return outbound_mail_state_providers_item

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
