from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.xero_refresh_result_status import XeroRefreshResultStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="XeroRefreshResult")


@_attrs_define
class XeroRefreshResult:
    """
    Attributes:
        status (XeroRefreshResultStatus):
        tenant_name (str | Unset):
        last_refresh_at (datetime.datetime | None | Unset):
    """

    status: XeroRefreshResultStatus
    tenant_name: str | Unset = UNSET
    last_refresh_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        tenant_name = self.tenant_name

        last_refresh_at: None | str | Unset
        if isinstance(self.last_refresh_at, Unset):
            last_refresh_at = UNSET
        elif isinstance(self.last_refresh_at, datetime.datetime):
            last_refresh_at = self.last_refresh_at.isoformat()
        else:
            last_refresh_at = self.last_refresh_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )
        if tenant_name is not UNSET:
            field_dict["tenant_name"] = tenant_name
        if last_refresh_at is not UNSET:
            field_dict["last_refresh_at"] = last_refresh_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = XeroRefreshResultStatus(d.pop("status"))

        tenant_name = d.pop("tenant_name", UNSET)

        def _parse_last_refresh_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_refresh_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_refresh_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_refresh_at = _parse_last_refresh_at(d.pop("last_refresh_at", UNSET))

        xero_refresh_result = cls(
            status=status,
            tenant_name=tenant_name,
            last_refresh_at=last_refresh_at,
        )

        xero_refresh_result.additional_properties = d
        return xero_refresh_result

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
