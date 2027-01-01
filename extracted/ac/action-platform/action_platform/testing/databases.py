"""A database provider in memory for tests: databases live in a class-level dict keyed by name, `pending` is how many answers say a new one is still being created, `failing` makes every call raise with the password in the message, `outside` names the targets that do not reach a private one, `network` is the one a private database names, `fixed` keeps the addresses of a public one as they were created, `login_as` the login every database answers to instead of its own, and `plug_memory_databases` installs it."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import replace
from typing import ClassVar
from unittest import mock

from action_platform.abc.network import Network, Origin
from action_platform.abc.plugin import Option
from action_platform.core import module
from action_platform.database_provider import (
    GROUP,
    Access,
    DatabaseInfo,
    DatabaseProvider,
    DatabaseProviderError,
    DatabaseSpec,
    Login,
    Reach,
    Step,
)

SLUG = "memory-db"
HOST = "db.internal"


class MemoryDatabaseProvider(DatabaseProvider):
    slug = SLUG
    name = "In memory databases"
    options: ClassVar[tuple[Option, ...]] = (
        Option("token", "API token", kind="secret", required=True),
        Option("url", "URL"),
    )
    database_options: ClassVar[tuple[Option, ...]] = (
        Option("region", "Region", default="us"),
        Option("size", "Size"),
    )
    private_options: ClassVar[tuple[Option, ...]] = (Option("network", "Network"),)
    access: ClassVar[tuple[Access, ...]] = ("private", "public")
    databases: ClassVar[dict[str, DatabaseSpec]] = {}
    calls: ClassVar[list[str]] = []
    pending: ClassVar[int] = 0
    failing: ClassVar[bool] = False
    outside: ClassVar[set[str]] = set()
    network: ClassVar[Network | None] = None
    fixed: ClassVar[bool] = False
    login_as: ClassVar[Login | None] = None

    @classmethod
    def reset(cls) -> None:
        cls.databases.clear()
        cls.calls.clear()
        cls.pending = 0
        cls.failing = False
        cls.outside.clear()
        cls.network = None
        cls.fixed = False
        cls.login_as = None

    def reach(self, access: Access, origin: Origin) -> Reach:
        if access == "public" or origin.target not in self.outside:
            return Reach(True)

        return Reach(False, "it answers only in its own network")

    def validate(self, access: Access, options: Mapping[str, str]) -> None:
        if options.get("region") == "nowhere":
            raise DatabaseProviderError("nowhere is not a region")

    def planned_network(
        self, access: Access, options: Mapping[str, str]
    ) -> Network | None:
        return self.network if access == "private" else None

    def check(self) -> list[Step]:
        ok = bool(self.settings.get("token")) and not self.failing

        return [
            Step("token", ok, "" if ok else f"refused {self.settings.get('token')}")
        ]

    def ensure(self, spec: DatabaseSpec) -> DatabaseInfo:
        self._called("ensure", spec)
        self.databases.setdefault(spec.name, spec)

        return self._stand(spec)

    def status(self, spec: DatabaseSpec) -> DatabaseInfo:
        self._called("status", spec)

        if spec.name not in self.databases:
            return self._gone(spec)

        return self._stand(spec)

    def narrow(self, spec: DatabaseSpec) -> DatabaseInfo | None:
        self._called("narrow", spec)

        if self.fixed:
            return None

        if spec.name not in self.databases:
            return self._gone(spec)

        self.databases[spec.name] = spec

        return self._stand(spec)

    def delete(self, spec: DatabaseSpec) -> None:
        self._called("delete", spec)
        self.databases.pop(spec.name, None)

    def url(self, spec: DatabaseSpec, info: DatabaseInfo) -> str:
        if self.login_as is not None:
            spec = replace(
                spec, username=self.login_as.username, name=self.login_as.database
            )

        return super().url(spec, info)

    @staticmethod
    def _gone(spec: DatabaseSpec) -> DatabaseInfo:
        return DatabaseInfo(spec.external_ref, "error", detail="it is gone")

    def _called(self, name: str, spec: DatabaseSpec) -> None:
        self.calls.append(name)

        if self.failing:
            raise DatabaseProviderError(
                f"refused {spec.password} with {self.settings.get('token')}"
            )

    def _stand(self, spec: DatabaseSpec) -> DatabaseInfo:
        ref = f"mem-{spec.name}"

        if type(self).pending > 0:
            type(self).pending -= 1

            return DatabaseInfo(ref, "pending")

        network = self.network if spec.access == "private" else None

        return DatabaseInfo(ref, "ready", host=HOST, network=network)


@contextmanager
def plug_memory_databases() -> Iterator[type[MemoryDatabaseProvider]]:
    MemoryDatabaseProvider.reset()
    load = module.load_providers

    def loaded(group: str) -> dict[str, type]:
        return {SLUG: MemoryDatabaseProvider} if group == GROUP else load(group)

    with mock.patch("action_platform.core.module.load_providers", loaded):
        yield MemoryDatabaseProvider

    MemoryDatabaseProvider.reset()
