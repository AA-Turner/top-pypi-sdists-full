from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_bing_link_status_type_1 import SeoBingLinkStatusType1
from ..models.seo_bing_link_status_type_2_type_1 import SeoBingLinkStatusType2Type1
from ..models.seo_bing_link_status_type_3_type_1 import SeoBingLinkStatusType3Type1

T = TypeVar("T", bound="SeoBingLink")


@_attrs_define
class SeoBingLink:
    """
    Attributes:
        connected (bool):
        status (None | SeoBingLinkStatusType1 | SeoBingLinkStatusType2Type1 | SeoBingLinkStatusType3Type1):
        site_url (None | str): The verified Bing site this site reads.
        connected_at (datetime.datetime | None):
    """

    connected: bool
    status: None | SeoBingLinkStatusType1 | SeoBingLinkStatusType2Type1 | SeoBingLinkStatusType3Type1
    site_url: None | str
    connected_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connected = self.connected

        status: None | str
        if isinstance(self.status, SeoBingLinkStatusType1):
            status = self.status.value
        elif isinstance(self.status, SeoBingLinkStatusType2Type1):
            status = self.status.value
        elif isinstance(self.status, SeoBingLinkStatusType3Type1):
            status = self.status.value
        else:
            status = self.status

        site_url: None | str
        site_url = self.site_url

        connected_at: None | str
        if isinstance(self.connected_at, datetime.datetime):
            connected_at = self.connected_at.isoformat()
        else:
            connected_at = self.connected_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connected": connected,
                "status": status,
                "site_url": site_url,
                "connected_at": connected_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connected = d.pop("connected")

        def _parse_status(
            data: object,
        ) -> None | SeoBingLinkStatusType1 | SeoBingLinkStatusType2Type1 | SeoBingLinkStatusType3Type1:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                status_type_1 = SeoBingLinkStatusType1(data)

                return status_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                status_type_2_type_1 = SeoBingLinkStatusType2Type1(data)

                return status_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                status_type_3_type_1 = SeoBingLinkStatusType3Type1(data)

                return status_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoBingLinkStatusType1 | SeoBingLinkStatusType2Type1 | SeoBingLinkStatusType3Type1, data)

        status = _parse_status(d.pop("status"))

        def _parse_site_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        site_url = _parse_site_url(d.pop("site_url"))

        def _parse_connected_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connected_at_type_0 = datetime.datetime.fromisoformat(data)

                return connected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        connected_at = _parse_connected_at(d.pop("connected_at"))

        seo_bing_link = cls(
            connected=connected,
            status=status,
            site_url=site_url,
            connected_at=connected_at,
        )

        seo_bing_link.additional_properties = d
        return seo_bing_link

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
