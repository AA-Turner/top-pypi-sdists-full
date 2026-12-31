from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_staging_promote_blocked import ContainerStagingPromoteBlocked

if TYPE_CHECKING:
    from ..models.container_app import ContainerApp


T = TypeVar("T", bound="ContainerStaging")


@_attrs_define
class ContainerStaging:
    """
    Attributes:
        app (ContainerApp | None): The copy, an app of its own; null when there is none.
        available (bool): Whether this app can have a copy (a paid plan, and not itself a copy or preview).
        repository (str): The Git repository a branch is taken from; empty when there is none.
        app_branch (str): The branch the app itself was last built from.
        branch (str): The branch the copy was last built from; empty when it runs the app's version.
        release (int): The copy's live release, for `POST .../staging/promote`; 0 while none is live.
        working (bool): The copy is being built or started.
        build_failed (bool): The copy's newest build failed.
        needs_values (list[str]): Names of secrets, database and payment variables of the app that the copy has no value
            for.
        live_services (list[str]): Names (never values) of plain variables that look like the address or key of another
            service, such as mail or storage, and that the copy shares with the app.
        without_storage (bool): The app has a storage disk; the copy has none.
        without_processes (int): How many cron jobs and workers of the app the copy does not run.
        can_promote (bool):
        promote_blocked (ContainerStagingPromoteBlocked):
    """

    app: ContainerApp | None
    available: bool
    repository: str
    app_branch: str
    branch: str
    release: int
    working: bool
    build_failed: bool
    needs_values: list[str]
    live_services: list[str]
    without_storage: bool
    without_processes: int
    can_promote: bool
    promote_blocked: ContainerStagingPromoteBlocked
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.container_app import ContainerApp  # noqa: PLC0415

        app: dict[str, Any] | None
        if isinstance(self.app, ContainerApp):
            app = self.app.to_dict()
        else:
            app = self.app

        available = self.available

        repository = self.repository

        app_branch = self.app_branch

        branch = self.branch

        release = self.release

        working = self.working

        build_failed = self.build_failed

        needs_values = self.needs_values

        live_services = self.live_services

        without_storage = self.without_storage

        without_processes = self.without_processes

        can_promote = self.can_promote

        promote_blocked = self.promote_blocked.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app": app,
                "available": available,
                "repository": repository,
                "app_branch": app_branch,
                "branch": branch,
                "release": release,
                "working": working,
                "build_failed": build_failed,
                "needs_values": needs_values,
                "live_services": live_services,
                "without_storage": without_storage,
                "without_processes": without_processes,
                "can_promote": can_promote,
                "promote_blocked": promote_blocked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app import ContainerApp  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_app(data: object) -> ContainerApp | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                app_type_1 = ContainerApp.from_dict(data)

                return app_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContainerApp | None, data)

        app = _parse_app(d.pop("app"))

        available = d.pop("available")

        repository = d.pop("repository")

        app_branch = d.pop("app_branch")

        branch = d.pop("branch")

        release = d.pop("release")

        working = d.pop("working")

        build_failed = d.pop("build_failed")

        needs_values = cast(list[str], d.pop("needs_values"))

        live_services = cast(list[str], d.pop("live_services"))

        without_storage = d.pop("without_storage")

        without_processes = d.pop("without_processes")

        can_promote = d.pop("can_promote")

        promote_blocked = ContainerStagingPromoteBlocked(d.pop("promote_blocked"))

        container_staging = cls(
            app=app,
            available=available,
            repository=repository,
            app_branch=app_branch,
            branch=branch,
            release=release,
            working=working,
            build_failed=build_failed,
            needs_values=needs_values,
            live_services=live_services,
            without_storage=without_storage,
            without_processes=without_processes,
            can_promote=can_promote,
            promote_blocked=promote_blocked,
        )

        container_staging.additional_properties = d
        return container_staging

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
