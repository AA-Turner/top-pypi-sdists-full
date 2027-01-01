"""An app's databases, one per scope, and the database connections they live on. No answer carries a password or a connection string."""

from __future__ import annotations

from action_platform.remote.schemas.base import MaybeUtcDateTime, Open, UtcDateTime


class DatabaseRow(Open):
    """`name` is what `confirm` repeats; `username` and `database` are the login the provider uses."""

    id: str
    scope: str
    name: str
    username: str
    database: str = ""
    engine: str
    version: str
    connection_id: str
    provider: str
    access: str = ""
    options: dict[str, str] = {}
    sources: list[str] = []
    state: str
    detail: str = ""
    host: str = ""
    port: int | None = None
    tls: bool = False
    ready_at: MaybeUtcDateTime = None
    created_by: str | None = None
    created_at: UtcDateTime
    updated_at: UtcDateTime


class Databases(Open):
    items: list[DatabaseRow]
    total: int
    page: int
    per: int


class DatabaseDeleted(Open):
    """`deleted` is false on a dry run; `name` is what `confirm` must repeat."""

    id: str
    name: str
    scope: str
    deleted: bool


class DatabaseAsk(Open):
    """What a connection asks per database; an empty value takes `default`."""

    key: str
    label: str = ""
    help: str = ""
    default: str = ""


class DatabaseReachRow(Open):
    """Whether the deploy target `target` reaches a database of the mode `access`; `detail` says why not, or what to know first."""

    access: str
    target: str
    ok: bool
    detail: str = ""


class DatabaseScopeRow(Open):
    """`access` is the mode a new database of `scope` takes when none is named."""

    scope: str
    access: str
    reach: list[DatabaseReachRow] = []


class DatabaseOptionRow(Open):
    """A connection as a picker sees it, never a credential: the `access` modes it offers, the default first, what it asks per database in `options` and, of a private one, in `private_options`; `scopes` says which mode each scope of the app takes by default and what reaches it."""

    id: str
    plugin: str
    name: str
    is_default: bool
    state: str
    access: list[str] = []
    options: list[DatabaseAsk] = []
    private_options: list[DatabaseAsk] = []
    scopes: list[DatabaseScopeRow] = []


class DatabaseOptions(Open):
    items: list[DatabaseOptionRow]
    total: int
    page: int
    per: int


class DatabaseProviderRow(Open):
    slug: str
    name: str
    package: str
    engines: list[str]


class DatabaseConnectionRow(Open):
    """`options` leaves the secret ones out; `secrets_set` names those kept."""

    id: str
    plugin: str
    name: str
    options: dict[str, str]
    secrets_set: list[str] = []
    is_default: bool
    state: str
    detail: str
    checked_at: MaybeUtcDateTime = None
    created_at: UtcDateTime
    updated_at: UtcDateTime


class DatabaseConnections(Open):
    items: list[DatabaseConnectionRow]
    providers: list[DatabaseProviderRow]


class AppServiceRow(Open):
    kind: str
    name: str
    provider: str
    enabled_by: str | None = None
    created_at: UtcDateTime
    summary: dict[str, int] = {}
