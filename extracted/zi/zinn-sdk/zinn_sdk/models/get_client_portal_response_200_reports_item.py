from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetClientPortalResponse200ReportsItem")


@_attrs_define
class GetClientPortalResponse200ReportsItem:
    """
    Attributes:
        id (str):
        client_name (str):
        period_start (str):
        period_end (str):
        created_at (str | Unset):
        provider (str | Unset):
        view_url (None | str | Unset):
    """

    id: str
    client_name: str
    period_start: str
    period_end: str
    created_at: str | Unset = UNSET
    provider: str | Unset = UNSET
    view_url: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        client_name = self.client_name

        period_start = self.period_start

        period_end = self.period_end

        created_at = self.created_at

        provider = self.provider

        view_url: None | str | Unset
        if isinstance(self.view_url, Unset):
            view_url = UNSET
        else:
            view_url = self.view_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "client_name": client_name,
                "period_start": period_start,
                "period_end": period_end,
            }
        )
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if provider is not UNSET:
            field_dict["provider"] = provider
        if view_url is not UNSET:
            field_dict["view_url"] = view_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        client_name = d.pop("client_name")

        period_start = d.pop("period_start")

        period_end = d.pop("period_end")

        created_at = d.pop("created_at", UNSET)

        provider = d.pop("provider", UNSET)

        def _parse_view_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        view_url = _parse_view_url(d.pop("view_url", UNSET))

        get_client_portal_response_200_reports_item = cls(
            id=id,
            client_name=client_name,
            period_start=period_start,
            period_end=period_end,
            created_at=created_at,
            provider=provider,
            view_url=view_url,
        )

        get_client_portal_response_200_reports_item.additional_properties = d
        return get_client_portal_response_200_reports_item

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
