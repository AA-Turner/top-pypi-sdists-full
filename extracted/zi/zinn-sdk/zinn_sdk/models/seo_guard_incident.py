from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_guard_incident_code import SeoGuardIncidentCode

if TYPE_CHECKING:
    from ..models.seo_guard_incident_detail import SeoGuardIncidentDetail


T = TypeVar("T", bound="SeoGuardIncident")


@_attrs_define
class SeoGuardIncident:
    """
    Attributes:
        id (UUID):
        code (SeoGuardIncidentCode):
        url (str):
        detail (SeoGuardIncidentDetail):
        opened_at (datetime.datetime):
        last_seen_at (datetime.datetime):
        resolved_at (datetime.datetime | None):
    """

    id: UUID
    code: SeoGuardIncidentCode
    url: str
    detail: SeoGuardIncidentDetail
    opened_at: datetime.datetime
    last_seen_at: datetime.datetime
    resolved_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        code = self.code.value

        url = self.url

        detail = self.detail.to_dict()

        opened_at = self.opened_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        resolved_at: None | str
        if isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "url": url,
                "detail": detail,
                "opened_at": opened_at,
                "last_seen_at": last_seen_at,
                "resolved_at": resolved_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_guard_incident_detail import SeoGuardIncidentDetail  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = SeoGuardIncidentCode(d.pop("code"))

        url = d.pop("url")

        detail = SeoGuardIncidentDetail.from_dict(d.pop("detail"))

        opened_at = datetime.datetime.fromisoformat(d.pop("opened_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        def _parse_resolved_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at"))

        seo_guard_incident = cls(
            id=id,
            code=code,
            url=url,
            detail=detail,
            opened_at=opened_at,
            last_seen_at=last_seen_at,
            resolved_at=resolved_at,
        )

        seo_guard_incident.additional_properties = d
        return seo_guard_incident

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
