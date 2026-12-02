from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="PanelConnection")


@_attrs_define
class PanelConnection:
    """A running control panel we can reach and administer.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        host (str):
        port (int):  Default: 8443.
        panel (str):
        label (str):
        licence_id (None | UUID): The licence this panel runs on, where we sold it. Null is a supported case, not an
            error: a customer may connect a panel they licensed elsewhere.
        proved_capabilities (list[str]): ⛔⛔ **What this CONNECTION demonstrated, not what the adapter can express.** A
            Plesk box can answer every read and refuse `/cli/*/call` outright, and both one-click login and licence
            installation go through that gateway. A client MUST gate its buttons on this list: an empty entry means we could
            not prove it, and "we could not check" and "it does not work" must gate a button identically.
        panel_version (str):
        panel_hostname (str): The panel's own hostname, which need not be the host we connect to.
        licence_name (str): The edition the panel reports it is licensed for.
        verify_tls (bool): Whether we verify the panel's TLS certificate. Per connection, because many Plesk boxes
            present a self-signed certificate on 8443 — the panel's own default before a customer installs one.
        checked_at (datetime.datetime | None): ⛔ `null` means **never checked**, which is not the same as *failed*. A
            client must render the two differently.
        last_error (str): Empty when the last check succeeded. Otherwise the reason, which distinguishes *we could not
            reach it* from *it refused our credential* — the two send a customer to opposite places.
    """

    id: UUID
    host: str
    panel: str
    label: str
    licence_id: None | UUID
    proved_capabilities: list[str]
    panel_version: str
    panel_hostname: str
    licence_name: str
    verify_tls: bool
    checked_at: datetime.datetime | None
    last_error: str
    port: int = 8443

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        host = self.host

        port = self.port

        panel = self.panel

        label = self.label

        licence_id: None | str
        if isinstance(self.licence_id, UUID):
            licence_id = str(self.licence_id)
        else:
            licence_id = self.licence_id

        proved_capabilities = self.proved_capabilities

        panel_version = self.panel_version

        panel_hostname = self.panel_hostname

        licence_name = self.licence_name

        verify_tls = self.verify_tls

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        last_error = self.last_error

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "host": host,
                "port": port,
                "panel": panel,
                "label": label,
                "licence_id": licence_id,
                "proved_capabilities": proved_capabilities,
                "panel_version": panel_version,
                "panel_hostname": panel_hostname,
                "licence_name": licence_name,
                "verify_tls": verify_tls,
                "checked_at": checked_at,
                "last_error": last_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        host = d.pop("host")

        port = d.pop("port")

        panel = d.pop("panel")

        label = d.pop("label")

        def _parse_licence_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                licence_id_type_1 = UUID(data)

                return licence_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        licence_id = _parse_licence_id(d.pop("licence_id"))

        proved_capabilities = cast(list[str], d.pop("proved_capabilities"))

        panel_version = d.pop("panel_version")

        panel_hostname = d.pop("panel_hostname")

        licence_name = d.pop("licence_name")

        verify_tls = d.pop("verify_tls")

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        last_error = d.pop("last_error")

        panel_connection = cls(
            id=id,
            host=host,
            port=port,
            panel=panel,
            label=label,
            licence_id=licence_id,
            proved_capabilities=proved_capabilities,
            panel_version=panel_version,
            panel_hostname=panel_hostname,
            licence_name=licence_name,
            verify_tls=verify_tls,
            checked_at=checked_at,
            last_error=last_error,
        )

        return panel_connection
