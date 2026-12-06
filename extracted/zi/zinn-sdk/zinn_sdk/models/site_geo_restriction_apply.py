from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_geo_restriction_apply_status import SiteGeoRestrictionApplyStatus

if TYPE_CHECKING:
    from ..models.site_geo_restriction_update import SiteGeoRestrictionUpdate


T = TypeVar("T", bound="SiteGeoRestrictionApply")


@_attrs_define
class SiteGeoRestrictionApply:
    """Where a country-rule save has got to. `applying` until the job has written every layer, then `applied` (each layer's
    own state still says whether it is in force) or `failed` with `error`; `stale` when the job has not reported back in
    five minutes.

        Attributes:
            status (SiteGeoRestrictionApplyStatus):  Example: applying.
            requested_at (datetime.datetime | None):  Example: 2026-12-04T17:30:00Z.
            error (str): Why the save was not applied; empty unless `status` is `failed`.
            request (None | SiteGeoRestrictionUpdate): The rule as it was asked for, shown while the layers still hold the
                old one.
    """

    status: SiteGeoRestrictionApplyStatus
    requested_at: datetime.datetime | None
    error: str
    request: None | SiteGeoRestrictionUpdate
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_geo_restriction_update import SiteGeoRestrictionUpdate  # noqa: PLC0415

        status = self.status.value

        requested_at: None | str
        if isinstance(self.requested_at, datetime.datetime):
            requested_at = self.requested_at.isoformat()
        else:
            requested_at = self.requested_at

        error = self.error

        request: dict[str, Any] | None
        if isinstance(self.request, SiteGeoRestrictionUpdate):
            request = self.request.to_dict()
        else:
            request = self.request

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "requested_at": requested_at,
                "error": error,
                "request": request,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_geo_restriction_update import SiteGeoRestrictionUpdate  # noqa: PLC0415

        d = dict(src_dict)
        status = SiteGeoRestrictionApplyStatus(d.pop("status"))

        def _parse_requested_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                requested_at_type_0 = datetime.datetime.fromisoformat(data)

                return requested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        requested_at = _parse_requested_at(d.pop("requested_at"))

        error = d.pop("error")

        def _parse_request(data: object) -> None | SiteGeoRestrictionUpdate:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                request_type_1 = SiteGeoRestrictionUpdate.from_dict(data)

                return request_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteGeoRestrictionUpdate, data)

        request = _parse_request(d.pop("request"))

        site_geo_restriction_apply = cls(
            status=status,
            requested_at=requested_at,
            error=error,
            request=request,
        )

        site_geo_restriction_apply.additional_properties = d
        return site_geo_restriction_apply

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
