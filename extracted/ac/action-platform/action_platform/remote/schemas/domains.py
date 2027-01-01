"""An app's domains: hostname, scope, criticality and whether a person (`manual`) or the platform's deploys (`automatic`) keep it."""

from __future__ import annotations

from action_platform.remote.schemas.base import MaybeUtcDateTime, Open, UtcDateTime


class DomainRow(Open):
    id: str
    hostname: str
    scope: str
    criticality: str
    source: str
    dns_state: str = ""
    dns_type: str = ""
    dns_content: str = ""
    dns_detail: str = ""
    dns_synced_at: MaybeUtcDateTime = None
    connection_id: str | None = None
    created_by: str | None = None
    updated_by: str | None = None
    created_at: UtcDateTime
    updated_at: UtcDateTime


class Domains(Open):
    items: list[DomainRow]
    total: int
    page: int
    per: int


class DomainDeleted(Open):
    deleted: str


class DomainProviderRow(Open):
    slug: str
    name: str
    package: str
    writes_dns: bool


class DomainConnectionRow(Open):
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


class DomainConnections(Open):
    items: list[DomainConnectionRow]
    providers: list[DomainProviderRow]
