from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_move_needs import AiMoveNeeds
from ..models.ai_move_staff_cancel_reason import AiMoveStaffCancelReason
from ..models.ai_move_staff_watch import AiMoveStaffWatch
from ..models.ai_move_stage import AiMoveStage
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_move_access_report import AiMoveAccessReport
    from ..models.ai_move_checks import AiMoveChecks
    from ..models.ai_move_existing_site_type_0 import AiMoveExistingSiteType0
    from ..models.ai_move_fit import AiMoveFit
    from ..models.ai_move_health import AiMoveHealth
    from ..models.ai_move_inventory import AiMoveInventory
    from ..models.ai_move_progress import AiMoveProgress
    from ..models.ai_move_staff_access import AiMoveStaffAccess
    from ..models.ai_move_staff_tls_offer import AiMoveStaffTlsOffer
    from ..models.ai_move_staff_tls_pin import AiMoveStaffTlsPin


T = TypeVar("T", bound="AiMoveStaff")


@_attrs_define
class AiMoveStaff:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        target_domain (str):
        stage (AiMoveStage):
        paused (bool):
        taken_over (bool): A person from our migration team has taken it over.
        platform (str):
        source_urls (list[str]):
        access_kinds (list[str]):
        created_at (datetime.datetime | None):
        progress (AiMoveProgress): Where the move has got (owner row 1105#11). `step` of `steps` on the customer's path
            (a waiting stage sits on the step it waits in); `phase` of the copy; files, databases, mailboxes and bytes done
            of total; the copy rate and an estimate of the time left (only while files are being copied); `stalled` once
            files are still to copy and nothing has moved for 5 minutes; `retrying` while our own check is being re-run.
        site_id (None | Unset | UUID):
        product_line (str | Unset):
        access_report (AiMoveAccessReport | Unset): Per access kind, `ok` or the refusal code of the last check.
        route (str | Unset): The route chosen (ssh, cpanel, plesk, directadmin, ftp).
        inventory (AiMoveInventory | Unset):
        fit (AiMoveFit | Unset): The plan-fit verdict and any upgrade offered (engine-quoted).
        approx_size (str | Unset):
        move_items (list[str] | Unset):
        cutover_window (str | Unset):
        timezone (str | Unset):
        ticket_id (None | Unset | UUID):
        migration_job_id (None | Unset | UUID): The site migration this move started (copying onwards); its rollback
            state is on GET /v1/sites/{site_id}/migrations.
        checks (AiMoveChecks | Unset): The switch-over verdict: `preview`, `app`, `passed` (both), then `live` after the
            switch-over.
        go_at (datetime.datetime | None | Unset): When the GO was given.
        cutover_scheduled_at (datetime.datetime | None | Unset): The minute the customer booked for the switch-over
            (P4-051); it becomes the GO when it arrives, if the copy has passed its checks.
        needs (AiMoveNeeds | Unset): What a waiting move is asking the customer for. `replace_existing`: the domain is
            already on another site of this organisation (`existing_site`) — confirm with `replace_site_id` on the access
            form. `address_in_use` (stage `needs_staff`): another organisation holds the address, so no site can be created
            for it here; the customer chooses another address or contacts support. Who holds it is never said.
        existing_site (AiMoveExistingSiteType0 | None | Unset): When `needs` is `replace_existing`: the site in this
            organisation that already holds the domain.
        preview_url (str | Unset): The preview address, while waiting to switch over.
        extra_purchase_id (None | Unset | UUID):
        started_by_staff (bool | Unset):
        updated_at (datetime.datetime | None | Unset):
        completed_at (datetime.datetime | None | Unset):
        health (AiMoveHealth | Unset): The honest state beside the stage (owner row 1107#24). `on_track`: inside the
            time the stage normally takes. `slow`: past it, still working. `self_healing`: our AI hit a problem of ours and
            is retrying it on its own (`attempts` so far). `with_team`: the AI could not fix it and a person from our
            migration team has it. `since`: when the move entered its current stage.
        restarted_as (None | Unset | UUID): When the customer restarted this move: the fresh move that replaced it.
        can_restart (bool | Unset): Whether `POST .../restart` would start a fresh move now.
        access (AiMoveStaffAccess | Unset): Hosts and ports only — never a secret.
        contact_name (str | Unset):
        contact_email (str | Unset):
        notes (str | Unset):
        route_reason (str | Unset):
        last_error (str | Unset):
        taken_over_by (str | Unset):
        credentials_held (bool | Unset):
        workflow_id (str | Unset):
        watch (AiMoveStaffWatch | Unset): Set while no move on this panel has ever reached `done`: a person watches this
            one end to end (owner, 2026-10-22).
        tls_offer (AiMoveStaffTlsOffer | Unset): A panel certificate we could not verify, shown to the customer to
            confirm: host, port, sha256, seen_at, confirmed_at.
        tls_pin (AiMoveStaffTlsPin | Unset): The staff pin on that certificate for this move only: host, port, sha256,
            by, at. Empty when none.
        cancel_reason (AiMoveStaffCancelReason | Unset): Why a cancelled move was cancelled (P4-041). Empty while the
            move is not cancelled; `unrecorded` for one cancelled before reasons existed whose evidence named no cause.
        cancel_detail (str | Unset): Who or what cancelled it, in words (the staff note when one was given).
    """

    id: UUID
    org_id: UUID
    target_domain: str
    stage: AiMoveStage
    paused: bool
    taken_over: bool
    platform: str
    source_urls: list[str]
    access_kinds: list[str]
    created_at: datetime.datetime | None
    progress: AiMoveProgress
    site_id: None | Unset | UUID = UNSET
    product_line: str | Unset = UNSET
    access_report: AiMoveAccessReport | Unset = UNSET
    route: str | Unset = UNSET
    inventory: AiMoveInventory | Unset = UNSET
    fit: AiMoveFit | Unset = UNSET
    approx_size: str | Unset = UNSET
    move_items: list[str] | Unset = UNSET
    cutover_window: str | Unset = UNSET
    timezone: str | Unset = UNSET
    ticket_id: None | Unset | UUID = UNSET
    migration_job_id: None | Unset | UUID = UNSET
    checks: AiMoveChecks | Unset = UNSET
    go_at: datetime.datetime | None | Unset = UNSET
    cutover_scheduled_at: datetime.datetime | None | Unset = UNSET
    needs: AiMoveNeeds | Unset = UNSET
    existing_site: AiMoveExistingSiteType0 | None | Unset = UNSET
    preview_url: str | Unset = UNSET
    extra_purchase_id: None | Unset | UUID = UNSET
    started_by_staff: bool | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    completed_at: datetime.datetime | None | Unset = UNSET
    health: AiMoveHealth | Unset = UNSET
    restarted_as: None | Unset | UUID = UNSET
    can_restart: bool | Unset = UNSET
    access: AiMoveStaffAccess | Unset = UNSET
    contact_name: str | Unset = UNSET
    contact_email: str | Unset = UNSET
    notes: str | Unset = UNSET
    route_reason: str | Unset = UNSET
    last_error: str | Unset = UNSET
    taken_over_by: str | Unset = UNSET
    credentials_held: bool | Unset = UNSET
    workflow_id: str | Unset = UNSET
    watch: AiMoveStaffWatch | Unset = UNSET
    tls_offer: AiMoveStaffTlsOffer | Unset = UNSET
    tls_pin: AiMoveStaffTlsPin | Unset = UNSET
    cancel_reason: AiMoveStaffCancelReason | Unset = UNSET
    cancel_detail: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ai_move_existing_site_type_0 import AiMoveExistingSiteType0  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        target_domain = self.target_domain

        stage = self.stage.value

        paused = self.paused

        taken_over = self.taken_over

        platform = self.platform

        source_urls = self.source_urls

        access_kinds = self.access_kinds

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        progress = self.progress.to_dict()

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        product_line = self.product_line

        access_report: dict[str, Any] | Unset = UNSET
        if not isinstance(self.access_report, Unset):
            access_report = self.access_report.to_dict()

        route = self.route

        inventory: dict[str, Any] | Unset = UNSET
        if not isinstance(self.inventory, Unset):
            inventory = self.inventory.to_dict()

        fit: dict[str, Any] | Unset = UNSET
        if not isinstance(self.fit, Unset):
            fit = self.fit.to_dict()

        approx_size = self.approx_size

        move_items: list[str] | Unset = UNSET
        if not isinstance(self.move_items, Unset):
            move_items = self.move_items

        cutover_window = self.cutover_window

        timezone = self.timezone

        ticket_id: None | str | Unset
        if isinstance(self.ticket_id, Unset):
            ticket_id = UNSET
        elif isinstance(self.ticket_id, UUID):
            ticket_id = str(self.ticket_id)
        else:
            ticket_id = self.ticket_id

        migration_job_id: None | str | Unset
        if isinstance(self.migration_job_id, Unset):
            migration_job_id = UNSET
        elif isinstance(self.migration_job_id, UUID):
            migration_job_id = str(self.migration_job_id)
        else:
            migration_job_id = self.migration_job_id

        checks: dict[str, Any] | Unset = UNSET
        if not isinstance(self.checks, Unset):
            checks = self.checks.to_dict()

        go_at: None | str | Unset
        if isinstance(self.go_at, Unset):
            go_at = UNSET
        elif isinstance(self.go_at, datetime.datetime):
            go_at = self.go_at.isoformat()
        else:
            go_at = self.go_at

        cutover_scheduled_at: None | str | Unset
        if isinstance(self.cutover_scheduled_at, Unset):
            cutover_scheduled_at = UNSET
        elif isinstance(self.cutover_scheduled_at, datetime.datetime):
            cutover_scheduled_at = self.cutover_scheduled_at.isoformat()
        else:
            cutover_scheduled_at = self.cutover_scheduled_at

        needs: str | Unset = UNSET
        if not isinstance(self.needs, Unset):
            needs = self.needs.value

        existing_site: dict[str, Any] | None | Unset
        if isinstance(self.existing_site, Unset):
            existing_site = UNSET
        elif isinstance(self.existing_site, AiMoveExistingSiteType0):
            existing_site = self.existing_site.to_dict()
        else:
            existing_site = self.existing_site

        preview_url = self.preview_url

        extra_purchase_id: None | str | Unset
        if isinstance(self.extra_purchase_id, Unset):
            extra_purchase_id = UNSET
        elif isinstance(self.extra_purchase_id, UUID):
            extra_purchase_id = str(self.extra_purchase_id)
        else:
            extra_purchase_id = self.extra_purchase_id

        started_by_staff = self.started_by_staff

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        completed_at: None | str | Unset
        if isinstance(self.completed_at, Unset):
            completed_at = UNSET
        elif isinstance(self.completed_at, datetime.datetime):
            completed_at = self.completed_at.isoformat()
        else:
            completed_at = self.completed_at

        health: dict[str, Any] | Unset = UNSET
        if not isinstance(self.health, Unset):
            health = self.health.to_dict()

        restarted_as: None | str | Unset
        if isinstance(self.restarted_as, Unset):
            restarted_as = UNSET
        elif isinstance(self.restarted_as, UUID):
            restarted_as = str(self.restarted_as)
        else:
            restarted_as = self.restarted_as

        can_restart = self.can_restart

        access: dict[str, Any] | Unset = UNSET
        if not isinstance(self.access, Unset):
            access = self.access.to_dict()

        contact_name = self.contact_name

        contact_email = self.contact_email

        notes = self.notes

        route_reason = self.route_reason

        last_error = self.last_error

        taken_over_by = self.taken_over_by

        credentials_held = self.credentials_held

        workflow_id = self.workflow_id

        watch: str | Unset = UNSET
        if not isinstance(self.watch, Unset):
            watch = self.watch.value

        tls_offer: dict[str, Any] | Unset = UNSET
        if not isinstance(self.tls_offer, Unset):
            tls_offer = self.tls_offer.to_dict()

        tls_pin: dict[str, Any] | Unset = UNSET
        if not isinstance(self.tls_pin, Unset):
            tls_pin = self.tls_pin.to_dict()

        cancel_reason: str | Unset = UNSET
        if not isinstance(self.cancel_reason, Unset):
            cancel_reason = self.cancel_reason.value

        cancel_detail = self.cancel_detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "target_domain": target_domain,
                "stage": stage,
                "paused": paused,
                "taken_over": taken_over,
                "platform": platform,
                "source_urls": source_urls,
                "access_kinds": access_kinds,
                "created_at": created_at,
                "progress": progress,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if access_report is not UNSET:
            field_dict["access_report"] = access_report
        if route is not UNSET:
            field_dict["route"] = route
        if inventory is not UNSET:
            field_dict["inventory"] = inventory
        if fit is not UNSET:
            field_dict["fit"] = fit
        if approx_size is not UNSET:
            field_dict["approx_size"] = approx_size
        if move_items is not UNSET:
            field_dict["move_items"] = move_items
        if cutover_window is not UNSET:
            field_dict["cutover_window"] = cutover_window
        if timezone is not UNSET:
            field_dict["timezone"] = timezone
        if ticket_id is not UNSET:
            field_dict["ticket_id"] = ticket_id
        if migration_job_id is not UNSET:
            field_dict["migration_job_id"] = migration_job_id
        if checks is not UNSET:
            field_dict["checks"] = checks
        if go_at is not UNSET:
            field_dict["go_at"] = go_at
        if cutover_scheduled_at is not UNSET:
            field_dict["cutover_scheduled_at"] = cutover_scheduled_at
        if needs is not UNSET:
            field_dict["needs"] = needs
        if existing_site is not UNSET:
            field_dict["existing_site"] = existing_site
        if preview_url is not UNSET:
            field_dict["preview_url"] = preview_url
        if extra_purchase_id is not UNSET:
            field_dict["extra_purchase_id"] = extra_purchase_id
        if started_by_staff is not UNSET:
            field_dict["started_by_staff"] = started_by_staff
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if completed_at is not UNSET:
            field_dict["completed_at"] = completed_at
        if health is not UNSET:
            field_dict["health"] = health
        if restarted_as is not UNSET:
            field_dict["restarted_as"] = restarted_as
        if can_restart is not UNSET:
            field_dict["can_restart"] = can_restart
        if access is not UNSET:
            field_dict["access"] = access
        if contact_name is not UNSET:
            field_dict["contact_name"] = contact_name
        if contact_email is not UNSET:
            field_dict["contact_email"] = contact_email
        if notes is not UNSET:
            field_dict["notes"] = notes
        if route_reason is not UNSET:
            field_dict["route_reason"] = route_reason
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if taken_over_by is not UNSET:
            field_dict["taken_over_by"] = taken_over_by
        if credentials_held is not UNSET:
            field_dict["credentials_held"] = credentials_held
        if workflow_id is not UNSET:
            field_dict["workflow_id"] = workflow_id
        if watch is not UNSET:
            field_dict["watch"] = watch
        if tls_offer is not UNSET:
            field_dict["tls_offer"] = tls_offer
        if tls_pin is not UNSET:
            field_dict["tls_pin"] = tls_pin
        if cancel_reason is not UNSET:
            field_dict["cancel_reason"] = cancel_reason
        if cancel_detail is not UNSET:
            field_dict["cancel_detail"] = cancel_detail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_move_access_report import AiMoveAccessReport  # noqa: PLC0415
        from ..models.ai_move_checks import AiMoveChecks  # noqa: PLC0415
        from ..models.ai_move_existing_site_type_0 import AiMoveExistingSiteType0  # noqa: PLC0415
        from ..models.ai_move_fit import AiMoveFit  # noqa: PLC0415
        from ..models.ai_move_health import AiMoveHealth  # noqa: PLC0415
        from ..models.ai_move_inventory import AiMoveInventory  # noqa: PLC0415
        from ..models.ai_move_progress import AiMoveProgress  # noqa: PLC0415
        from ..models.ai_move_staff_access import AiMoveStaffAccess  # noqa: PLC0415
        from ..models.ai_move_staff_tls_offer import AiMoveStaffTlsOffer  # noqa: PLC0415
        from ..models.ai_move_staff_tls_pin import AiMoveStaffTlsPin  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        target_domain = d.pop("target_domain")

        stage = AiMoveStage(d.pop("stage"))

        paused = d.pop("paused")

        taken_over = d.pop("taken_over")

        platform = d.pop("platform")

        source_urls = cast(list[str], d.pop("source_urls"))

        access_kinds = cast(list[str], d.pop("access_kinds"))

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        progress = AiMoveProgress.from_dict(d.pop("progress"))

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        product_line = d.pop("product_line", UNSET)

        _access_report = d.pop("access_report", UNSET)
        access_report: AiMoveAccessReport | Unset
        if isinstance(_access_report, Unset):
            access_report = UNSET
        else:
            access_report = AiMoveAccessReport.from_dict(_access_report)

        route = d.pop("route", UNSET)

        _inventory = d.pop("inventory", UNSET)
        inventory: AiMoveInventory | Unset
        if isinstance(_inventory, Unset):
            inventory = UNSET
        else:
            inventory = AiMoveInventory.from_dict(_inventory)

        _fit = d.pop("fit", UNSET)
        fit: AiMoveFit | Unset
        if isinstance(_fit, Unset):
            fit = UNSET
        else:
            fit = AiMoveFit.from_dict(_fit)

        approx_size = d.pop("approx_size", UNSET)

        move_items = cast(list[str], d.pop("move_items", UNSET))

        cutover_window = d.pop("cutover_window", UNSET)

        timezone = d.pop("timezone", UNSET)

        def _parse_ticket_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ticket_id_type_0 = UUID(data)

                return ticket_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        ticket_id = _parse_ticket_id(d.pop("ticket_id", UNSET))

        def _parse_migration_job_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                migration_job_id_type_0 = UUID(data)

                return migration_job_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        migration_job_id = _parse_migration_job_id(d.pop("migration_job_id", UNSET))

        _checks = d.pop("checks", UNSET)
        checks: AiMoveChecks | Unset
        if isinstance(_checks, Unset):
            checks = UNSET
        else:
            checks = AiMoveChecks.from_dict(_checks)

        def _parse_go_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                go_at_type_0 = datetime.datetime.fromisoformat(data)

                return go_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        go_at = _parse_go_at(d.pop("go_at", UNSET))

        def _parse_cutover_scheduled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cutover_scheduled_at_type_0 = datetime.datetime.fromisoformat(data)

                return cutover_scheduled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        cutover_scheduled_at = _parse_cutover_scheduled_at(d.pop("cutover_scheduled_at", UNSET))

        _needs = d.pop("needs", UNSET)
        needs: AiMoveNeeds | Unset
        if isinstance(_needs, Unset):
            needs = UNSET
        else:
            needs = AiMoveNeeds(_needs)

        def _parse_existing_site(data: object) -> AiMoveExistingSiteType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                existing_site_type_0 = AiMoveExistingSiteType0.from_dict(data)

                return existing_site_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AiMoveExistingSiteType0 | None | Unset, data)

        existing_site = _parse_existing_site(d.pop("existing_site", UNSET))

        preview_url = d.pop("preview_url", UNSET)

        def _parse_extra_purchase_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                extra_purchase_id_type_0 = UUID(data)

                return extra_purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        extra_purchase_id = _parse_extra_purchase_id(d.pop("extra_purchase_id", UNSET))

        started_by_staff = d.pop("started_by_staff", UNSET)

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        def _parse_completed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                completed_at_type_0 = datetime.datetime.fromisoformat(data)

                return completed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        completed_at = _parse_completed_at(d.pop("completed_at", UNSET))

        _health = d.pop("health", UNSET)
        health: AiMoveHealth | Unset
        if isinstance(_health, Unset):
            health = UNSET
        else:
            health = AiMoveHealth.from_dict(_health)

        def _parse_restarted_as(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restarted_as_type_0 = UUID(data)

                return restarted_as_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        restarted_as = _parse_restarted_as(d.pop("restarted_as", UNSET))

        can_restart = d.pop("can_restart", UNSET)

        _access = d.pop("access", UNSET)
        access: AiMoveStaffAccess | Unset
        if isinstance(_access, Unset):
            access = UNSET
        else:
            access = AiMoveStaffAccess.from_dict(_access)

        contact_name = d.pop("contact_name", UNSET)

        contact_email = d.pop("contact_email", UNSET)

        notes = d.pop("notes", UNSET)

        route_reason = d.pop("route_reason", UNSET)

        last_error = d.pop("last_error", UNSET)

        taken_over_by = d.pop("taken_over_by", UNSET)

        credentials_held = d.pop("credentials_held", UNSET)

        workflow_id = d.pop("workflow_id", UNSET)

        _watch = d.pop("watch", UNSET)
        watch: AiMoveStaffWatch | Unset
        if isinstance(_watch, Unset):
            watch = UNSET
        else:
            watch = AiMoveStaffWatch(_watch)

        _tls_offer = d.pop("tls_offer", UNSET)
        tls_offer: AiMoveStaffTlsOffer | Unset
        if isinstance(_tls_offer, Unset):
            tls_offer = UNSET
        else:
            tls_offer = AiMoveStaffTlsOffer.from_dict(_tls_offer)

        _tls_pin = d.pop("tls_pin", UNSET)
        tls_pin: AiMoveStaffTlsPin | Unset
        if isinstance(_tls_pin, Unset):
            tls_pin = UNSET
        else:
            tls_pin = AiMoveStaffTlsPin.from_dict(_tls_pin)

        _cancel_reason = d.pop("cancel_reason", UNSET)
        cancel_reason: AiMoveStaffCancelReason | Unset
        if isinstance(_cancel_reason, Unset):
            cancel_reason = UNSET
        else:
            cancel_reason = AiMoveStaffCancelReason(_cancel_reason)

        cancel_detail = d.pop("cancel_detail", UNSET)

        ai_move_staff = cls(
            id=id,
            org_id=org_id,
            target_domain=target_domain,
            stage=stage,
            paused=paused,
            taken_over=taken_over,
            platform=platform,
            source_urls=source_urls,
            access_kinds=access_kinds,
            created_at=created_at,
            progress=progress,
            site_id=site_id,
            product_line=product_line,
            access_report=access_report,
            route=route,
            inventory=inventory,
            fit=fit,
            approx_size=approx_size,
            move_items=move_items,
            cutover_window=cutover_window,
            timezone=timezone,
            ticket_id=ticket_id,
            migration_job_id=migration_job_id,
            checks=checks,
            go_at=go_at,
            cutover_scheduled_at=cutover_scheduled_at,
            needs=needs,
            existing_site=existing_site,
            preview_url=preview_url,
            extra_purchase_id=extra_purchase_id,
            started_by_staff=started_by_staff,
            updated_at=updated_at,
            completed_at=completed_at,
            health=health,
            restarted_as=restarted_as,
            can_restart=can_restart,
            access=access,
            contact_name=contact_name,
            contact_email=contact_email,
            notes=notes,
            route_reason=route_reason,
            last_error=last_error,
            taken_over_by=taken_over_by,
            credentials_held=credentials_held,
            workflow_id=workflow_id,
            watch=watch,
            tls_offer=tls_offer,
            tls_pin=tls_pin,
            cancel_reason=cancel_reason,
            cancel_detail=cancel_detail,
        )

        ai_move_staff.additional_properties = d
        return ai_move_staff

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
