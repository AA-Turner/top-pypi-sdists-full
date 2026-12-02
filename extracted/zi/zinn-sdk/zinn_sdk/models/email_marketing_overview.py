from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_overview_contacts_by_status import EmailMarketingOverviewContactsByStatus


T = TypeVar("T", bound="EmailMarketingOverview")


@_attrs_define
class EmailMarketingOverview:
    """
    Attributes:
        open_ (bool):
        contacts_by_status (EmailMarketingOverviewContactsByStatus):
        sender_count (int):
        max_import_rows (int):
    """

    open_: bool
    contacts_by_status: EmailMarketingOverviewContactsByStatus
    sender_count: int
    max_import_rows: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        open_ = self.open_

        contacts_by_status = self.contacts_by_status.to_dict()

        sender_count = self.sender_count

        max_import_rows = self.max_import_rows

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "open": open_,
                "contacts_by_status": contacts_by_status,
                "sender_count": sender_count,
                "max_import_rows": max_import_rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_overview_contacts_by_status import EmailMarketingOverviewContactsByStatus  # noqa: PLC0415

        d = dict(src_dict)
        open_ = d.pop("open")

        contacts_by_status = EmailMarketingOverviewContactsByStatus.from_dict(d.pop("contacts_by_status"))

        sender_count = d.pop("sender_count")

        max_import_rows = d.pop("max_import_rows")

        email_marketing_overview = cls(
            open_=open_,
            contacts_by_status=contacts_by_status,
            sender_count=sender_count,
            max_import_rows=max_import_rows,
        )

        email_marketing_overview.additional_properties = d
        return email_marketing_overview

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
