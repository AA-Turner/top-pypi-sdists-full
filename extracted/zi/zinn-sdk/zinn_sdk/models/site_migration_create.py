from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_source import MigrationSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.migration_credentials_mailbox_passwords import MigrationCredentialsMailboxPasswords


T = TypeVar("T", bound="SiteMigrationCreate")


@_attrs_define
class SiteMigrationCreate:
    """
    Attributes:
        source (MigrationSource): The kind of hosting the site is being pulled from. ⛔ `plesk` is offered so the refusal
            can be specific and actionable, **not** because it is supported: `pleskbackup` is reachable only through Plesk's
            admin-only CLI passthrough, so a customer-level login yields a complete inventory and no bytes at all. Sending
            it returns 422 with `plesk_needs_admin_credentials`, which tells the customer to ask their host for an admin
            login or buy Managed Migration.
        host (str): The server's public hostname, e.g. `server123.yourhost.com`. Must resolve to a public address — a
            private or link-local target is refused with `source_host_not_public` at the door as well as in the adapter.
        username (str): The login for the source panel or account.
        ownership_attested (bool): ⚠️ The customer's assertion that this estate is theirs to move, recorded because it
            cannot be reconstructed afterwards. Required — the job is refused without it — but it is **not** a legal control
            and is not presented as one. Default: False.
        port (int | Unset): `0` means the source driver's default for that panel. Default: 0.
        password (str | Unset):
        private_key (str | Unset): An SSH private key in PEM form, for an `ssh` source.
        api_token (str | Unset):
        include_mail (bool | Unset): ⚖️ Defaults to true, and a source that cannot deliver mailboxes is **refused rather
            than silently migrated without them** — a migration that moves a website and loses the mail is worse for the
            customer than no migration. Untick it to move the website only. Default: True.
        mailbox_passwords (MigrationCredentialsMailboxPasswords | Unset): `address -> password`, for every mailbox being
            moved. Required up front rather than discovered mid-sync: most panels will not hand over a mailbox without its
            own password, and finding that out at 90% leaves the customer with half their mail on each side. At most 500
            entries.
        database_host (str | Unset): Optional. The source database server as the site itself reaches it (usually
            `localhost`). Used with the other `database_*` fields. Default: ''.
        database_port (int | Unset): Optional. `0` means the database server's default port. Default: 0.
        database_username (str | Unset): Optional. The source site's own database login. An `ssh` source otherwise uses
            the account's `~/.my.cnf` or the site's `wp-config.php`; a login sent here wins over both. An `ftp` source hands
            it to its one-time helper, and only over a verified https address. Stored in the secret store with the rest,
            never returned. Default: ''.
        database_password (str | Unset):  Default: ''.
        database_name (str | Unset): Optional. The site's database. With several sites under one `ssh` login it also
            tells the driver which folder is this site's. Default: ''.
        replace_confirmation (str | Unset): The target site's own domain, typed back by the customer. **Required only
            when the target site already holds a website** — migrating onto it replaces its files and database. Refused as
            `replace_not_confirmed` when absent and `replace_confirmation_mismatch` when it names a different site; the two
            are distinct because the second is a customer who was about to replace the wrong site. The server decides which
            path this is, never the client: a caller able to skip the confirmation by omitting the field would be a control
            enforced on the far side of the request. Case- and whitespace-insensitive. Default: ''.
        resync_of (None | Unset | UUID): P4-052 ("Copy the latest changes from your old host"): the id of a COMPLETED,
            not rolled-back move of THIS site that this move repeats. The transfer is a full copy; the apply step writes
            only what differs, behind the same typed confirmation and safety backup as any move over a live site. A re-sync
            is website only: `include_mail` is forced to `false`, because the move it repeats already cut the mail over. The
            source login must be sent again (it was deleted when that move finished). Refused before the source is
            contacted, with 422 `resync_source_not_found` (no such move of this site), `resync_source_not_finished`
            (running, failed or cancelled) or `resync_source_rolled_back` (the customer put it back).
    """

    source: MigrationSource
    host: str
    username: str
    ownership_attested: bool = False
    port: int | Unset = 0
    password: str | Unset = UNSET
    private_key: str | Unset = UNSET
    api_token: str | Unset = UNSET
    include_mail: bool | Unset = True
    mailbox_passwords: MigrationCredentialsMailboxPasswords | Unset = UNSET
    database_host: str | Unset = ""
    database_port: int | Unset = 0
    database_username: str | Unset = ""
    database_password: str | Unset = ""
    database_name: str | Unset = ""
    replace_confirmation: str | Unset = ""
    resync_of: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source.value

        host = self.host

        username = self.username

        ownership_attested = self.ownership_attested

        port = self.port

        password = self.password

        private_key = self.private_key

        api_token = self.api_token

        include_mail = self.include_mail

        mailbox_passwords: dict[str, Any] | Unset = UNSET
        if not isinstance(self.mailbox_passwords, Unset):
            mailbox_passwords = self.mailbox_passwords.to_dict()

        database_host = self.database_host

        database_port = self.database_port

        database_username = self.database_username

        database_password = self.database_password

        database_name = self.database_name

        replace_confirmation = self.replace_confirmation

        resync_of: None | str | Unset
        if isinstance(self.resync_of, Unset):
            resync_of = UNSET
        elif isinstance(self.resync_of, UUID):
            resync_of = str(self.resync_of)
        else:
            resync_of = self.resync_of

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "host": host,
                "username": username,
                "ownership_attested": ownership_attested,
            }
        )
        if port is not UNSET:
            field_dict["port"] = port
        if password is not UNSET:
            field_dict["password"] = password
        if private_key is not UNSET:
            field_dict["private_key"] = private_key
        if api_token is not UNSET:
            field_dict["api_token"] = api_token
        if include_mail is not UNSET:
            field_dict["include_mail"] = include_mail
        if mailbox_passwords is not UNSET:
            field_dict["mailbox_passwords"] = mailbox_passwords
        if database_host is not UNSET:
            field_dict["database_host"] = database_host
        if database_port is not UNSET:
            field_dict["database_port"] = database_port
        if database_username is not UNSET:
            field_dict["database_username"] = database_username
        if database_password is not UNSET:
            field_dict["database_password"] = database_password
        if database_name is not UNSET:
            field_dict["database_name"] = database_name
        if replace_confirmation is not UNSET:
            field_dict["replace_confirmation"] = replace_confirmation
        if resync_of is not UNSET:
            field_dict["resync_of"] = resync_of

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_credentials_mailbox_passwords import MigrationCredentialsMailboxPasswords  # noqa: PLC0415

        d = dict(src_dict)
        source = MigrationSource(d.pop("source"))

        host = d.pop("host")

        username = d.pop("username")

        ownership_attested = d.pop("ownership_attested")

        port = d.pop("port", UNSET)

        password = d.pop("password", UNSET)

        private_key = d.pop("private_key", UNSET)

        api_token = d.pop("api_token", UNSET)

        include_mail = d.pop("include_mail", UNSET)

        _mailbox_passwords = d.pop("mailbox_passwords", UNSET)
        mailbox_passwords: MigrationCredentialsMailboxPasswords | Unset
        if isinstance(_mailbox_passwords, Unset):
            mailbox_passwords = UNSET
        else:
            mailbox_passwords = MigrationCredentialsMailboxPasswords.from_dict(_mailbox_passwords)

        database_host = d.pop("database_host", UNSET)

        database_port = d.pop("database_port", UNSET)

        database_username = d.pop("database_username", UNSET)

        database_password = d.pop("database_password", UNSET)

        database_name = d.pop("database_name", UNSET)

        replace_confirmation = d.pop("replace_confirmation", UNSET)

        def _parse_resync_of(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resync_of_type_0 = UUID(data)

                return resync_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        resync_of = _parse_resync_of(d.pop("resync_of", UNSET))

        site_migration_create = cls(
            source=source,
            host=host,
            username=username,
            ownership_attested=ownership_attested,
            port=port,
            password=password,
            private_key=private_key,
            api_token=api_token,
            include_mail=include_mail,
            mailbox_passwords=mailbox_passwords,
            database_host=database_host,
            database_port=database_port,
            database_username=database_username,
            database_password=database_password,
            database_name=database_name,
            replace_confirmation=replace_confirmation,
            resync_of=resync_of,
        )

        site_migration_create.additional_properties = d
        return site_migration_create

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
