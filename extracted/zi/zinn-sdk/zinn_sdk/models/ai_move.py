from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_move_mail_follows_switch import AiMoveMailFollowsSwitch
from ..models.ai_move_needs import AiMoveNeeds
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


T = TypeVar("T", bound="AiMove")


@_attrs_define
class AiMove:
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
        cutover_scheduled_at (datetime.datetime | None | Unset): The minute the customer booked for the switch-over; it
            becomes the GO when it arrives, if the copy has passed its checks.
        needs (AiMoveNeeds | Unset): What a waiting move is asking the customer for. `replace_existing`: the domain is
            already on another site of this organisation (`existing_site`) — confirm with `replace_site_id` on the access
            form. `address_in_use` (stage `needs_staff`): another organisation holds the address, so no site can be created
            for it here; the customer chooses another address or contacts support. Who holds it is never said.
        existing_site (AiMoveExistingSiteType0 | None | Unset): When `needs` is `replace_existing`: the site in this
            organisation that already holds the domain.
        preview_url (str | Unset): The preview address, while waiting to switch over.
        mail_follows_switch (AiMoveMailFollowsSwitch | Unset): While waiting for the GO: whether the domain's email
            moves with it, because the domain publishes no MX record. `copied` = new email then arrives in the mailboxes
            copied here; `not_copied` = it stops arriving at the old server and no mailboxes were copied; empty = the GO
            does not touch email.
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
    mail_follows_switch: AiMoveMailFollowsSwitch | Unset = UNSET
    extra_purchase_id: None | Unset | UUID = UNSET
    started_by_staff: bool | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    completed_at: datetime.datetime | None | Unset = UNSET
    health: AiMoveHealth | Unset = UNSET
    restarted_as: None | Unset | UUID = UNSET
    can_restart: bool | Unset = UNSET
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

        mail_follows_switch: str | Unset = UNSET
        if not isinstance(self.mail_follows_switch, Unset):
            mail_follows_switch = self.mail_follows_switch.value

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
        if mail_follows_switch is not UNSET:
            field_dict["mail_follows_switch"] = mail_follows_switch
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

        _mail_follows_switch = d.pop("mail_follows_switch", UNSET)
        mail_follows_switch: AiMoveMailFollowsSwitch | Unset
        if isinstance(_mail_follows_switch, Unset):
            mail_follows_switch = UNSET
        else:
            mail_follows_switch = AiMoveMailFollowsSwitch(_mail_follows_switch)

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

        ai_move = cls(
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
            mail_follows_switch=mail_follows_switch,
            extra_purchase_id=extra_purchase_id,
            started_by_staff=started_by_staff,
            updated_at=updated_at,
            completed_at=completed_at,
            health=health,
            restarted_as=restarted_as,
            can_restart=can_restart,
        )

        ai_move.additional_properties = d
        return ai_move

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
