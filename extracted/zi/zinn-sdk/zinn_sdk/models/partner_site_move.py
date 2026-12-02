from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_site_move_dns_case import PartnerSiteMoveDnsCase
from ..models.partner_site_move_status import PartnerSiteMoveStatus
from ..models.partner_site_move_step import PartnerSiteMoveStep
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_site_move_checks import PartnerSiteMoveChecks
    from ..models.partner_site_move_origin import PartnerSiteMoveOrigin
    from ..models.partner_site_move_progress import PartnerSiteMoveProgress
    from ..models.partner_site_move_switch import PartnerSiteMoveSwitch
    from ..models.partner_site_move_tls import PartnerSiteMoveTls


T = TypeVar("T", bound="PartnerSiteMove")


@_attrs_define
class PartnerSiteMove:
    """
    Attributes:
        id (UUID):
        status (PartnerSiteMoveStatus): `imported` — built and answering on `preview_url`; switch DNS, then call
            `goLivePartnerSiteMove`. `live` — the domain is served by us over HTTPS; only now delete the original.
        domain (str):
        app (str):
        subscription_id (UUID):
        v2_site_id (None | UUID): Our site id, once the site exists.
        source_ref (str):
        replaced_site (bool): Whether the move imported into an existing empty site.
        preview_url (str): An `https` address that serves the imported site with no DNS change, or `""` until
            `imported`.
        origin (PartnerSiteMoveOrigin): What the domain's web record must point at. Publish an `A` to each `a` address;
            `aaaa` is empty while the box has no IPv6 — publish no `AAAA` then.
        tls (PartnerSiteMoveTls):
        checks (PartnerSiteMoveChecks): What we measured on the preview after the import.
        error_code (str):
        error (str):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        live_at (datetime.datetime | None):
        step (PartnerSiteMoveStep | Unset): Where the move is, finer than `status` — show it with `progress` and
            `elapsed_seconds` so a long import never looks crashed. There is no size limit and no clock on a move's size
            (D28455), so a large move is simply long. **`waiting_for_space`**: the server is short of disk for this archive;
            the move re-checks every 10 minutes by itself (`progress.unit` `mb_free`: `done` = free MB on the server,
            `total` = MB it needs) and continues — never a refusal, `status` stays `importing`. **Is it advancing?** While
            `status` is `importing` the platform re-reads the server every ~10 s and writes `updated_at` each time it gets
            an answer: `progress.done` rises during `downloading` (`bytes`) and `importing_files` (`files`);
            `importing_database` has no counter (only `step_started_at` and `updated_at`). **A real stall** is `updated_at`
            not moving for 15 minutes while `status` is `importing` (we have lost the server), or `progress.done` not moving
            for 60 minutes in `downloading`/`importing_files`. A long `importing_database` or a `waiting_for_space` is not a
            stall.
        progress (PartnerSiteMoveProgress | Unset): Measured on the hosting box while it applies the archive. `null`
            means not known yet — never zero.
        started_at (datetime.datetime | Unset):
        step_started_at (datetime.datetime | None | Unset):
        elapsed_seconds (int | Unset):
        retryable (bool | Unset):
        dns_case (PartnerSiteMoveDnsCase | Unset):
        dns_holder (str | Unset):
        switch (PartnerSiteMoveSwitch | Unset): EXACTLY what to publish for the domain to be served by us.
        rollback_advised (bool | Unset): Your switch did not take within the attempt: restore the records you saved in
            `dns.current`. The original never stopped serving.
        waiting_since (datetime.datetime | None | Unset):
        reminders_sent (int | Unset):
        extra_disk_mb (int | Unset): Free disk space (MB) this move gave the site on top of its plan so the move could
            land whatever its size (D28455). `0` when the plan's own space was enough. Always present.
        extra_disk_expires_at (datetime.datetime | None | Unset): When `extra_disk_mb` ends: **7 days after `live_at`**
            (D28457). `null` while the move is still running (the extra is open-ended until it goes live) or when there is
            no extra. Nothing is deleted then: the site's disk ceiling returns to the plan's, and the ordinary quota
            warnings, and a freeze on writes if the site stays over, take over. The customer is told at go-live and again 48
            hours before — show the date beside the move so they can upgrade or clean up in time. A retried move re-opens it
            until its new go-live.
    """

    id: UUID
    status: PartnerSiteMoveStatus
    domain: str
    app: str
    subscription_id: UUID
    v2_site_id: None | UUID
    source_ref: str
    replaced_site: bool
    preview_url: str
    origin: PartnerSiteMoveOrigin
    tls: PartnerSiteMoveTls
    checks: PartnerSiteMoveChecks
    error_code: str
    error: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    live_at: datetime.datetime | None
    step: PartnerSiteMoveStep | Unset = UNSET
    progress: PartnerSiteMoveProgress | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    step_started_at: datetime.datetime | None | Unset = UNSET
    elapsed_seconds: int | Unset = UNSET
    retryable: bool | Unset = UNSET
    dns_case: PartnerSiteMoveDnsCase | Unset = UNSET
    dns_holder: str | Unset = UNSET
    switch: PartnerSiteMoveSwitch | Unset = UNSET
    rollback_advised: bool | Unset = UNSET
    waiting_since: datetime.datetime | None | Unset = UNSET
    reminders_sent: int | Unset = UNSET
    extra_disk_mb: int | Unset = UNSET
    extra_disk_expires_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        domain = self.domain

        app = self.app

        subscription_id = str(self.subscription_id)

        v2_site_id: None | str
        if isinstance(self.v2_site_id, UUID):
            v2_site_id = str(self.v2_site_id)
        else:
            v2_site_id = self.v2_site_id

        source_ref = self.source_ref

        replaced_site = self.replaced_site

        preview_url = self.preview_url

        origin = self.origin.to_dict()

        tls = self.tls.to_dict()

        checks = self.checks.to_dict()

        error_code = self.error_code

        error = self.error

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        live_at: None | str
        if isinstance(self.live_at, datetime.datetime):
            live_at = self.live_at.isoformat()
        else:
            live_at = self.live_at

        step: str | Unset = UNSET
        if not isinstance(self.step, Unset):
            step = self.step.value

        progress: dict[str, Any] | Unset = UNSET
        if not isinstance(self.progress, Unset):
            progress = self.progress.to_dict()

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        step_started_at: None | str | Unset
        if isinstance(self.step_started_at, Unset):
            step_started_at = UNSET
        elif isinstance(self.step_started_at, datetime.datetime):
            step_started_at = self.step_started_at.isoformat()
        else:
            step_started_at = self.step_started_at

        elapsed_seconds = self.elapsed_seconds

        retryable = self.retryable

        dns_case: str | Unset = UNSET
        if not isinstance(self.dns_case, Unset):
            dns_case = self.dns_case.value

        dns_holder = self.dns_holder

        switch: dict[str, Any] | Unset = UNSET
        if not isinstance(self.switch, Unset):
            switch = self.switch.to_dict()

        rollback_advised = self.rollback_advised

        waiting_since: None | str | Unset
        if isinstance(self.waiting_since, Unset):
            waiting_since = UNSET
        elif isinstance(self.waiting_since, datetime.datetime):
            waiting_since = self.waiting_since.isoformat()
        else:
            waiting_since = self.waiting_since

        reminders_sent = self.reminders_sent

        extra_disk_mb = self.extra_disk_mb

        extra_disk_expires_at: None | str | Unset
        if isinstance(self.extra_disk_expires_at, Unset):
            extra_disk_expires_at = UNSET
        elif isinstance(self.extra_disk_expires_at, datetime.datetime):
            extra_disk_expires_at = self.extra_disk_expires_at.isoformat()
        else:
            extra_disk_expires_at = self.extra_disk_expires_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "domain": domain,
                "app": app,
                "subscription_id": subscription_id,
                "v2_site_id": v2_site_id,
                "source_ref": source_ref,
                "replaced_site": replaced_site,
                "preview_url": preview_url,
                "origin": origin,
                "tls": tls,
                "checks": checks,
                "error_code": error_code,
                "error": error,
                "created_at": created_at,
                "updated_at": updated_at,
                "live_at": live_at,
            }
        )
        if step is not UNSET:
            field_dict["step"] = step
        if progress is not UNSET:
            field_dict["progress"] = progress
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if step_started_at is not UNSET:
            field_dict["step_started_at"] = step_started_at
        if elapsed_seconds is not UNSET:
            field_dict["elapsed_seconds"] = elapsed_seconds
        if retryable is not UNSET:
            field_dict["retryable"] = retryable
        if dns_case is not UNSET:
            field_dict["dns_case"] = dns_case
        if dns_holder is not UNSET:
            field_dict["dns_holder"] = dns_holder
        if switch is not UNSET:
            field_dict["switch"] = switch
        if rollback_advised is not UNSET:
            field_dict["rollback_advised"] = rollback_advised
        if waiting_since is not UNSET:
            field_dict["waiting_since"] = waiting_since
        if reminders_sent is not UNSET:
            field_dict["reminders_sent"] = reminders_sent
        if extra_disk_mb is not UNSET:
            field_dict["extra_disk_mb"] = extra_disk_mb
        if extra_disk_expires_at is not UNSET:
            field_dict["extra_disk_expires_at"] = extra_disk_expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_site_move_checks import PartnerSiteMoveChecks  # noqa: PLC0415
        from ..models.partner_site_move_origin import PartnerSiteMoveOrigin  # noqa: PLC0415
        from ..models.partner_site_move_progress import PartnerSiteMoveProgress  # noqa: PLC0415
        from ..models.partner_site_move_switch import PartnerSiteMoveSwitch  # noqa: PLC0415
        from ..models.partner_site_move_tls import PartnerSiteMoveTls  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = PartnerSiteMoveStatus(d.pop("status"))

        domain = d.pop("domain")

        app = d.pop("app")

        subscription_id = UUID(d.pop("subscription_id"))

        def _parse_v2_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                v2_site_id_type_0 = UUID(data)

                return v2_site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        v2_site_id = _parse_v2_site_id(d.pop("v2_site_id"))

        source_ref = d.pop("source_ref")

        replaced_site = d.pop("replaced_site")

        preview_url = d.pop("preview_url")

        origin = PartnerSiteMoveOrigin.from_dict(d.pop("origin"))

        tls = PartnerSiteMoveTls.from_dict(d.pop("tls"))

        checks = PartnerSiteMoveChecks.from_dict(d.pop("checks"))

        error_code = d.pop("error_code")

        error = d.pop("error")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        def _parse_live_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                live_at_type_0 = datetime.datetime.fromisoformat(data)

                return live_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        live_at = _parse_live_at(d.pop("live_at"))

        _step = d.pop("step", UNSET)
        step: PartnerSiteMoveStep | Unset
        if isinstance(_step, Unset):
            step = UNSET
        else:
            step = PartnerSiteMoveStep(_step)

        _progress = d.pop("progress", UNSET)
        progress: PartnerSiteMoveProgress | Unset
        if isinstance(_progress, Unset):
            progress = UNSET
        else:
            progress = PartnerSiteMoveProgress.from_dict(_progress)

        _started_at = d.pop("started_at", UNSET)
        started_at: datetime.datetime | Unset
        if isinstance(_started_at, Unset):
            started_at = UNSET
        else:
            started_at = datetime.datetime.fromisoformat(_started_at)

        def _parse_step_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                step_started_at_type_0 = datetime.datetime.fromisoformat(data)

                return step_started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        step_started_at = _parse_step_started_at(d.pop("step_started_at", UNSET))

        elapsed_seconds = d.pop("elapsed_seconds", UNSET)

        retryable = d.pop("retryable", UNSET)

        _dns_case = d.pop("dns_case", UNSET)
        dns_case: PartnerSiteMoveDnsCase | Unset
        if isinstance(_dns_case, Unset):
            dns_case = UNSET
        else:
            dns_case = PartnerSiteMoveDnsCase(_dns_case)

        dns_holder = d.pop("dns_holder", UNSET)

        _switch = d.pop("switch", UNSET)
        switch: PartnerSiteMoveSwitch | Unset
        if isinstance(_switch, Unset):
            switch = UNSET
        else:
            switch = PartnerSiteMoveSwitch.from_dict(_switch)

        rollback_advised = d.pop("rollback_advised", UNSET)

        def _parse_waiting_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                waiting_since_type_0 = datetime.datetime.fromisoformat(data)

                return waiting_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        waiting_since = _parse_waiting_since(d.pop("waiting_since", UNSET))

        reminders_sent = d.pop("reminders_sent", UNSET)

        extra_disk_mb = d.pop("extra_disk_mb", UNSET)

        def _parse_extra_disk_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                extra_disk_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return extra_disk_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        extra_disk_expires_at = _parse_extra_disk_expires_at(d.pop("extra_disk_expires_at", UNSET))

        partner_site_move = cls(
            id=id,
            status=status,
            domain=domain,
            app=app,
            subscription_id=subscription_id,
            v2_site_id=v2_site_id,
            source_ref=source_ref,
            replaced_site=replaced_site,
            preview_url=preview_url,
            origin=origin,
            tls=tls,
            checks=checks,
            error_code=error_code,
            error=error,
            created_at=created_at,
            updated_at=updated_at,
            live_at=live_at,
            step=step,
            progress=progress,
            started_at=started_at,
            step_started_at=step_started_at,
            elapsed_seconds=elapsed_seconds,
            retryable=retryable,
            dns_case=dns_case,
            dns_holder=dns_holder,
            switch=switch,
            rollback_advised=rollback_advised,
            waiting_since=waiting_since,
            reminders_sent=reminders_sent,
            extra_disk_mb=extra_disk_mb,
            extra_disk_expires_at=extra_disk_expires_at,
        )

        partner_site_move.additional_properties = d
        return partner_site_move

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
