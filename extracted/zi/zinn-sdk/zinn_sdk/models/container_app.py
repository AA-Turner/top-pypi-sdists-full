from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_app_source import ContainerAppSource
from ..models.container_app_status import ContainerAppStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_app_crash_type_0 import ContainerAppCrashType0
    from ..models.container_app_env import ContainerAppEnv
    from ..models.container_app_flood_guard_limit import ContainerAppFloodGuardLimit
    from ..models.container_app_preview_type_1 import ContainerAppPreviewType1
    from ..models.container_app_processes_item import ContainerAppProcessesItem
    from ..models.container_app_runtime import ContainerAppRuntime
    from ..models.container_app_sleep import ContainerAppSleep
    from ..models.container_app_upgrade_to_type_1 import ContainerAppUpgradeToType1
    from ..models.container_backup_policy import ContainerBackupPolicy
    from ..models.container_deploy_hook import ContainerDeployHook
    from ..models.container_health_summary import ContainerHealthSummary


T = TypeVar("T", bound="ContainerApp")


@_attrs_define
class ContainerApp:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        name (str):
        slug (str):
        host (str): The app's free address, `<label>.<containers domain>`: the name the customer picked
            (`changeContainerAddress`), else the slug it was created with.
        plan (str):
        location (str): Where the app runs, a `code` of `listContainers`' `locations`.
        status (ContainerAppStatus): `sleeping`: a free app with no request for `sleep.idle_minutes` runs 0 replicas;
            its address serves a branded "waking up" page and the first request wakes it (it turns `running` again within
            seconds). Paid plans never sleep. `suspended`: stopped (0 replicas, releases and secrets kept) because the plan
            paying for the app is not paid up; it starts again once it is.
        status_detail (str):
        crash (ContainerAppCrashType0 | None): Why the app is not serving, machine-readable so a screen can explain it
            in the customer's language (written by the health sweep; null while it serves). `exited`: the process ended
            right after starting (`exit_code`; 0 means the image ran a command, not a web server); `health_check`: our
            liveness check stopped it because nothing answered on `port` (or `health_path`), whatever exit code that stop
            left; `out_of_memory`: stopped because of memory: it used more than its plan has (`limit_mb`), or, for an app on
            the free plan, the server was full; `starting`: first run, up for under two minutes and not answering yet (still
            booting, not a fault); `not_listening`: it runs but nothing answers on `port`; `image_pull`: the image could not
            be downloaded; `waiting_room`: our server has no free place for it (`reason` is `full` or `maintenance`, `since`
            when the wait began), no fault of the app, which starts by itself; `other`: the cluster's own `reason`.
        port (int):
        health_path (str):
        volume (bool):
        custom_domains (list[str]):
        env (ContainerAppEnv):
        secret_names (list[str]):
        current_release (int):
        subscription_id (None | UUID): The container_hosting subscription paying for this app (one app per
            subscription); null only for a staff pilot organisation.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        health (ContainerHealthSummary | Unset): The app's last health report in short: the worst level, the counts and
            the top three findings. The full report is getContainerHealth. Never scanned is `scanned: false` with `worst:
            unknown`, never shown as clean.
        console_allowed (bool | Unset): getContainer only: whether the caller may open this app's web console. True for
            a signed-in owner, super_admin or manager of the app's org OR of a true reseller ancestor of it; never for an
            API key or a sibling org.
        signin_open (bool | Unset): getContainer only: whether sign-in for the app's visitors is open to this customer.
        booking_open (bool | Unset): getContainer only: whether bookings for the app's visitors are open to this
            customer.
        domain_target (str | Unset): What a custom domain's `CNAME` record points at, `<slug>.edge.<containers domain>`.
            It never changes. Do not point a custom domain at `host`: HTTPS would not work.
        previous_host (None | str | Unset): The old free address, 301-redirecting to `host` until `previous_host_until`.
        previous_host_until (datetime.datetime | None | Unset): When the old address is released (30 days after the
            change).
        address_next_change_at (datetime.datetime | None | Unset): The earliest time the address may change again (one
            change per 30 days).
        limit_paused (bool | Unset): True when this free-plan app is `suspended` because it used a whole monthly traffic
            meter (requests or bandwidth). Only this app pauses and nothing is deleted; it starts again when it is upgraded
            or on the first day of next month (UTC).
        backup_policy (ContainerBackupPolicy | Unset): The storage-disk backup entitlement of a container plan (ZDQ-01).
        sleep (ContainerAppSleep | Unset): Sleep when idle. Free apps sleep after `idle_minutes` with no request and
            wake on the next one; paid plans are always on (`sleeps_when_idle` false).
        source (ContainerAppSource | Unset): How the app came to exist: empty for the dashboard, API or MCP form;
            `readme_button` when a visitor clicked a "Deploy to Zinn®" README button; `trial` for a no-sign-up trial app;
            `import_<platform>` when it was imported from Vercel, Netlify, Render or Heroku; `builder_<tool>` when it came
            from an AI app builder (Lovable, Bolt, v0 or Replit) through the dashboard card or a "Deploy to Zinn®" button
            made for that tool.
        auto_deploy (bool | Unset): Push to deploy. On: a `git push` to the repository and branch of the app's latest
            build starts a new build and deploy, through the `zinn-deploy` GitHub App installed on that repository's
            account. Default on.
        runtime (ContainerAppRuntime | Unset): The runtime line picked per stack, e.g. `{"node": "24"}`. A stack not
            listed builds with what the repository declares, else our default.
        deploy_hook (ContainerDeployHook | Unset): The app's deploy hook. Never the token or its hash.
        maintenance_since (datetime.datetime | None | Unset): When maintenance mode was turned on (ZDQ-04 S4); null =
            off. While it is on the app keeps running (workers and cron jobs too) and every address answers our translated
            "down for maintenance" page with 503 and `Retry-After: 300`.
        flood_guard_since (datetime.datetime | None | Unset): When Flood Guard was turned on; null = off. While it is
            on, a visitor who goes over `flood_guard_limit` gets 429 with `Retry-After`; everyone else is served as usual.
            It does not stop a flood that comes from many addresses at once.
        flood_guard_limit (ContainerAppFloodGuardLimit | Unset): What Flood Guard allows one visitor at most, roughly. A
            client that sends everything over one connection can be slowed down sooner. People who share one internet
            connection count as one visitor, and so does a server that calls the app.
        processes (list[ContainerAppProcessesItem] | Unset): The app's cron jobs and background workers (ZDQ-04 S3).
            Their live state is `getContainerProcesses`.
        health_email (bool | Unset): The weekly health e-mail for this app: uptime, errors, speed and the one fix most
            worth doing, every Monday. On by default.
        pr_previews (bool | Unset): Preview deploys (ZDQ-06a, section 6.7b). On a paid plan, every GitHub pull request
            against the app's branch gets its own preview app with its own URL, rebuilt on each push to the pull request and
            deleted when it closes or merges. We post the link as one pull request comment we keep editing. Default on.
        preview (ContainerAppPreviewType1 | None | Unset): Set on a PREVIEW app only (null on a production app): the
            production app it previews, the pull request number, the `owner/repo` and the commit last built.
        staging_of (None | Unset | UUID): Set on a STAGING copy only (null otherwise), the app it is a copy of.
        https_domains (list[str] | Unset): The `custom_domains` whose HTTPS certificate is issued (checked every 2
            minutes). Link to one of these, else to `host`: any other domain does not answer over HTTPS yet.
        upgrade_to (ContainerAppUpgradeToType1 | None | Unset): The plan this app's Upgrade button moves it to (the free
            plan's is the cheapest paid plan of the same size: own domain, always on, no badge, same app, no rebuild).
            `null` on the largest plan.
    """

    id: UUID
    org_id: UUID
    name: str
    slug: str
    host: str
    plan: str
    location: str
    status: ContainerAppStatus
    status_detail: str
    crash: ContainerAppCrashType0 | None
    port: int
    health_path: str
    volume: bool
    custom_domains: list[str]
    env: ContainerAppEnv
    secret_names: list[str]
    current_release: int
    subscription_id: None | UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime
    health: ContainerHealthSummary | Unset = UNSET
    console_allowed: bool | Unset = UNSET
    signin_open: bool | Unset = UNSET
    booking_open: bool | Unset = UNSET
    domain_target: str | Unset = UNSET
    previous_host: None | str | Unset = UNSET
    previous_host_until: datetime.datetime | None | Unset = UNSET
    address_next_change_at: datetime.datetime | None | Unset = UNSET
    limit_paused: bool | Unset = UNSET
    backup_policy: ContainerBackupPolicy | Unset = UNSET
    sleep: ContainerAppSleep | Unset = UNSET
    source: ContainerAppSource | Unset = UNSET
    auto_deploy: bool | Unset = UNSET
    runtime: ContainerAppRuntime | Unset = UNSET
    deploy_hook: ContainerDeployHook | Unset = UNSET
    maintenance_since: datetime.datetime | None | Unset = UNSET
    flood_guard_since: datetime.datetime | None | Unset = UNSET
    flood_guard_limit: ContainerAppFloodGuardLimit | Unset = UNSET
    processes: list[ContainerAppProcessesItem] | Unset = UNSET
    health_email: bool | Unset = UNSET
    pr_previews: bool | Unset = UNSET
    preview: ContainerAppPreviewType1 | None | Unset = UNSET
    staging_of: None | Unset | UUID = UNSET
    https_domains: list[str] | Unset = UNSET
    upgrade_to: ContainerAppUpgradeToType1 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.container_app_crash_type_0 import ContainerAppCrashType0  # noqa: PLC0415
        from ..models.container_app_preview_type_1 import ContainerAppPreviewType1  # noqa: PLC0415
        from ..models.container_app_upgrade_to_type_1 import ContainerAppUpgradeToType1  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        slug = self.slug

        host = self.host

        plan = self.plan

        location = self.location

        status = self.status.value

        status_detail = self.status_detail

        crash: dict[str, Any] | None
        if isinstance(self.crash, ContainerAppCrashType0):
            crash = self.crash.to_dict()
        else:
            crash = self.crash

        port = self.port

        health_path = self.health_path

        volume = self.volume

        custom_domains = self.custom_domains

        env = self.env.to_dict()

        secret_names = self.secret_names

        current_release = self.current_release

        subscription_id: None | str
        if isinstance(self.subscription_id, UUID):
            subscription_id = str(self.subscription_id)
        else:
            subscription_id = self.subscription_id

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        health: dict[str, Any] | Unset = UNSET
        if not isinstance(self.health, Unset):
            health = self.health.to_dict()

        console_allowed = self.console_allowed

        signin_open = self.signin_open

        booking_open = self.booking_open

        domain_target = self.domain_target

        previous_host: None | str | Unset
        if isinstance(self.previous_host, Unset):
            previous_host = UNSET
        else:
            previous_host = self.previous_host

        previous_host_until: None | str | Unset
        if isinstance(self.previous_host_until, Unset):
            previous_host_until = UNSET
        elif isinstance(self.previous_host_until, datetime.datetime):
            previous_host_until = self.previous_host_until.isoformat()
        else:
            previous_host_until = self.previous_host_until

        address_next_change_at: None | str | Unset
        if isinstance(self.address_next_change_at, Unset):
            address_next_change_at = UNSET
        elif isinstance(self.address_next_change_at, datetime.datetime):
            address_next_change_at = self.address_next_change_at.isoformat()
        else:
            address_next_change_at = self.address_next_change_at

        limit_paused = self.limit_paused

        backup_policy: dict[str, Any] | Unset = UNSET
        if not isinstance(self.backup_policy, Unset):
            backup_policy = self.backup_policy.to_dict()

        sleep: dict[str, Any] | Unset = UNSET
        if not isinstance(self.sleep, Unset):
            sleep = self.sleep.to_dict()

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        auto_deploy = self.auto_deploy

        runtime: dict[str, Any] | Unset = UNSET
        if not isinstance(self.runtime, Unset):
            runtime = self.runtime.to_dict()

        deploy_hook: dict[str, Any] | Unset = UNSET
        if not isinstance(self.deploy_hook, Unset):
            deploy_hook = self.deploy_hook.to_dict()

        maintenance_since: None | str | Unset
        if isinstance(self.maintenance_since, Unset):
            maintenance_since = UNSET
        elif isinstance(self.maintenance_since, datetime.datetime):
            maintenance_since = self.maintenance_since.isoformat()
        else:
            maintenance_since = self.maintenance_since

        flood_guard_since: None | str | Unset
        if isinstance(self.flood_guard_since, Unset):
            flood_guard_since = UNSET
        elif isinstance(self.flood_guard_since, datetime.datetime):
            flood_guard_since = self.flood_guard_since.isoformat()
        else:
            flood_guard_since = self.flood_guard_since

        flood_guard_limit: dict[str, Any] | Unset = UNSET
        if not isinstance(self.flood_guard_limit, Unset):
            flood_guard_limit = self.flood_guard_limit.to_dict()

        processes: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.processes, Unset):
            processes = []
            for processes_item_data in self.processes:
                processes_item = processes_item_data.to_dict()
                processes.append(processes_item)

        health_email = self.health_email

        pr_previews = self.pr_previews

        preview: dict[str, Any] | None | Unset
        if isinstance(self.preview, Unset):
            preview = UNSET
        elif isinstance(self.preview, ContainerAppPreviewType1):
            preview = self.preview.to_dict()
        else:
            preview = self.preview

        staging_of: None | str | Unset
        if isinstance(self.staging_of, Unset):
            staging_of = UNSET
        elif isinstance(self.staging_of, UUID):
            staging_of = str(self.staging_of)
        else:
            staging_of = self.staging_of

        https_domains: list[str] | Unset = UNSET
        if not isinstance(self.https_domains, Unset):
            https_domains = self.https_domains

        upgrade_to: dict[str, Any] | None | Unset
        if isinstance(self.upgrade_to, Unset):
            upgrade_to = UNSET
        elif isinstance(self.upgrade_to, ContainerAppUpgradeToType1):
            upgrade_to = self.upgrade_to.to_dict()
        else:
            upgrade_to = self.upgrade_to

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "slug": slug,
                "host": host,
                "plan": plan,
                "location": location,
                "status": status,
                "status_detail": status_detail,
                "crash": crash,
                "port": port,
                "health_path": health_path,
                "volume": volume,
                "custom_domains": custom_domains,
                "env": env,
                "secret_names": secret_names,
                "current_release": current_release,
                "subscription_id": subscription_id,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )
        if health is not UNSET:
            field_dict["health"] = health
        if console_allowed is not UNSET:
            field_dict["console_allowed"] = console_allowed
        if signin_open is not UNSET:
            field_dict["signin_open"] = signin_open
        if booking_open is not UNSET:
            field_dict["booking_open"] = booking_open
        if domain_target is not UNSET:
            field_dict["domain_target"] = domain_target
        if previous_host is not UNSET:
            field_dict["previous_host"] = previous_host
        if previous_host_until is not UNSET:
            field_dict["previous_host_until"] = previous_host_until
        if address_next_change_at is not UNSET:
            field_dict["address_next_change_at"] = address_next_change_at
        if limit_paused is not UNSET:
            field_dict["limit_paused"] = limit_paused
        if backup_policy is not UNSET:
            field_dict["backup_policy"] = backup_policy
        if sleep is not UNSET:
            field_dict["sleep"] = sleep
        if source is not UNSET:
            field_dict["source"] = source
        if auto_deploy is not UNSET:
            field_dict["auto_deploy"] = auto_deploy
        if runtime is not UNSET:
            field_dict["runtime"] = runtime
        if deploy_hook is not UNSET:
            field_dict["deploy_hook"] = deploy_hook
        if maintenance_since is not UNSET:
            field_dict["maintenance_since"] = maintenance_since
        if flood_guard_since is not UNSET:
            field_dict["flood_guard_since"] = flood_guard_since
        if flood_guard_limit is not UNSET:
            field_dict["flood_guard_limit"] = flood_guard_limit
        if processes is not UNSET:
            field_dict["processes"] = processes
        if health_email is not UNSET:
            field_dict["health_email"] = health_email
        if pr_previews is not UNSET:
            field_dict["pr_previews"] = pr_previews
        if preview is not UNSET:
            field_dict["preview"] = preview
        if staging_of is not UNSET:
            field_dict["staging_of"] = staging_of
        if https_domains is not UNSET:
            field_dict["https_domains"] = https_domains
        if upgrade_to is not UNSET:
            field_dict["upgrade_to"] = upgrade_to

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app_crash_type_0 import ContainerAppCrashType0  # noqa: PLC0415
        from ..models.container_app_env import ContainerAppEnv  # noqa: PLC0415
        from ..models.container_app_flood_guard_limit import ContainerAppFloodGuardLimit  # noqa: PLC0415
        from ..models.container_app_preview_type_1 import ContainerAppPreviewType1  # noqa: PLC0415
        from ..models.container_app_processes_item import ContainerAppProcessesItem  # noqa: PLC0415
        from ..models.container_app_runtime import ContainerAppRuntime  # noqa: PLC0415
        from ..models.container_app_sleep import ContainerAppSleep  # noqa: PLC0415
        from ..models.container_app_upgrade_to_type_1 import ContainerAppUpgradeToType1  # noqa: PLC0415
        from ..models.container_backup_policy import ContainerBackupPolicy  # noqa: PLC0415
        from ..models.container_deploy_hook import ContainerDeployHook  # noqa: PLC0415
        from ..models.container_health_summary import ContainerHealthSummary  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        slug = d.pop("slug")

        host = d.pop("host")

        plan = d.pop("plan")

        location = d.pop("location")

        status = ContainerAppStatus(d.pop("status"))

        status_detail = d.pop("status_detail")

        def _parse_crash(data: object) -> ContainerAppCrashType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                crash_type_0 = ContainerAppCrashType0.from_dict(data)

                return crash_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerAppCrashType0 | None, data)

        crash = _parse_crash(d.pop("crash"))

        port = d.pop("port")

        health_path = d.pop("health_path")

        volume = d.pop("volume")

        custom_domains = cast(list[str], d.pop("custom_domains"))

        env = ContainerAppEnv.from_dict(d.pop("env"))

        secret_names = cast(list[str], d.pop("secret_names"))

        current_release = d.pop("current_release")

        def _parse_subscription_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                subscription_id_type_0 = UUID(data)

                return subscription_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        subscription_id = _parse_subscription_id(d.pop("subscription_id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        _health = d.pop("health", UNSET)
        health: ContainerHealthSummary | Unset
        if isinstance(_health, Unset):
            health = UNSET
        else:
            health = ContainerHealthSummary.from_dict(_health)

        console_allowed = d.pop("console_allowed", UNSET)

        signin_open = d.pop("signin_open", UNSET)

        booking_open = d.pop("booking_open", UNSET)

        domain_target = d.pop("domain_target", UNSET)

        def _parse_previous_host(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        previous_host = _parse_previous_host(d.pop("previous_host", UNSET))

        def _parse_previous_host_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                previous_host_until_type_0 = datetime.datetime.fromisoformat(data)

                return previous_host_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        previous_host_until = _parse_previous_host_until(d.pop("previous_host_until", UNSET))

        def _parse_address_next_change_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                address_next_change_at_type_0 = datetime.datetime.fromisoformat(data)

                return address_next_change_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        address_next_change_at = _parse_address_next_change_at(d.pop("address_next_change_at", UNSET))

        limit_paused = d.pop("limit_paused", UNSET)

        _backup_policy = d.pop("backup_policy", UNSET)
        backup_policy: ContainerBackupPolicy | Unset
        if isinstance(_backup_policy, Unset):
            backup_policy = UNSET
        else:
            backup_policy = ContainerBackupPolicy.from_dict(_backup_policy)

        _sleep = d.pop("sleep", UNSET)
        sleep: ContainerAppSleep | Unset
        if isinstance(_sleep, Unset):
            sleep = UNSET
        else:
            sleep = ContainerAppSleep.from_dict(_sleep)

        _source = d.pop("source", UNSET)
        source: ContainerAppSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = ContainerAppSource(_source)

        auto_deploy = d.pop("auto_deploy", UNSET)

        _runtime = d.pop("runtime", UNSET)
        runtime: ContainerAppRuntime | Unset
        if isinstance(_runtime, Unset):
            runtime = UNSET
        else:
            runtime = ContainerAppRuntime.from_dict(_runtime)

        _deploy_hook = d.pop("deploy_hook", UNSET)
        deploy_hook: ContainerDeployHook | Unset
        if isinstance(_deploy_hook, Unset):
            deploy_hook = UNSET
        else:
            deploy_hook = ContainerDeployHook.from_dict(_deploy_hook)

        def _parse_maintenance_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                maintenance_since_type_0 = datetime.datetime.fromisoformat(data)

                return maintenance_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        maintenance_since = _parse_maintenance_since(d.pop("maintenance_since", UNSET))

        def _parse_flood_guard_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                flood_guard_since_type_0 = datetime.datetime.fromisoformat(data)

                return flood_guard_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        flood_guard_since = _parse_flood_guard_since(d.pop("flood_guard_since", UNSET))

        _flood_guard_limit = d.pop("flood_guard_limit", UNSET)
        flood_guard_limit: ContainerAppFloodGuardLimit | Unset
        if isinstance(_flood_guard_limit, Unset):
            flood_guard_limit = UNSET
        else:
            flood_guard_limit = ContainerAppFloodGuardLimit.from_dict(_flood_guard_limit)

        _processes = d.pop("processes", UNSET)
        processes: list[ContainerAppProcessesItem] | Unset = UNSET
        if _processes is not UNSET:
            processes = []
            for processes_item_data in _processes:
                processes_item = ContainerAppProcessesItem.from_dict(processes_item_data)

                processes.append(processes_item)

        health_email = d.pop("health_email", UNSET)

        pr_previews = d.pop("pr_previews", UNSET)

        def _parse_preview(data: object) -> ContainerAppPreviewType1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                preview_type_1 = ContainerAppPreviewType1.from_dict(data)

                return preview_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerAppPreviewType1 | None | Unset, data)

        preview = _parse_preview(d.pop("preview", UNSET))

        def _parse_staging_of(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                staging_of_type_1 = UUID(data)

                return staging_of_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        staging_of = _parse_staging_of(d.pop("staging_of", UNSET))

        https_domains = cast(list[str], d.pop("https_domains", UNSET))

        def _parse_upgrade_to(data: object) -> ContainerAppUpgradeToType1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                upgrade_to_type_1 = ContainerAppUpgradeToType1.from_dict(data)

                return upgrade_to_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerAppUpgradeToType1 | None | Unset, data)

        upgrade_to = _parse_upgrade_to(d.pop("upgrade_to", UNSET))

        container_app = cls(
            id=id,
            org_id=org_id,
            name=name,
            slug=slug,
            host=host,
            plan=plan,
            location=location,
            status=status,
            status_detail=status_detail,
            crash=crash,
            port=port,
            health_path=health_path,
            volume=volume,
            custom_domains=custom_domains,
            env=env,
            secret_names=secret_names,
            current_release=current_release,
            subscription_id=subscription_id,
            created_at=created_at,
            updated_at=updated_at,
            health=health,
            console_allowed=console_allowed,
            signin_open=signin_open,
            booking_open=booking_open,
            domain_target=domain_target,
            previous_host=previous_host,
            previous_host_until=previous_host_until,
            address_next_change_at=address_next_change_at,
            limit_paused=limit_paused,
            backup_policy=backup_policy,
            sleep=sleep,
            source=source,
            auto_deploy=auto_deploy,
            runtime=runtime,
            deploy_hook=deploy_hook,
            maintenance_since=maintenance_since,
            flood_guard_since=flood_guard_since,
            flood_guard_limit=flood_guard_limit,
            processes=processes,
            health_email=health_email,
            pr_previews=pr_previews,
            preview=preview,
            staging_of=staging_of,
            https_domains=https_domains,
            upgrade_to=upgrade_to,
        )

        container_app.additional_properties = d
        return container_app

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
