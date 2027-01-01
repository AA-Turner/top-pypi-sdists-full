"""DatabaseProvider: where an app's databases run. The core knows no provider: a plugin ships each one under the `action_platform.database_provider` entry-point group."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import ClassVar, Literal
from urllib.parse import quote, unquote, urlsplit

from action_platform.abc.network import Network, Origin
from action_platform.abc.plugin import Option
from action_platform.core.exception import ActionPlatformError

DatabaseState = Literal["pending", "ready", "error"]
Access = Literal["public", "private"]
Identity = Callable[[str], str]


class DatabaseProviderError(ActionPlatformError):
    """The provider refused or could not be reached; the message never carries a key or a password."""


@dataclass(frozen=True)
class Step:
    """One step of a connection check and whether it passed."""

    name: str
    ok: bool
    detail: str = ""


@dataclass(frozen=True)
class Reach:
    """Whether a workload reaches a database; `detail` says why not or, when it does, what to know first."""

    ok: bool
    detail: str = ""


@dataclass(frozen=True)
class DatabaseSpec:
    """The database wanted for one scope of an app; `external_ref` is what the provider answered before, empty the first time. `options` are the ones the provider declares per database and `access` how the database is reached, both kept from its creation on. `sources` are the CIDR blocks a public one is opened to, empty for any address."""

    organization: str
    project: str
    app: str
    scope: str
    name: str
    username: str
    password: str = field(repr=False)
    engine: str = "postgres"
    version: str = "17"
    external_ref: str = ""
    access: Access = "private"
    options: Mapping[str, str] = field(default_factory=dict)
    sources: tuple[str, ...] = ()


@dataclass(frozen=True)
class DatabaseInfo:
    """What the provider holds: where the database answers and whether it is `ready`; `network` is the private one a workload joins to reach it, None when it needs none."""

    external_ref: str
    state: DatabaseState
    host: str = ""
    port: int = 5432
    tls: bool = False
    detail: str = ""
    network: Network | None = None


@dataclass(frozen=True)
class Login:
    """The username an app connects as and the database it connects to, which a provider may choose apart from the ones of the spec."""

    username: str
    database: str


class DatabaseProvider(ABC):
    """Built from the organization's connection options. `options` is the connect form the platform draws, only what identifies the account; an option of kind `secret` is sealed at rest and never answered back. `database_options` is what each database is asked for when it is created, `private_options` what is asked only of a private one, none of them required or secret; `access` the modes offered, the first one the default. `identity(audience)` signs the platform's token for the organization's databases, for a provider that trusts it instead of a stored key; None where the platform signs nothing."""

    slug: str
    name: str = ""
    options: ClassVar[tuple[Option, ...]] = ()
    database_options: ClassVar[tuple[Option, ...]] = ()
    private_options: ClassVar[tuple[Option, ...]] = ()
    access: ClassVar[tuple[Access, ...]] = ("private",)
    engines: ClassVar[tuple[str, ...]] = ("postgres",)

    def __init__(
        self, settings: Mapping[str, str], identity: Identity | None = None
    ) -> None:
        self.settings = dict(settings)
        self.identity = identity

    @classmethod
    def asked(cls, access: Access) -> tuple[Option, ...]:
        """The options a database created with `access` takes."""
        if access == "private":
            return (*cls.database_options, *cls.private_options)

        return cls.database_options

    def settle(self, access: Access, given: Mapping[str, str]) -> dict[str, str]:
        """The options a new database keeps: each one given, else the older value the connection still holds, else its default. An option nobody declares, or a mode not offered, is refused."""
        if access not in self.access:
            raise DatabaseProviderError(
                f"{self.name or self.slug} offers no {access} databases (access: {', '.join(self.access)})"
            )

        asked = {option.key: option.default for option in self.asked(access)}
        unknown = sorted(given.keys() - asked.keys())

        if unknown:
            raise DatabaseProviderError(
                f"a {access} database on {self.name or self.slug} takes no {', '.join(unknown)} (options: {', '.join(asked) or 'none'})"
            )

        found = {
            key: given.get(key, "").strip() or self.settings.get(key, "") or default
            for key, default in asked.items()
        }
        settled = {key: value for key, value in found.items() if value}
        self.validate(access, settled)

        return settled

    def validate(self, access: Access, options: Mapping[str, str]) -> None:
        """Refuse, before anything is created, options the provider cannot take. Asks nothing over the network."""
        return None

    def reach(self, access: Access, origin: Origin) -> Reach:
        """Whether a workload that connects from `origin` reaches a database created with `access`. Asks nothing over the network."""
        return Reach(True)

    def preferred(self, origins: Sequence[Origin]) -> Access:
        """The access mode a new database takes when nobody picks one: the first offered that every workload reaches, else the first."""
        for access in self.access:
            if all(self.reach(access, origin).ok for origin in origins):
                return access

        return self.access[0]

    def planned_network(
        self, access: Access, options: Mapping[str, str]
    ) -> Network | None:
        """The private network a database created with `access` and `options` will be in, as far as they say it: its kind and its region, before any subnet is known. None when a workload joins none. Asks nothing over the network."""
        return None

    @abstractmethod
    def check(self) -> list[Step]:
        """Each step of asking the provider whether the settings work."""

    @abstractmethod
    def ensure(self, spec: DatabaseSpec) -> DatabaseInfo:
        """Create the database when it is not there and answer it as it stands; calling again never recreates it or touches its data. Creation that takes long answers `pending`."""

    @abstractmethod
    def status(self, spec: DatabaseSpec) -> DatabaseInfo:
        """The database as it stands, without changing anything."""

    def narrow(self, spec: DatabaseSpec) -> DatabaseInfo | None:
        """Close a public database that exists to any address but `spec.sources`, without creating it again or touching its data, and answer it. Calling again changes nothing; a rule the provider did not write is left alone. None when the provider cannot, which leaves the database as it was."""
        return None

    @abstractmethod
    def delete(self, spec: DatabaseSpec) -> None:
        """Delete the database and its data; nothing there is not an error."""

    def url(self, spec: DatabaseSpec, info: DatabaseInfo) -> str:
        """The connection string an app reads from `DATABASE_URL`."""
        user = quote(spec.username, safe="")
        password = quote(spec.password, safe="")
        query = "?sslmode=require" if info.tls else ""

        return f"postgresql://{user}:{password}@{info.host}:{info.port}/{quote(spec.name, safe='')}{query}"

    def login(self, spec: DatabaseSpec, info: DatabaseInfo) -> Login:
        """The username and the database `url` connects with, read from it so that the two never differ."""
        parts = urlsplit(self.url(spec, info))

        return Login(
            username=unquote(parts.username or ""),
            database=unquote(parts.path.removeprefix("/")),
        )
