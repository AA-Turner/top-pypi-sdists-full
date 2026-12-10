from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_import_create_basis import EmailMarketingImportCreateBasis
from ..models.email_marketing_import_create_channels_item import EmailMarketingImportCreateChannelsItem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_import_row import EmailMarketingImportRow


T = TypeVar("T", bound="EmailMarketingImportCreate")


@_attrs_define
class EmailMarketingImportCreate:
    """
    Attributes:
        basis (EmailMarketingImportCreateBasis):
        attestation (str): How these people agreed to receive the customer's emails.
        contacts (list[EmailMarketingImportRow]):
        source_name (str | Unset):
        tags (list[str] | Unset): Tags put on every contact in this file (created when new; case-blind).
        channels (list[EmailMarketingImportCreateChannelsItem] | Unset): What these people agreed to receive. Consent is
            recorded per channel; SMS and WhatsApp consent is only recorded for contacts with a phone number. Defaults to
            email.
    """

    basis: EmailMarketingImportCreateBasis
    attestation: str
    contacts: list[EmailMarketingImportRow]
    source_name: str | Unset = UNSET
    tags: list[str] | Unset = UNSET
    channels: list[EmailMarketingImportCreateChannelsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        basis = self.basis.value

        attestation = self.attestation

        contacts = []
        for contacts_item_data in self.contacts:
            contacts_item = contacts_item_data.to_dict()
            contacts.append(contacts_item)

        source_name = self.source_name

        tags: list[str] | Unset = UNSET
        if not isinstance(self.tags, Unset):
            tags = self.tags

        channels: list[str] | Unset = UNSET
        if not isinstance(self.channels, Unset):
            channels = []
            for channels_item_data in self.channels:
                channels_item = channels_item_data.value
                channels.append(channels_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "basis": basis,
                "attestation": attestation,
                "contacts": contacts,
            }
        )
        if source_name is not UNSET:
            field_dict["source_name"] = source_name
        if tags is not UNSET:
            field_dict["tags"] = tags
        if channels is not UNSET:
            field_dict["channels"] = channels

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_import_row import EmailMarketingImportRow  # noqa: PLC0415

        d = dict(src_dict)
        basis = EmailMarketingImportCreateBasis(d.pop("basis"))

        attestation = d.pop("attestation")

        contacts = []
        _contacts = d.pop("contacts")
        for contacts_item_data in _contacts:
            contacts_item = EmailMarketingImportRow.from_dict(contacts_item_data)

            contacts.append(contacts_item)

        source_name = d.pop("source_name", UNSET)

        tags = cast(list[str], d.pop("tags", UNSET))

        _channels = d.pop("channels", UNSET)
        channels: list[EmailMarketingImportCreateChannelsItem] | Unset = UNSET
        if _channels is not UNSET:
            channels = []
            for channels_item_data in _channels:
                channels_item = EmailMarketingImportCreateChannelsItem(channels_item_data)

                channels.append(channels_item)

        email_marketing_import_create = cls(
            basis=basis,
            attestation=attestation,
            contacts=contacts,
            source_name=source_name,
            tags=tags,
            channels=channels,
        )

        email_marketing_import_create.additional_properties = d
        return email_marketing_import_create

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
