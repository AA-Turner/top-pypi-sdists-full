from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_list_quarantined_files_response_200_data_item_site import (
        AdminListQuarantinedFilesResponse200DataItemSite,
    )


T = TypeVar("T", bound="AdminListQuarantinedFilesResponse200DataItem")


@_attrs_define
class AdminListQuarantinedFilesResponse200DataItem:
    """
    Attributes:
        id (UUID):
        site (AdminListQuarantinedFilesResponse200DataItemSite):
        path (str): Where the file WAS, relative to the site's document root.
        signature (str):
        detected_at (datetime.datetime):
        quarantined_at (datetime.datetime):
        quarantine_path (str): Where it is kept now, relative to the account home.
        customer_told (bool): False when the quarantine was applied without telling the customer (owner D57: no e-mail
            and not on their security card).
    """

    id: UUID
    site: AdminListQuarantinedFilesResponse200DataItemSite
    path: str
    signature: str
    detected_at: datetime.datetime
    quarantined_at: datetime.datetime
    quarantine_path: str
    customer_told: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site = self.site.to_dict()

        path = self.path

        signature = self.signature

        detected_at = self.detected_at.isoformat()

        quarantined_at = self.quarantined_at.isoformat()

        quarantine_path = self.quarantine_path

        customer_told = self.customer_told

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site": site,
                "path": path,
                "signature": signature,
                "detected_at": detected_at,
                "quarantined_at": quarantined_at,
                "quarantine_path": quarantine_path,
                "customer_told": customer_told,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_list_quarantined_files_response_200_data_item_site import (
            AdminListQuarantinedFilesResponse200DataItemSite,  # noqa: PLC0415
        )

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site = AdminListQuarantinedFilesResponse200DataItemSite.from_dict(d.pop("site"))

        path = d.pop("path")

        signature = d.pop("signature")

        detected_at = datetime.datetime.fromisoformat(d.pop("detected_at"))

        quarantined_at = datetime.datetime.fromisoformat(d.pop("quarantined_at"))

        quarantine_path = d.pop("quarantine_path")

        customer_told = d.pop("customer_told")

        admin_list_quarantined_files_response_200_data_item = cls(
            id=id,
            site=site,
            path=path,
            signature=signature,
            detected_at=detected_at,
            quarantined_at=quarantined_at,
            quarantine_path=quarantine_path,
            customer_told=customer_told,
        )

        admin_list_quarantined_files_response_200_data_item.additional_properties = d
        return admin_list_quarantined_files_response_200_data_item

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
