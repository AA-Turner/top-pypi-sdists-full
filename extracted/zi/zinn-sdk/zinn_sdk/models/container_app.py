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
    from ..models.container_app_runtime import ContainerAppRuntime
    from ..models.container_app_sleep import ContainerAppSleep
    from ..models.container_app_upgrade_to_type_1 import ContainerAppUpgradeToType1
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
        host (str): The app's address, `<slug>.<containers domain>`.
        plan (str):
        status (ContainerAppStatus): `sleeping`: a free app with no request for `sleep.idle_minutes` runs 0 replicas;
            its address serves a branded "waking up" page and the first request wakes it (it turns `running` again within
            seconds). Paid plans never sleep. `suspended`: stopped (0 replicas, releases and secrets kept) because the plan
            paying for the app is not paid up; it starts again once it is.
        status_detail (str):
        crash (ContainerAppCrashType0 | None): Why the app is not serving, machine-readable so a screen can explain it
            in the customer's language (written by the health sweep; null while it serves). `exited`: the process ended
            right after starting (`exit_code`; 0 means the image ran a command, not a web server); `health_check`: our
            liveness check stopped it because nothing answered on `port` (or `health_path`), whatever exit code that stop
            left; `out_of_memory`: stopped for using more memory than the plan has; `starting`: first run, up for under two
            minutes and not answering yet (still booting, not a fault); `not_listening`: it runs but nothing answers on
            `port`; `image_pull`: the image could not be downloaded; `other`: the cluster's own `reason`.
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
        limit_paused (bool | Unset): True when this free-plan app is `suspended` because it used a whole monthly traffic
            meter (requests or bandwidth). Only this app pauses and nothing is deleted; it starts again when it is upgraded
            or on the first day of next month (UTC).
        sleep (ContainerAppSleep | Unset): Sleep when idle. Free apps sleep after `idle_minutes` with no request and
            wake on the next one; paid plans are always on (`sleeps_when_idle` false).
        source (ContainerAppSource | Unset): How the app came to exist: empty for the dashboard, API or MCP form;
            `readme_button` when a visitor clicked a "Deploy to Zinn®" README button.
        auto_deploy (bool | Unset): Push to deploy. On: a `git push` to the repository and branch of the app's latest
            build starts a new build and deploy, through the `zinn-deploy` GitHub App installed on that repository's
            account. Default on.
        runtime (ContainerAppRuntime | Unset): The runtime line picked per stack, e.g. `{"node": "24"}`. A stack not
            listed builds with what the repository declares, else our default.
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
    limit_paused: bool | Unset = UNSET
    sleep: ContainerAppSleep | Unset = UNSET
    source: ContainerAppSource | Unset = UNSET
    auto_deploy: bool | Unset = UNSET
    runtime: ContainerAppRuntime | Unset = UNSET
    upgrade_to: ContainerAppUpgradeToType1 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.container_app_crash_type_0 import ContainerAppCrashType0  # noqa: PLC0415
        from ..models.container_app_upgrade_to_type_1 import ContainerAppUpgradeToType1  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        slug = self.slug

        host = self.host

        plan = self.plan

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

        limit_paused = self.limit_paused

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
        if limit_paused is not UNSET:
            field_dict["limit_paused"] = limit_paused
        if sleep is not UNSET:
            field_dict["sleep"] = sleep
        if source is not UNSET:
            field_dict["source"] = source
        if auto_deploy is not UNSET:
            field_dict["auto_deploy"] = auto_deploy
        if runtime is not UNSET:
            field_dict["runtime"] = runtime
        if upgrade_to is not UNSET:
            field_dict["upgrade_to"] = upgrade_to

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app_crash_type_0 import ContainerAppCrashType0  # noqa: PLC0415
        from ..models.container_app_env import ContainerAppEnv  # noqa: PLC0415
        from ..models.container_app_runtime import ContainerAppRuntime  # noqa: PLC0415
        from ..models.container_app_sleep import ContainerAppSleep  # noqa: PLC0415
        from ..models.container_app_upgrade_to_type_1 import ContainerAppUpgradeToType1  # noqa: PLC0415
        from ..models.container_health_summary import ContainerHealthSummary  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        slug = d.pop("slug")

        host = d.pop("host")

        plan = d.pop("plan")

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

        limit_paused = d.pop("limit_paused", UNSET)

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
            limit_paused=limit_paused,
            sleep=sleep,
            source=source,
            auto_deploy=auto_deploy,
            runtime=runtime,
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
