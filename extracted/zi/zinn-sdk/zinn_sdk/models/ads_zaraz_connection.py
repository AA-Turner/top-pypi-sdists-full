from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_zaraz_connection_provider import AdsZarazConnectionProvider
from ..models.ads_zaraz_connection_status import AdsZarazConnectionStatus

T = TypeVar("T", bound="AdsZarazConnection")


@_attrs_define
class AdsZarazConnection:
    """A Cloudflare zone connected for Zaraz (za-131). The token is in Vault, never here; `token_hint` is its last four
    characters.

        Attributes:
            id (UUID):
            org_id (UUID):
            provider (AdsZarazConnectionProvider):
            zone_id (str):
            zone_name (str):
            account_name (str):
            status (AdsZarazConnectionStatus):
            workflow (str): Zaraz's publishing workflow on the zone as last read: realtime or preview.
            token_hint (str):
            last_error (str): The last check's refusal code (empty when it passed).
            last_checked_at (datetime.datetime | None):
            connected_at (datetime.datetime):
    """

    id: UUID
    org_id: UUID
    provider: AdsZarazConnectionProvider
    zone_id: str
    zone_name: str
    account_name: str
    status: AdsZarazConnectionStatus
    workflow: str
    token_hint: str
    last_error: str
    last_checked_at: datetime.datetime | None
    connected_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        provider = self.provider.value

        zone_id = self.zone_id

        zone_name = self.zone_name

        account_name = self.account_name

        status = self.status.value

        workflow = self.workflow

        token_hint = self.token_hint

        last_error = self.last_error

        last_checked_at: None | str
        if isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        connected_at = self.connected_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "provider": provider,
                "zone_id": zone_id,
                "zone_name": zone_name,
                "account_name": account_name,
                "status": status,
                "workflow": workflow,
                "token_hint": token_hint,
                "last_error": last_error,
                "last_checked_at": last_checked_at,
                "connected_at": connected_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        provider = AdsZarazConnectionProvider(d.pop("provider"))

        zone_id = d.pop("zone_id")

        zone_name = d.pop("zone_name")

        account_name = d.pop("account_name")

        status = AdsZarazConnectionStatus(d.pop("status"))

        workflow = d.pop("workflow")

        token_hint = d.pop("token_hint")

        last_error = d.pop("last_error")

        def _parse_last_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at"))

        connected_at = datetime.datetime.fromisoformat(d.pop("connected_at"))

        ads_zaraz_connection = cls(
            id=id,
            org_id=org_id,
            provider=provider,
            zone_id=zone_id,
            zone_name=zone_name,
            account_name=account_name,
            status=status,
            workflow=workflow,
            token_hint=token_hint,
            last_error=last_error,
            last_checked_at=last_checked_at,
            connected_at=connected_at,
        )

        ads_zaraz_connection.additional_properties = d
        return ads_zaraz_connection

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
