from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.runtime_detection_priority import RuntimeDetectionPriority

if TYPE_CHECKING:
    from ..models.runtime_detection_site_type_0 import RuntimeDetectionSiteType0


T = TypeVar("T", bound="RuntimeDetection")


@_attrs_define
class RuntimeDetection:
    """
    Attributes:
        id (UUID):
        rule (str): The Falco rule that fired.
        priority (RuntimeDetectionPriority):
        output (str): Falco's rendered one-line description — what an operator reads first.
        hostname (str): The box Falco was running on. Text rather than a host id on purpose: a detection outlives the
            host row, and a decommissioned box must not take its security history with it.
        detected_at (datetime.datetime): When Falco saw it. ⛔ Distinct from `received_at`: a consumer that was down for
            an hour must not make an hour-old detection look like it just happened.
        received_at (datetime.datetime):
        tags (list[str]):
        site (None | RuntimeDetectionSiteType0): The site we attributed this to. ⛔ `null` is a REAL answer — a host-
            level detection names no site and is not less serious for it. Render it as "host-level", never as missing data.
    """

    id: UUID
    rule: str
    priority: RuntimeDetectionPriority
    output: str
    hostname: str
    detected_at: datetime.datetime
    received_at: datetime.datetime
    tags: list[str]
    site: None | RuntimeDetectionSiteType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.runtime_detection_site_type_0 import RuntimeDetectionSiteType0  # noqa: PLC0415

        id = str(self.id)

        rule = self.rule

        priority = self.priority.value

        output = self.output

        hostname = self.hostname

        detected_at = self.detected_at.isoformat()

        received_at = self.received_at.isoformat()

        tags = self.tags

        site: dict[str, Any] | None
        if isinstance(self.site, RuntimeDetectionSiteType0):
            site = self.site.to_dict()
        else:
            site = self.site

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "rule": rule,
                "priority": priority,
                "output": output,
                "hostname": hostname,
                "detected_at": detected_at,
                "received_at": received_at,
                "tags": tags,
                "site": site,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.runtime_detection_site_type_0 import RuntimeDetectionSiteType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        rule = d.pop("rule")

        priority = RuntimeDetectionPriority(d.pop("priority"))

        output = d.pop("output")

        hostname = d.pop("hostname")

        detected_at = datetime.datetime.fromisoformat(d.pop("detected_at"))

        received_at = datetime.datetime.fromisoformat(d.pop("received_at"))

        tags = cast(list[str], d.pop("tags"))

        def _parse_site(data: object) -> None | RuntimeDetectionSiteType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                site_type_0 = RuntimeDetectionSiteType0.from_dict(data)

                return site_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RuntimeDetectionSiteType0, data)

        site = _parse_site(d.pop("site"))

        runtime_detection = cls(
            id=id,
            rule=rule,
            priority=priority,
            output=output,
            hostname=hostname,
            detected_at=detected_at,
            received_at=received_at,
            tags=tags,
            site=site,
        )

        runtime_detection.additional_properties = d
        return runtime_detection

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
