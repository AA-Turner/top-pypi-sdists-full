from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_compute_server_management import AdminComputeServerManagement
from ..models.admin_compute_server_management_mode import AdminComputeServerManagementMode
from ..models.admin_compute_server_management_state import AdminComputeServerManagementState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_compute_server_add_on_type_0 import AdminComputeServerAddOnType0
    from ..models.admin_compute_server_panel_box_type_0 import AdminComputeServerPanelBoxType0


T = TypeVar("T", bound="AdminComputeServer")


@_attrs_define
class AdminComputeServer:
    """The subset of a machine a suspension screen needs. ⛔ No addresses: an operator working this queue acts on nothing
    that needs them, and they are customer infrastructure detail.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            name (str):
            deploy_target (str):
            plan_code (str):
            zone (str):
            status (str):
            power_state (str):
            suspended (bool):
            suspension_reason (str):
            management_mode (AdminComputeServerManagementMode | Unset): SERVERCARE-r1: who looks after this machine
                (`engine.compute.care`). `zinn_managed_paused` = care add-on held while the account is not in good standing
                (§2.46). SERVERWATCH: `zinn_watch` / `zinn_watch_paused` = Server Watch held, paid / not in good standing.
            comp_reason (None | str | Unset): CLOUDFIX car 2b — why staff gave this server away; null on a bought server.
            review_on (datetime.date | None | Unset): CLOUDFIX car 2b — the day staff look at this free server again; null
                on a bought server.
            comp_backups_free (bool | Unset): DAY-0157 — staff ticked FREE BACKUPS on this server. Counts only on a server
                no order line bills; every other server buys backups at the normal price.
            comp_backups_allowed (bool | Unset): DAY-0157 — whether staff may tick free backups here at all: true only when
                no order line bills the server and it is not billed by the hour.
            management (AdminComputeServerManagement | Unset): P3-023 — how the machine is run, chosen at order
                (`engine.compute.panel_enrol`).
            management_state (AdminComputeServerManagementState | Unset): P3-023 — the panel set-up's state; `""` on a bare
                server.
            management_message (str | Unset): P3-023 — the last panel set-up error (blank unless `failed`).
            connected (bool | Unset): PANELC58 (DAY-0460) — the customer's own machine, connected to the Zinn® panel (no
                supplier). Staff get no suspend, end or void control on it.
            panel_box (AdminComputeServerPanelBoxType0 | None | Unset): P3-023 — the fleet box a panel server became (list
                only; null on a bare server or before the set-up made its box). Read in one query per page.
            provider (str | Unset): Our provider id for the machine, as stored on the row. List only. With
                `vendor_server_id` it names the machine at the supplier — the brand does not: "Zinn® Cloud" and "Zinn® Private
                Cloud" are two suppliers.
            vendor_server_id (str | Unset): The supplier's id for the machine; empty when nothing was ordered. List only. An
                id, never an address: suppliers re-issue addresses inside one account.
            vendor_checked_at (datetime.datetime | None | Unset): When the existence sweep last got a definitive present-or-
                gone answer. `null` = never answered, which is unmeasured and never "fine". List only.
            vendor_seen_at (datetime.datetime | None | Unset): The last sweep that found the machine at the supplier. List
                only.
            vendor_missing_since (datetime.datetime | None | Unset): The first sweep the supplier answered 404 for this
                machine, kept until it is seen again. On a live row the screen shows a server that is gone; on a terminated row
                it confirms the teardown. List only.
            add_on (AdminComputeServerAddOnType0 | None | Unset): The machine's NEWEST add-on attempt, in any state
                (`docs/1104` §7), or `null` when it never had one. List only. ⭐ Shown so staff see a `failed` install and its
                reason, which the customer read as a bare machine until 2026-10-21. Never licence key material or a credential
                path.
    """

    id: UUID
    org_id: UUID
    name: str
    deploy_target: str
    plan_code: str
    zone: str
    status: str
    power_state: str
    suspended: bool
    suspension_reason: str
    management_mode: AdminComputeServerManagementMode | Unset = UNSET
    comp_reason: None | str | Unset = UNSET
    review_on: datetime.date | None | Unset = UNSET
    comp_backups_free: bool | Unset = UNSET
    comp_backups_allowed: bool | Unset = UNSET
    management: AdminComputeServerManagement | Unset = UNSET
    management_state: AdminComputeServerManagementState | Unset = UNSET
    management_message: str | Unset = UNSET
    connected: bool | Unset = UNSET
    panel_box: AdminComputeServerPanelBoxType0 | None | Unset = UNSET
    provider: str | Unset = UNSET
    vendor_server_id: str | Unset = UNSET
    vendor_checked_at: datetime.datetime | None | Unset = UNSET
    vendor_seen_at: datetime.datetime | None | Unset = UNSET
    vendor_missing_since: datetime.datetime | None | Unset = UNSET
    add_on: AdminComputeServerAddOnType0 | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_compute_server_add_on_type_0 import AdminComputeServerAddOnType0  # noqa: PLC0415
        from ..models.admin_compute_server_panel_box_type_0 import AdminComputeServerPanelBoxType0  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        deploy_target = self.deploy_target

        plan_code = self.plan_code

        zone = self.zone

        status = self.status

        power_state = self.power_state

        suspended = self.suspended

        suspension_reason = self.suspension_reason

        management_mode: str | Unset = UNSET
        if not isinstance(self.management_mode, Unset):
            management_mode = self.management_mode.value

        comp_reason: None | str | Unset
        if isinstance(self.comp_reason, Unset):
            comp_reason = UNSET
        else:
            comp_reason = self.comp_reason

        review_on: None | str | Unset
        if isinstance(self.review_on, Unset):
            review_on = UNSET
        elif isinstance(self.review_on, datetime.date):
            review_on = self.review_on.isoformat()
        else:
            review_on = self.review_on

        comp_backups_free = self.comp_backups_free

        comp_backups_allowed = self.comp_backups_allowed

        management: str | Unset = UNSET
        if not isinstance(self.management, Unset):
            management = self.management.value

        management_state: str | Unset = UNSET
        if not isinstance(self.management_state, Unset):
            management_state = self.management_state.value

        management_message = self.management_message

        connected = self.connected

        panel_box: dict[str, Any] | None | Unset
        if isinstance(self.panel_box, Unset):
            panel_box = UNSET
        elif isinstance(self.panel_box, AdminComputeServerPanelBoxType0):
            panel_box = self.panel_box.to_dict()
        else:
            panel_box = self.panel_box

        provider = self.provider

        vendor_server_id = self.vendor_server_id

        vendor_checked_at: None | str | Unset
        if isinstance(self.vendor_checked_at, Unset):
            vendor_checked_at = UNSET
        elif isinstance(self.vendor_checked_at, datetime.datetime):
            vendor_checked_at = self.vendor_checked_at.isoformat()
        else:
            vendor_checked_at = self.vendor_checked_at

        vendor_seen_at: None | str | Unset
        if isinstance(self.vendor_seen_at, Unset):
            vendor_seen_at = UNSET
        elif isinstance(self.vendor_seen_at, datetime.datetime):
            vendor_seen_at = self.vendor_seen_at.isoformat()
        else:
            vendor_seen_at = self.vendor_seen_at

        vendor_missing_since: None | str | Unset
        if isinstance(self.vendor_missing_since, Unset):
            vendor_missing_since = UNSET
        elif isinstance(self.vendor_missing_since, datetime.datetime):
            vendor_missing_since = self.vendor_missing_since.isoformat()
        else:
            vendor_missing_since = self.vendor_missing_since

        add_on: dict[str, Any] | None | Unset
        if isinstance(self.add_on, Unset):
            add_on = UNSET
        elif isinstance(self.add_on, AdminComputeServerAddOnType0):
            add_on = self.add_on.to_dict()
        else:
            add_on = self.add_on

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "deploy_target": deploy_target,
                "plan_code": plan_code,
                "zone": zone,
                "status": status,
                "power_state": power_state,
                "suspended": suspended,
                "suspension_reason": suspension_reason,
            }
        )
        if management_mode is not UNSET:
            field_dict["management_mode"] = management_mode
        if comp_reason is not UNSET:
            field_dict["comp_reason"] = comp_reason
        if review_on is not UNSET:
            field_dict["review_on"] = review_on
        if comp_backups_free is not UNSET:
            field_dict["comp_backups_free"] = comp_backups_free
        if comp_backups_allowed is not UNSET:
            field_dict["comp_backups_allowed"] = comp_backups_allowed
        if management is not UNSET:
            field_dict["management"] = management
        if management_state is not UNSET:
            field_dict["management_state"] = management_state
        if management_message is not UNSET:
            field_dict["management_message"] = management_message
        if connected is not UNSET:
            field_dict["connected"] = connected
        if panel_box is not UNSET:
            field_dict["panel_box"] = panel_box
        if provider is not UNSET:
            field_dict["provider"] = provider
        if vendor_server_id is not UNSET:
            field_dict["vendor_server_id"] = vendor_server_id
        if vendor_checked_at is not UNSET:
            field_dict["vendor_checked_at"] = vendor_checked_at
        if vendor_seen_at is not UNSET:
            field_dict["vendor_seen_at"] = vendor_seen_at
        if vendor_missing_since is not UNSET:
            field_dict["vendor_missing_since"] = vendor_missing_since
        if add_on is not UNSET:
            field_dict["add_on"] = add_on

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_compute_server_add_on_type_0 import AdminComputeServerAddOnType0  # noqa: PLC0415
        from ..models.admin_compute_server_panel_box_type_0 import AdminComputeServerPanelBoxType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        deploy_target = d.pop("deploy_target")

        plan_code = d.pop("plan_code")

        zone = d.pop("zone")

        status = d.pop("status")

        power_state = d.pop("power_state")

        suspended = d.pop("suspended")

        suspension_reason = d.pop("suspension_reason")

        _management_mode = d.pop("management_mode", UNSET)
        management_mode: AdminComputeServerManagementMode | Unset
        if isinstance(_management_mode, Unset):
            management_mode = UNSET
        else:
            management_mode = AdminComputeServerManagementMode(_management_mode)

        def _parse_comp_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        comp_reason = _parse_comp_reason(d.pop("comp_reason", UNSET))

        def _parse_review_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                review_on_type_0 = datetime.date.fromisoformat(data)

                return review_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        review_on = _parse_review_on(d.pop("review_on", UNSET))

        comp_backups_free = d.pop("comp_backups_free", UNSET)

        comp_backups_allowed = d.pop("comp_backups_allowed", UNSET)

        _management = d.pop("management", UNSET)
        management: AdminComputeServerManagement | Unset
        if isinstance(_management, Unset):
            management = UNSET
        else:
            management = AdminComputeServerManagement(_management)

        _management_state = d.pop("management_state", UNSET)
        management_state: AdminComputeServerManagementState | Unset
        if isinstance(_management_state, Unset):
            management_state = UNSET
        else:
            management_state = AdminComputeServerManagementState(_management_state)

        management_message = d.pop("management_message", UNSET)

        connected = d.pop("connected", UNSET)

        def _parse_panel_box(data: object) -> AdminComputeServerPanelBoxType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                panel_box_type_0 = AdminComputeServerPanelBoxType0.from_dict(data)

                return panel_box_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminComputeServerPanelBoxType0 | None | Unset, data)

        panel_box = _parse_panel_box(d.pop("panel_box", UNSET))

        provider = d.pop("provider", UNSET)

        vendor_server_id = d.pop("vendor_server_id", UNSET)

        def _parse_vendor_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                vendor_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return vendor_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        vendor_checked_at = _parse_vendor_checked_at(d.pop("vendor_checked_at", UNSET))

        def _parse_vendor_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                vendor_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return vendor_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        vendor_seen_at = _parse_vendor_seen_at(d.pop("vendor_seen_at", UNSET))

        def _parse_vendor_missing_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                vendor_missing_since_type_0 = datetime.datetime.fromisoformat(data)

                return vendor_missing_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        vendor_missing_since = _parse_vendor_missing_since(d.pop("vendor_missing_since", UNSET))

        def _parse_add_on(data: object) -> AdminComputeServerAddOnType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                add_on_type_0 = AdminComputeServerAddOnType0.from_dict(data)

                return add_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminComputeServerAddOnType0 | None | Unset, data)

        add_on = _parse_add_on(d.pop("add_on", UNSET))

        admin_compute_server = cls(
            id=id,
            org_id=org_id,
            name=name,
            deploy_target=deploy_target,
            plan_code=plan_code,
            zone=zone,
            status=status,
            power_state=power_state,
            suspended=suspended,
            suspension_reason=suspension_reason,
            management_mode=management_mode,
            comp_reason=comp_reason,
            review_on=review_on,
            comp_backups_free=comp_backups_free,
            comp_backups_allowed=comp_backups_allowed,
            management=management,
            management_state=management_state,
            management_message=management_message,
            connected=connected,
            panel_box=panel_box,
            provider=provider,
            vendor_server_id=vendor_server_id,
            vendor_checked_at=vendor_checked_at,
            vendor_seen_at=vendor_seen_at,
            vendor_missing_since=vendor_missing_since,
            add_on=add_on,
        )

        return admin_compute_server
