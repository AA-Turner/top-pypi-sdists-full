from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.connected_server_mode import ConnectedServerMode
from ..models.connected_server_os_family import ConnectedServerOsFamily
from ..models.connected_server_state import ConnectedServerState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.connected_server_checks import ConnectedServerChecks
    from ..models.connected_server_usage import ConnectedServerUsage


T = TypeVar("T", bound="ConnectedServer")


@_attrs_define
class ConnectedServer:
    """A server the customer runs elsewhere, linked by the connect agent (PANEL-L2).

    Attributes:
        id (UUID):
        label (str):
        os_family (ConnectedServerOsFamily):
        mode (ConnectedServerMode):
        state (ConnectedServerState):
        status (str): connected, not_reporting, or the state.
        free (bool): True when this is the org's free connected server. Unset (false) until the agent enrols; the price
            is fixed at enrolment, so an awaiting_install row is not yet priced.
        price_minor (int): Monthly price in minor units; 0 when free. Unset (0) until the agent enrols: read it together
            with currency, which is empty until then.
        currency (str): ISO 4217 code of price_minor. Empty string until the agent enrols (state awaiting_install, or
            refused/expired before enrolling); a client must not format money while it is empty.
        management_paused (bool): Paused for non-payment; no charge accrues and the machine is never touched.
        reason (str | Unset): Machine code when refused (unsupported_os, os_mismatch).
        hostname (str | Unset):
        os_name (str | Unset):
        kernel (str | Unset):
        checks (ConnectedServerChecks | Unset):
        usage (ConnectedServerUsage | Unset): The newest usage reading a connected server's reporter sent. Only the keys
            it sent, each a non-negative number; empty for a reporter installed before usage existed.
        connected_at (datetime.datetime | None | Unset):
        last_report_at (datetime.datetime | None | Unset):
        panel_state (str | Unset): One of "", awaiting_line, provisioning, failed, revoking, move_access (not an enum:
            the Python generator cannot name the empty value). The optional control panel on this machine. Empty = watch
            only, no panel. `awaiting_line` = consent given, the panel line not yet run; `provisioning` = the line ran and
            the build is under way; `failed` = the build failed (retry, or go back to watch); `revoking` = going back to
            watch, our access is being removed by the machine's own agent on its next report; `move_access` (P092) = the
            machine already runs cPanel or Plesk, so the line stored our login ONLY, as access for the whole-server move,
            and nothing is built (mode stays watch; `back-to-watch` removes it).
        created_at (datetime.datetime | Unset):
        line_expires_at (datetime.datetime | None | Unset):
        discovered_sites (int | Unset): How many web sites the agent found already on this machine (0 until it reports).
        discovered_panels (list[str] | Unset): Control panels the agent found already installed on this machine.
    """

    id: UUID
    label: str
    os_family: ConnectedServerOsFamily
    mode: ConnectedServerMode
    state: ConnectedServerState
    status: str
    free: bool
    price_minor: int
    currency: str
    management_paused: bool
    reason: str | Unset = UNSET
    hostname: str | Unset = UNSET
    os_name: str | Unset = UNSET
    kernel: str | Unset = UNSET
    checks: ConnectedServerChecks | Unset = UNSET
    usage: ConnectedServerUsage | Unset = UNSET
    connected_at: datetime.datetime | None | Unset = UNSET
    last_report_at: datetime.datetime | None | Unset = UNSET
    panel_state: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    line_expires_at: datetime.datetime | None | Unset = UNSET
    discovered_sites: int | Unset = UNSET
    discovered_panels: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        label = self.label

        os_family = self.os_family.value

        mode = self.mode.value

        state = self.state.value

        status = self.status

        free = self.free

        price_minor = self.price_minor

        currency = self.currency

        management_paused = self.management_paused

        reason = self.reason

        hostname = self.hostname

        os_name = self.os_name

        kernel = self.kernel

        checks: dict[str, Any] | Unset = UNSET
        if not isinstance(self.checks, Unset):
            checks = self.checks.to_dict()

        usage: dict[str, Any] | Unset = UNSET
        if not isinstance(self.usage, Unset):
            usage = self.usage.to_dict()

        connected_at: None | str | Unset
        if isinstance(self.connected_at, Unset):
            connected_at = UNSET
        elif isinstance(self.connected_at, datetime.datetime):
            connected_at = self.connected_at.isoformat()
        else:
            connected_at = self.connected_at

        last_report_at: None | str | Unset
        if isinstance(self.last_report_at, Unset):
            last_report_at = UNSET
        elif isinstance(self.last_report_at, datetime.datetime):
            last_report_at = self.last_report_at.isoformat()
        else:
            last_report_at = self.last_report_at

        panel_state = self.panel_state

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        line_expires_at: None | str | Unset
        if isinstance(self.line_expires_at, Unset):
            line_expires_at = UNSET
        elif isinstance(self.line_expires_at, datetime.datetime):
            line_expires_at = self.line_expires_at.isoformat()
        else:
            line_expires_at = self.line_expires_at

        discovered_sites = self.discovered_sites

        discovered_panels: list[str] | Unset = UNSET
        if not isinstance(self.discovered_panels, Unset):
            discovered_panels = self.discovered_panels

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "os_family": os_family,
                "mode": mode,
                "state": state,
                "status": status,
                "free": free,
                "price_minor": price_minor,
                "currency": currency,
                "management_paused": management_paused,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if hostname is not UNSET:
            field_dict["hostname"] = hostname
        if os_name is not UNSET:
            field_dict["os_name"] = os_name
        if kernel is not UNSET:
            field_dict["kernel"] = kernel
        if checks is not UNSET:
            field_dict["checks"] = checks
        if usage is not UNSET:
            field_dict["usage"] = usage
        if connected_at is not UNSET:
            field_dict["connected_at"] = connected_at
        if last_report_at is not UNSET:
            field_dict["last_report_at"] = last_report_at
        if panel_state is not UNSET:
            field_dict["panel_state"] = panel_state
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if line_expires_at is not UNSET:
            field_dict["line_expires_at"] = line_expires_at
        if discovered_sites is not UNSET:
            field_dict["discovered_sites"] = discovered_sites
        if discovered_panels is not UNSET:
            field_dict["discovered_panels"] = discovered_panels

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.connected_server_checks import ConnectedServerChecks  # noqa: PLC0415
        from ..models.connected_server_usage import ConnectedServerUsage  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        label = d.pop("label")

        os_family = ConnectedServerOsFamily(d.pop("os_family"))

        mode = ConnectedServerMode(d.pop("mode"))

        state = ConnectedServerState(d.pop("state"))

        status = d.pop("status")

        free = d.pop("free")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        management_paused = d.pop("management_paused")

        reason = d.pop("reason", UNSET)

        hostname = d.pop("hostname", UNSET)

        os_name = d.pop("os_name", UNSET)

        kernel = d.pop("kernel", UNSET)

        _checks = d.pop("checks", UNSET)
        checks: ConnectedServerChecks | Unset
        if isinstance(_checks, Unset):
            checks = UNSET
        else:
            checks = ConnectedServerChecks.from_dict(_checks)

        _usage = d.pop("usage", UNSET)
        usage: ConnectedServerUsage | Unset
        if isinstance(_usage, Unset):
            usage = UNSET
        else:
            usage = ConnectedServerUsage.from_dict(_usage)

        def _parse_connected_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connected_at_type_0 = datetime.datetime.fromisoformat(data)

                return connected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        connected_at = _parse_connected_at(d.pop("connected_at", UNSET))

        def _parse_last_report_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_report_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_report_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_report_at = _parse_last_report_at(d.pop("last_report_at", UNSET))

        panel_state = d.pop("panel_state", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        def _parse_line_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                line_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return line_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        line_expires_at = _parse_line_expires_at(d.pop("line_expires_at", UNSET))

        discovered_sites = d.pop("discovered_sites", UNSET)

        discovered_panels = cast(list[str], d.pop("discovered_panels", UNSET))

        connected_server = cls(
            id=id,
            label=label,
            os_family=os_family,
            mode=mode,
            state=state,
            status=status,
            free=free,
            price_minor=price_minor,
            currency=currency,
            management_paused=management_paused,
            reason=reason,
            hostname=hostname,
            os_name=os_name,
            kernel=kernel,
            checks=checks,
            usage=usage,
            connected_at=connected_at,
            last_report_at=last_report_at,
            panel_state=panel_state,
            created_at=created_at,
            line_expires_at=line_expires_at,
            discovered_sites=discovered_sites,
            discovered_panels=discovered_panels,
        )

        connected_server.additional_properties = d
        return connected_server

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
