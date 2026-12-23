from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mcp_client import McpClient
from ..models.mcp_connection_created_note_type_1 import McpConnectionCreatedNoteType1
from ..models.mcp_connection_created_note_type_2_type_1 import McpConnectionCreatedNoteType2Type1
from ..models.mcp_connection_created_note_type_3_type_1 import McpConnectionCreatedNoteType3Type1
from ..models.mcp_connection_kind import McpConnectionKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.mcp_connection_created_config import McpConnectionCreatedConfig


T = TypeVar("T", bound="McpConnectionCreated")


@_attrs_define
class McpConnectionCreated:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):  Example: My Claude Code.
        client (McpClient): The AI client a connection is for (informational).
        prefix (str): The token's public lookup prefix (not a secret). Example: EXAMPLEPREFIX00.
        scopes (list[str]): The RBAC permission keys this connection's token may exercise. Example: ['sites.view',
            'domains.dns.manage'].
        sandbox (bool):
        spend_window_seconds (int): The rolling window the spend cap applies over. Example: 86400.
        created_at (datetime.datetime):
        token (str): The full `zmcp_…` token, shown exactly once. Example:
            zmcp_live_EXAMPLE000000000_EXAMPLEONLYNOTAREALKEY00.
        endpoint (str): The MCP protocol endpoint URL to configure in the AI client.
        config (McpConnectionCreatedConfig): A paste-ready config for the connection's `client`, embedding the endpoint
            and token. The shape differs per client: Claude Code gets an `http`-typed server, Cursor a `url` + `headers`
            server, and Claude Desktop a local `zinnector mcp` bridge with the token in `env` (Desktop cannot express a
            remote server with a header).
        config_file (None | str): Where that client reads `config` — e.g. `.mcp.json`. `null` when it has no file.
            Example: .mcp.json.
        command (None | str): A one-line alternative for a client with a command line (Claude Code), else `null`. It
            embeds the token, so treat it like the token.
        note (McpConnectionCreatedNoteType1 | McpConnectionCreatedNoteType2Type1 | McpConnectionCreatedNoteType3Type1 |
            None): Set when the client cannot use a bearer token at all. `chatgpt_needs_oauth`: ChatGPT connects by OAuth
            sign-in only, so this token cannot reach it.
        kind (McpConnectionKind | Unset): `token` = a pasted token; `oauth` = an AI app that signed in.
        oauth_client_name (None | str | Unset): For `kind: oauth`, the app's own name as it registered.
        spend_cap_minor (int | None | Unset): Optional per-window budget (integer minor units) for AI-triggered paid
            actions. Null = no cap.
        spend_currency (str | Unset): ISO 4217 currency code (money is minor units + this code). Example: USD.
        site_ids (list[UUID] | Unset): per-site agent keys. The sites this key may act on; empty = every site in the
            org. Each must be a site of the key's org, otherwise `422`.
        dry_run (bool | Unset): dry run. Every write or paid tool returns its plan (tool, arguments, cost) and changes
            nothing; reads still run.
        expires_at (datetime.datetime | None | Unset): key expiry. After this instant the key stops working (`401`,
            message "This MCP key has expired"). Null = never expires. Must be in the future when set, otherwise `422`.
        last_used_at (datetime.datetime | None | Unset):
        revoked_at (datetime.datetime | None | Unset):
    """

    id: UUID
    name: str
    client: McpClient
    prefix: str
    scopes: list[str]
    sandbox: bool
    spend_window_seconds: int
    created_at: datetime.datetime
    token: str
    endpoint: str
    config: McpConnectionCreatedConfig
    config_file: None | str
    command: None | str
    note: McpConnectionCreatedNoteType1 | McpConnectionCreatedNoteType2Type1 | McpConnectionCreatedNoteType3Type1 | None
    kind: McpConnectionKind | Unset = UNSET
    oauth_client_name: None | str | Unset = UNSET
    spend_cap_minor: int | None | Unset = UNSET
    spend_currency: str | Unset = UNSET
    site_ids: list[UUID] | Unset = UNSET
    dry_run: bool | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    last_used_at: datetime.datetime | None | Unset = UNSET
    revoked_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        client = self.client.value

        prefix = self.prefix

        scopes = self.scopes

        sandbox = self.sandbox

        spend_window_seconds = self.spend_window_seconds

        created_at = self.created_at.isoformat()

        token = self.token

        endpoint = self.endpoint

        config = self.config.to_dict()

        config_file: None | str
        config_file = self.config_file

        command: None | str
        command = self.command

        note: None | str
        if isinstance(self.note, McpConnectionCreatedNoteType1):
            note = self.note.value
        elif isinstance(self.note, McpConnectionCreatedNoteType2Type1):
            note = self.note.value
        elif isinstance(self.note, McpConnectionCreatedNoteType3Type1):
            note = self.note.value
        else:
            note = self.note

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        oauth_client_name: None | str | Unset
        if isinstance(self.oauth_client_name, Unset):
            oauth_client_name = UNSET
        else:
            oauth_client_name = self.oauth_client_name

        spend_cap_minor: int | None | Unset
        if isinstance(self.spend_cap_minor, Unset):
            spend_cap_minor = UNSET
        else:
            spend_cap_minor = self.spend_cap_minor

        spend_currency = self.spend_currency

        site_ids: list[str] | Unset = UNSET
        if not isinstance(self.site_ids, Unset):
            site_ids = []
            for site_ids_item_data in self.site_ids:
                site_ids_item = str(site_ids_item_data)
                site_ids.append(site_ids_item)

        dry_run = self.dry_run

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        last_used_at: None | str | Unset
        if isinstance(self.last_used_at, Unset):
            last_used_at = UNSET
        elif isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        revoked_at: None | str | Unset
        if isinstance(self.revoked_at, Unset):
            revoked_at = UNSET
        elif isinstance(self.revoked_at, datetime.datetime):
            revoked_at = self.revoked_at.isoformat()
        else:
            revoked_at = self.revoked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "client": client,
                "prefix": prefix,
                "scopes": scopes,
                "sandbox": sandbox,
                "spend_window_seconds": spend_window_seconds,
                "created_at": created_at,
                "token": token,
                "endpoint": endpoint,
                "config": config,
                "config_file": config_file,
                "command": command,
                "note": note,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if oauth_client_name is not UNSET:
            field_dict["oauth_client_name"] = oauth_client_name
        if spend_cap_minor is not UNSET:
            field_dict["spend_cap_minor"] = spend_cap_minor
        if spend_currency is not UNSET:
            field_dict["spend_currency"] = spend_currency
        if site_ids is not UNSET:
            field_dict["site_ids"] = site_ids
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if last_used_at is not UNSET:
            field_dict["last_used_at"] = last_used_at
        if revoked_at is not UNSET:
            field_dict["revoked_at"] = revoked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mcp_connection_created_config import McpConnectionCreatedConfig  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        client = McpClient(d.pop("client"))

        prefix = d.pop("prefix")

        scopes = cast(list[str], d.pop("scopes"))

        sandbox = d.pop("sandbox")

        spend_window_seconds = d.pop("spend_window_seconds")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        token = d.pop("token")

        endpoint = d.pop("endpoint")

        config = McpConnectionCreatedConfig.from_dict(d.pop("config"))

        def _parse_config_file(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        config_file = _parse_config_file(d.pop("config_file"))

        def _parse_command(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        command = _parse_command(d.pop("command"))

        def _parse_note(
            data: object,
        ) -> (
            McpConnectionCreatedNoteType1
            | McpConnectionCreatedNoteType2Type1
            | McpConnectionCreatedNoteType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                note_type_1 = McpConnectionCreatedNoteType1(data)

                return note_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                note_type_2_type_1 = McpConnectionCreatedNoteType2Type1(data)

                return note_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                note_type_3_type_1 = McpConnectionCreatedNoteType3Type1(data)

                return note_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                McpConnectionCreatedNoteType1
                | McpConnectionCreatedNoteType2Type1
                | McpConnectionCreatedNoteType3Type1
                | None,
                data,
            )

        note = _parse_note(d.pop("note"))

        _kind = d.pop("kind", UNSET)
        kind: McpConnectionKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = McpConnectionKind(_kind)

        def _parse_oauth_client_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        oauth_client_name = _parse_oauth_client_name(d.pop("oauth_client_name", UNSET))

        def _parse_spend_cap_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        spend_cap_minor = _parse_spend_cap_minor(d.pop("spend_cap_minor", UNSET))

        spend_currency = d.pop("spend_currency", UNSET)

        _site_ids = d.pop("site_ids", UNSET)
        site_ids: list[UUID] | Unset = UNSET
        if _site_ids is not UNSET:
            site_ids = []
            for site_ids_item_data in _site_ids:
                site_ids_item = UUID(site_ids_item_data)

                site_ids.append(site_ids_item)

        dry_run = d.pop("dry_run", UNSET)

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        def _parse_last_used_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at", UNSET))

        def _parse_revoked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_at_type_0 = datetime.datetime.fromisoformat(data)

                return revoked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        revoked_at = _parse_revoked_at(d.pop("revoked_at", UNSET))

        mcp_connection_created = cls(
            id=id,
            name=name,
            client=client,
            prefix=prefix,
            scopes=scopes,
            sandbox=sandbox,
            spend_window_seconds=spend_window_seconds,
            created_at=created_at,
            token=token,
            endpoint=endpoint,
            config=config,
            config_file=config_file,
            command=command,
            note=note,
            kind=kind,
            oauth_client_name=oauth_client_name,
            spend_cap_minor=spend_cap_minor,
            spend_currency=spend_currency,
            site_ids=site_ids,
            dry_run=dry_run,
            expires_at=expires_at,
            last_used_at=last_used_at,
            revoked_at=revoked_at,
        )

        mcp_connection_created.additional_properties = d
        return mcp_connection_created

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
