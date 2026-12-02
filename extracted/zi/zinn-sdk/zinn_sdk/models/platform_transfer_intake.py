from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform_transfer_intake_target_mode import PlatformTransferIntakeTargetMode
from ..models.transfer_access_method import TransferAccessMethod
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.platform_transfer_store_credentials import PlatformTransferStoreCredentials


T = TypeVar("T", bound="PlatformTransferIntake")


@_attrs_define
class PlatformTransferIntake:
    """
    Attributes:
        source_url (str | Unset):
        source_access_method (TransferAccessMethod | Unset):
        source_credentials (PlatformTransferStoreCredentials | Unset): Write-only. Stored in the secrets vault; never
            returned by any customer endpoint.
        target_mode (PlatformTransferIntakeTargetMode | Unset):
        target_url (str | Unset):
        target_access_method (TransferAccessMethod | Unset):
        target_credentials (PlatformTransferStoreCredentials | Unset): Write-only. Stored in the secrets vault; never
            returned by any customer endpoint.
        contact_name (str | Unset):
        contact_email (str | Unset):
        contact_phone (str | Unset):
        preferred_start_date (datetime.date | None | Unset):
        preferred_window (str | Unset):
        customer_note (str | Unset):
    """

    source_url: str | Unset = UNSET
    source_access_method: TransferAccessMethod | Unset = UNSET
    source_credentials: PlatformTransferStoreCredentials | Unset = UNSET
    target_mode: PlatformTransferIntakeTargetMode | Unset = UNSET
    target_url: str | Unset = UNSET
    target_access_method: TransferAccessMethod | Unset = UNSET
    target_credentials: PlatformTransferStoreCredentials | Unset = UNSET
    contact_name: str | Unset = UNSET
    contact_email: str | Unset = UNSET
    contact_phone: str | Unset = UNSET
    preferred_start_date: datetime.date | None | Unset = UNSET
    preferred_window: str | Unset = UNSET
    customer_note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_url = self.source_url

        source_access_method: str | Unset = UNSET
        if not isinstance(self.source_access_method, Unset):
            source_access_method = self.source_access_method.value

        source_credentials: dict[str, Any] | Unset = UNSET
        if not isinstance(self.source_credentials, Unset):
            source_credentials = self.source_credentials.to_dict()

        target_mode: str | Unset = UNSET
        if not isinstance(self.target_mode, Unset):
            target_mode = self.target_mode.value

        target_url = self.target_url

        target_access_method: str | Unset = UNSET
        if not isinstance(self.target_access_method, Unset):
            target_access_method = self.target_access_method.value

        target_credentials: dict[str, Any] | Unset = UNSET
        if not isinstance(self.target_credentials, Unset):
            target_credentials = self.target_credentials.to_dict()

        contact_name = self.contact_name

        contact_email = self.contact_email

        contact_phone = self.contact_phone

        preferred_start_date: None | str | Unset
        if isinstance(self.preferred_start_date, Unset):
            preferred_start_date = UNSET
        elif isinstance(self.preferred_start_date, datetime.date):
            preferred_start_date = self.preferred_start_date.isoformat()
        else:
            preferred_start_date = self.preferred_start_date

        preferred_window = self.preferred_window

        customer_note = self.customer_note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if source_url is not UNSET:
            field_dict["source_url"] = source_url
        if source_access_method is not UNSET:
            field_dict["source_access_method"] = source_access_method
        if source_credentials is not UNSET:
            field_dict["source_credentials"] = source_credentials
        if target_mode is not UNSET:
            field_dict["target_mode"] = target_mode
        if target_url is not UNSET:
            field_dict["target_url"] = target_url
        if target_access_method is not UNSET:
            field_dict["target_access_method"] = target_access_method
        if target_credentials is not UNSET:
            field_dict["target_credentials"] = target_credentials
        if contact_name is not UNSET:
            field_dict["contact_name"] = contact_name
        if contact_email is not UNSET:
            field_dict["contact_email"] = contact_email
        if contact_phone is not UNSET:
            field_dict["contact_phone"] = contact_phone
        if preferred_start_date is not UNSET:
            field_dict["preferred_start_date"] = preferred_start_date
        if preferred_window is not UNSET:
            field_dict["preferred_window"] = preferred_window
        if customer_note is not UNSET:
            field_dict["customer_note"] = customer_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.platform_transfer_store_credentials import PlatformTransferStoreCredentials  # noqa: PLC0415

        d = dict(src_dict)
        source_url = d.pop("source_url", UNSET)

        _source_access_method = d.pop("source_access_method", UNSET)
        source_access_method: TransferAccessMethod | Unset
        if isinstance(_source_access_method, Unset):
            source_access_method = UNSET
        else:
            source_access_method = TransferAccessMethod(_source_access_method)

        _source_credentials = d.pop("source_credentials", UNSET)
        source_credentials: PlatformTransferStoreCredentials | Unset
        if isinstance(_source_credentials, Unset):
            source_credentials = UNSET
        else:
            source_credentials = PlatformTransferStoreCredentials.from_dict(_source_credentials)

        _target_mode = d.pop("target_mode", UNSET)
        target_mode: PlatformTransferIntakeTargetMode | Unset
        if isinstance(_target_mode, Unset):
            target_mode = UNSET
        else:
            target_mode = PlatformTransferIntakeTargetMode(_target_mode)

        target_url = d.pop("target_url", UNSET)

        _target_access_method = d.pop("target_access_method", UNSET)
        target_access_method: TransferAccessMethod | Unset
        if isinstance(_target_access_method, Unset):
            target_access_method = UNSET
        else:
            target_access_method = TransferAccessMethod(_target_access_method)

        _target_credentials = d.pop("target_credentials", UNSET)
        target_credentials: PlatformTransferStoreCredentials | Unset
        if isinstance(_target_credentials, Unset):
            target_credentials = UNSET
        else:
            target_credentials = PlatformTransferStoreCredentials.from_dict(_target_credentials)

        contact_name = d.pop("contact_name", UNSET)

        contact_email = d.pop("contact_email", UNSET)

        contact_phone = d.pop("contact_phone", UNSET)

        def _parse_preferred_start_date(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                preferred_start_date_type_0 = datetime.date.fromisoformat(data)

                return preferred_start_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        preferred_start_date = _parse_preferred_start_date(d.pop("preferred_start_date", UNSET))

        preferred_window = d.pop("preferred_window", UNSET)

        customer_note = d.pop("customer_note", UNSET)

        platform_transfer_intake = cls(
            source_url=source_url,
            source_access_method=source_access_method,
            source_credentials=source_credentials,
            target_mode=target_mode,
            target_url=target_url,
            target_access_method=target_access_method,
            target_credentials=target_credentials,
            contact_name=contact_name,
            contact_email=contact_email,
            contact_phone=contact_phone,
            preferred_start_date=preferred_start_date,
            preferred_window=preferred_window,
            customer_note=customer_note,
        )

        platform_transfer_intake.additional_properties = d
        return platform_transfer_intake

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
