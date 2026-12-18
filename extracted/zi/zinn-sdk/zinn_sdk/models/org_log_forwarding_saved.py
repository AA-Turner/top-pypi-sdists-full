from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.org_log_forwarding_status import OrgLogForwardingStatus
from ..models.org_log_forwarding_transport_type_1 import OrgLogForwardingTransportType1
from ..models.org_log_forwarding_transport_type_2_type_1 import OrgLogForwardingTransportType2Type1
from ..models.org_log_forwarding_transport_type_3_type_1 import OrgLogForwardingTransportType3Type1
from ..types import UNSET, Unset

T = TypeVar("T", bound="OrgLogForwardingSaved")


@_attrs_define
class OrgLogForwardingSaved:
    """
    Attributes:
        configured (bool):
        url (None | str):
        enabled (bool):
        status (OrgLogForwardingStatus):
        include_site_logs (bool | Unset): Also forward every active site's web access and error log lines.
        transport (None | OrgLogForwardingTransportType1 | OrgLogForwardingTransportType2Type1 |
            OrgLogForwardingTransportType3Type1 | Unset): `https` (signed JSON POSTs) or `syslog` (RFC 5424 over TLS, RFC
            5425 framing).
        last_delivered_at (datetime.datetime | None | Unset):
        last_attempted_at (datetime.datetime | None | Unset):
        last_status_code (int | None | Unset):
        last_error (None | str | Unset):
        consecutive_failures (int | Unset):
        events_delivered (int | Unset):
        created_at (datetime.datetime | None | Unset):
        signing_secret (str | Unset): Shown once, when created or rotated.
    """

    configured: bool
    url: None | str
    enabled: bool
    status: OrgLogForwardingStatus
    include_site_logs: bool | Unset = UNSET
    transport: (
        None
        | OrgLogForwardingTransportType1
        | OrgLogForwardingTransportType2Type1
        | OrgLogForwardingTransportType3Type1
        | Unset
    ) = UNSET
    last_delivered_at: datetime.datetime | None | Unset = UNSET
    last_attempted_at: datetime.datetime | None | Unset = UNSET
    last_status_code: int | None | Unset = UNSET
    last_error: None | str | Unset = UNSET
    consecutive_failures: int | Unset = UNSET
    events_delivered: int | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    signing_secret: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        configured = self.configured

        url: None | str
        url = self.url

        enabled = self.enabled

        status = self.status.value

        include_site_logs = self.include_site_logs

        transport: None | str | Unset
        if isinstance(self.transport, Unset):
            transport = UNSET
        elif isinstance(self.transport, OrgLogForwardingTransportType1):
            transport = self.transport.value
        elif isinstance(self.transport, OrgLogForwardingTransportType2Type1):
            transport = self.transport.value
        elif isinstance(self.transport, OrgLogForwardingTransportType3Type1):
            transport = self.transport.value
        else:
            transport = self.transport

        last_delivered_at: None | str | Unset
        if isinstance(self.last_delivered_at, Unset):
            last_delivered_at = UNSET
        elif isinstance(self.last_delivered_at, datetime.datetime):
            last_delivered_at = self.last_delivered_at.isoformat()
        else:
            last_delivered_at = self.last_delivered_at

        last_attempted_at: None | str | Unset
        if isinstance(self.last_attempted_at, Unset):
            last_attempted_at = UNSET
        elif isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        last_status_code: int | None | Unset
        if isinstance(self.last_status_code, Unset):
            last_status_code = UNSET
        else:
            last_status_code = self.last_status_code

        last_error: None | str | Unset
        if isinstance(self.last_error, Unset):
            last_error = UNSET
        else:
            last_error = self.last_error

        consecutive_failures = self.consecutive_failures

        events_delivered = self.events_delivered

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        signing_secret = self.signing_secret

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
                "url": url,
                "enabled": enabled,
                "status": status,
            }
        )
        if include_site_logs is not UNSET:
            field_dict["include_site_logs"] = include_site_logs
        if transport is not UNSET:
            field_dict["transport"] = transport
        if last_delivered_at is not UNSET:
            field_dict["last_delivered_at"] = last_delivered_at
        if last_attempted_at is not UNSET:
            field_dict["last_attempted_at"] = last_attempted_at
        if last_status_code is not UNSET:
            field_dict["last_status_code"] = last_status_code
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if consecutive_failures is not UNSET:
            field_dict["consecutive_failures"] = consecutive_failures
        if events_delivered is not UNSET:
            field_dict["events_delivered"] = events_delivered
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if signing_secret is not UNSET:
            field_dict["signing_secret"] = signing_secret

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        configured = d.pop("configured")

        def _parse_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        url = _parse_url(d.pop("url"))

        enabled = d.pop("enabled")

        status = OrgLogForwardingStatus(d.pop("status"))

        include_site_logs = d.pop("include_site_logs", UNSET)

        def _parse_transport(
            data: object,
        ) -> (
            None
            | OrgLogForwardingTransportType1
            | OrgLogForwardingTransportType2Type1
            | OrgLogForwardingTransportType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                transport_type_1 = OrgLogForwardingTransportType1(data)

                return transport_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                transport_type_2_type_1 = OrgLogForwardingTransportType2Type1(data)

                return transport_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                transport_type_3_type_1 = OrgLogForwardingTransportType3Type1(data)

                return transport_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | OrgLogForwardingTransportType1
                | OrgLogForwardingTransportType2Type1
                | OrgLogForwardingTransportType3Type1
                | Unset,
                data,
            )

        transport = _parse_transport(d.pop("transport", UNSET))

        def _parse_last_delivered_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_delivered_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_delivered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_delivered_at = _parse_last_delivered_at(d.pop("last_delivered_at", UNSET))

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at", UNSET))

        def _parse_last_status_code(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        last_status_code = _parse_last_status_code(d.pop("last_status_code", UNSET))

        def _parse_last_error(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        last_error = _parse_last_error(d.pop("last_error", UNSET))

        consecutive_failures = d.pop("consecutive_failures", UNSET)

        events_delivered = d.pop("events_delivered", UNSET)

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        signing_secret = d.pop("signing_secret", UNSET)

        org_log_forwarding_saved = cls(
            configured=configured,
            url=url,
            enabled=enabled,
            status=status,
            include_site_logs=include_site_logs,
            transport=transport,
            last_delivered_at=last_delivered_at,
            last_attempted_at=last_attempted_at,
            last_status_code=last_status_code,
            last_error=last_error,
            consecutive_failures=consecutive_failures,
            events_delivered=events_delivered,
            created_at=created_at,
            signing_secret=signing_secret,
        )

        org_log_forwarding_saved.additional_properties = d
        return org_log_forwarding_saved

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
