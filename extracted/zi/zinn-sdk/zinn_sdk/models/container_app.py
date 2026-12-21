from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_app_status import ContainerAppStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.container_app_crash_type_0 import ContainerAppCrashType0
    from ..models.container_app_env import ContainerAppEnv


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
        status (ContainerAppStatus): `suspended`: stopped (0 replicas, releases and secrets kept) because the plan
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
        limit_paused (bool | Unset): True when this free-plan app is `suspended` because it used a whole monthly traffic
            meter (requests or bandwidth). Only this app pauses and nothing is deleted; it starts again when it is upgraded
            or on the first day of next month (UTC).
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
    limit_paused: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.container_app_crash_type_0 import ContainerAppCrashType0  # noqa: PLC0415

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

        limit_paused = self.limit_paused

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
        if limit_paused is not UNSET:
            field_dict["limit_paused"] = limit_paused

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app_crash_type_0 import ContainerAppCrashType0  # noqa: PLC0415
        from ..models.container_app_env import ContainerAppEnv  # noqa: PLC0415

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

        limit_paused = d.pop("limit_paused", UNSET)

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
            limit_paused=limit_paused,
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
