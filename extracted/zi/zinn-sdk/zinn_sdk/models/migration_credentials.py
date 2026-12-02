from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.migration_source import MigrationSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.migration_credentials_mailbox_passwords import MigrationCredentialsMailboxPasswords


T = TypeVar("T", bound="MigrationCredentials")


@_attrs_define
class MigrationCredentials:
    """Where to pull from, and how to sign in. ⛔⛔ **These are live credentials for a third party's production server.**
    They are written straight to the platform's secret store, referenced from the job by a Vault path, deleted when the
    job ends, and are never returned by any endpoint, never written to an audit record and never quoted in an error. The
    job row keeps the **hostname only**.

        Attributes:
            source (MigrationSource): The kind of hosting the site is being pulled from. ⛔ `plesk` is offered so the refusal
                can be specific and actionable, **not** because it is supported: `pleskbackup` is reachable only through Plesk's
                admin-only CLI passthrough, so a customer-level login yields a complete inventory and no bytes at all. Sending
                it returns 422 with `plesk_needs_admin_credentials`, which tells the customer to ask their host for an admin
                login or buy Managed Migration.
            host (str): The server's public hostname, e.g. `server123.yourhost.com`. Must resolve to a public address — a
                private or link-local target is refused with `source_host_not_public` at the door as well as in the adapter.
            username (str): The login for the source panel or account.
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
    """

    source: MigrationSource
    host: str
    username: str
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

    def to_dict(self) -> dict[str, Any]:
        source = self.source.value

        host = self.host

        username = self.username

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

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "source": source,
                "host": host,
                "username": username,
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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_credentials_mailbox_passwords import MigrationCredentialsMailboxPasswords  # noqa: PLC0415

        d = dict(src_dict)
        source = MigrationSource(d.pop("source"))

        host = d.pop("host")

        username = d.pop("username")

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

        migration_credentials = cls(
            source=source,
            host=host,
            username=username,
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
        )

        return migration_credentials
