from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_report_sink_kind import ClientReportSinkKind
from ..models.client_report_sink_status import ClientReportSinkStatus

if TYPE_CHECKING:
    from ..models.client_report_sink_failure_type_0 import ClientReportSinkFailureType0


T = TypeVar("T", bound="ClientReportSink")


@_attrs_define
class ClientReportSink:
    """
    Attributes:
        id (UUID):
        client_id (UUID):
        kind (ClientReportSinkKind):
        status (ClientReportSinkStatus):
        account_email (str): The Google account that granted access, as Google reported it.
        external_url (None | str): The spreadsheet or folder in that account.
        last_attempted_at (datetime.datetime | None):
        last_synced_at (datetime.datetime | None):
        last_report_id (None | UUID):
        failure (ClientReportSinkFailureType0 | None): Why the last copy failed (`refusal.clientReportSinks.*`), cleared
            on success.
        created_at (datetime.datetime):
    """

    id: UUID
    client_id: UUID
    kind: ClientReportSinkKind
    status: ClientReportSinkStatus
    account_email: str
    external_url: None | str
    last_attempted_at: datetime.datetime | None
    last_synced_at: datetime.datetime | None
    last_report_id: None | UUID
    failure: ClientReportSinkFailureType0 | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.client_report_sink_failure_type_0 import ClientReportSinkFailureType0  # noqa: PLC0415

        id = str(self.id)

        client_id = str(self.client_id)

        kind = self.kind.value

        status = self.status.value

        account_email = self.account_email

        external_url: None | str
        external_url = self.external_url

        last_attempted_at: None | str
        if isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        last_synced_at: None | str
        if isinstance(self.last_synced_at, datetime.datetime):
            last_synced_at = self.last_synced_at.isoformat()
        else:
            last_synced_at = self.last_synced_at

        last_report_id: None | str
        if isinstance(self.last_report_id, UUID):
            last_report_id = str(self.last_report_id)
        else:
            last_report_id = self.last_report_id

        failure: dict[str, Any] | None
        if isinstance(self.failure, ClientReportSinkFailureType0):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "client_id": client_id,
                "kind": kind,
                "status": status,
                "account_email": account_email,
                "external_url": external_url,
                "last_attempted_at": last_attempted_at,
                "last_synced_at": last_synced_at,
                "last_report_id": last_report_id,
                "failure": failure,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_report_sink_failure_type_0 import ClientReportSinkFailureType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        client_id = UUID(d.pop("client_id"))

        kind = ClientReportSinkKind(d.pop("kind"))

        status = ClientReportSinkStatus(d.pop("status"))

        account_email = d.pop("account_email")

        def _parse_external_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        external_url = _parse_external_url(d.pop("external_url"))

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at"))

        def _parse_last_synced_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_synced_at = _parse_last_synced_at(d.pop("last_synced_at"))

        def _parse_last_report_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_report_id_type_0 = UUID(data)

                return last_report_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        last_report_id = _parse_last_report_id(d.pop("last_report_id"))

        def _parse_failure(data: object) -> ClientReportSinkFailureType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_0 = ClientReportSinkFailureType0.from_dict(data)

                return failure_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ClientReportSinkFailureType0 | None, data)

        failure = _parse_failure(d.pop("failure"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        client_report_sink = cls(
            id=id,
            client_id=client_id,
            kind=kind,
            status=status,
            account_email=account_email,
            external_url=external_url,
            last_attempted_at=last_attempted_at,
            last_synced_at=last_synced_at,
            last_report_id=last_report_id,
            failure=failure,
            created_at=created_at,
        )

        client_report_sink.additional_properties = d
        return client_report_sink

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
