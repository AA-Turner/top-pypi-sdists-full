from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_connect_request_method import SeoConnectRequestMethod

T = TypeVar("T", bound="SeoConnectRequest")


@_attrs_define
class SeoConnectRequest:
    """
    Attributes:
        user_code (str):
        site_url (str):
        site_host (str):
        plugin_version (str):
        method (SeoConnectRequestMethod):
        expires_in (int):
        suggested_org_id (None | UUID):
        approvable_org_ids (list[UUID]):
    """

    user_code: str
    site_url: str
    site_host: str
    plugin_version: str
    method: SeoConnectRequestMethod
    expires_in: int
    suggested_org_id: None | UUID
    approvable_org_ids: list[UUID]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        user_code = self.user_code

        site_url = self.site_url

        site_host = self.site_host

        plugin_version = self.plugin_version

        method = self.method.value

        expires_in = self.expires_in

        suggested_org_id: None | str
        if isinstance(self.suggested_org_id, UUID):
            suggested_org_id = str(self.suggested_org_id)
        else:
            suggested_org_id = self.suggested_org_id

        approvable_org_ids = []
        for approvable_org_ids_item_data in self.approvable_org_ids:
            approvable_org_ids_item = str(approvable_org_ids_item_data)
            approvable_org_ids.append(approvable_org_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "user_code": user_code,
                "site_url": site_url,
                "site_host": site_host,
                "plugin_version": plugin_version,
                "method": method,
                "expires_in": expires_in,
                "suggested_org_id": suggested_org_id,
                "approvable_org_ids": approvable_org_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        user_code = d.pop("user_code")

        site_url = d.pop("site_url")

        site_host = d.pop("site_host")

        plugin_version = d.pop("plugin_version")

        method = SeoConnectRequestMethod(d.pop("method"))

        expires_in = d.pop("expires_in")

        def _parse_suggested_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                suggested_org_id_type_0 = UUID(data)

                return suggested_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        suggested_org_id = _parse_suggested_org_id(d.pop("suggested_org_id"))

        approvable_org_ids = []
        _approvable_org_ids = d.pop("approvable_org_ids")
        for approvable_org_ids_item_data in _approvable_org_ids:
            approvable_org_ids_item = UUID(approvable_org_ids_item_data)

            approvable_org_ids.append(approvable_org_ids_item)

        seo_connect_request = cls(
            user_code=user_code,
            site_url=site_url,
            site_host=site_host,
            plugin_version=plugin_version,
            method=method,
            expires_in=expires_in,
            suggested_org_id=suggested_org_id,
            approvable_org_ids=approvable_org_ids,
        )

        seo_connect_request.additional_properties = d
        return seo_connect_request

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
