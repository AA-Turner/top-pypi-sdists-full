from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_message_create_attachments_item import MarketplaceMessageCreateAttachmentsItem


T = TypeVar("T", bound="MarketplaceMessageCreate")


@_attrs_define
class MarketplaceMessageCreate:
    """
    Attributes:
        body (str):
        locale (str | Unset):
        attachments (list[MarketplaceMessageCreateAttachmentsItem] | Unset): Refused entirely on a pre-sales thread: an
            attachment bypasses text scanning and we have no OCR, so on the one surface where nobody has paid there are no
            files.
    """

    body: str
    locale: str | Unset = UNSET
    attachments: list[MarketplaceMessageCreateAttachmentsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        body = self.body

        locale = self.locale

        attachments: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.attachments, Unset):
            attachments = []
            for attachments_item_data in self.attachments:
                attachments_item = attachments_item_data.to_dict()
                attachments.append(attachments_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "body": body,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if attachments is not UNSET:
            field_dict["attachments"] = attachments

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_message_create_attachments_item import MarketplaceMessageCreateAttachmentsItem  # noqa: PLC0415

        d = dict(src_dict)
        body = d.pop("body")

        locale = d.pop("locale", UNSET)

        _attachments = d.pop("attachments", UNSET)
        attachments: list[MarketplaceMessageCreateAttachmentsItem] | Unset = UNSET
        if _attachments is not UNSET:
            attachments = []
            for attachments_item_data in _attachments:
                attachments_item = MarketplaceMessageCreateAttachmentsItem.from_dict(attachments_item_data)

                attachments.append(attachments_item)

        marketplace_message_create = cls(
            body=body,
            locale=locale,
            attachments=attachments,
        )

        marketplace_message_create.additional_properties = d
        return marketplace_message_create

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
