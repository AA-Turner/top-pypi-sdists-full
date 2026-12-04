from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_connect_snippet_lead_response_202_status import (
    EmailMarketingConnectSnippetLeadResponse202Status,
)

T = TypeVar("T", bound="EmailMarketingConnectSnippetLeadResponse202")


@_attrs_define
class EmailMarketingConnectSnippetLeadResponse202:
    """
    Attributes:
        status (EmailMarketingConnectSnippetLeadResponse202Status):
    """

    status: EmailMarketingConnectSnippetLeadResponse202Status
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = EmailMarketingConnectSnippetLeadResponse202Status(d.pop("status"))

        email_marketing_connect_snippet_lead_response_202 = cls(
            status=status,
        )

        email_marketing_connect_snippet_lead_response_202.additional_properties = d
        return email_marketing_connect_snippet_lead_response_202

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
