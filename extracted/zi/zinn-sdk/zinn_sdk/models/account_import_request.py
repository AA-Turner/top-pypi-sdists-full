from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_source import MigrationSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.account_import_pick import AccountImportPick
    from ..models.account_import_request_mailbox_passwords import AccountImportRequestMailboxPasswords


T = TypeVar("T", bound="AccountImportRequest")


@_attrs_define
class AccountImportRequest:
    """The account's sign-in (the `MigrationCredentials` fields; every secret is write-only), the sites picked from it, and
    the attestation.

        Attributes:
            source (MigrationSource): The kind of hosting the site is being pulled from. ⛔ `plesk` is offered so the refusal
                can be specific and actionable, **not** because it is supported: `pleskbackup` is reachable only through Plesk's
                admin-only CLI passthrough, so a customer-level login yields a complete inventory and no bytes at all. Sending
                it returns 422 with `plesk_needs_admin_credentials`, which tells the customer to ask their host for an admin
                login or buy Managed Migration.
            host (str):
            username (str):
            picks (list[AccountImportPick]):
            port (int | Unset):  Default: 0.
            password (str | Unset):
            private_key (str | Unset):
            api_token (str | Unset):
            mailbox_passwords (AccountImportRequestMailboxPasswords | Unset): `address -> password` for the account's
                mailboxes the probe listed in `mailboxes_without_passwords`. Every picked site's migration gets them (the probe
                reads the whole account); stored in the secret store with the sign-in and destroyed when the import settles.
            product_line (str | Unset):
            ownership_attested (bool | Unset): Required true; asked once for the whole account. Default: False.
            dry_run (bool | Unset):  Default: False.
            org_id (str | Unset):
    """

    source: MigrationSource
    host: str
    username: str
    picks: list[AccountImportPick]
    port: int | Unset = 0
    password: str | Unset = UNSET
    private_key: str | Unset = UNSET
    api_token: str | Unset = UNSET
    mailbox_passwords: AccountImportRequestMailboxPasswords | Unset = UNSET
    product_line: str | Unset = UNSET
    ownership_attested: bool | Unset = False
    dry_run: bool | Unset = False
    org_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source.value

        host = self.host

        username = self.username

        picks = []
        for picks_item_data in self.picks:
            picks_item = picks_item_data.to_dict()
            picks.append(picks_item)

        port = self.port

        password = self.password

        private_key = self.private_key

        api_token = self.api_token

        mailbox_passwords: dict[str, Any] | Unset = UNSET
        if not isinstance(self.mailbox_passwords, Unset):
            mailbox_passwords = self.mailbox_passwords.to_dict()

        product_line = self.product_line

        ownership_attested = self.ownership_attested

        dry_run = self.dry_run

        org_id = self.org_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "host": host,
                "username": username,
                "picks": picks,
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
        if mailbox_passwords is not UNSET:
            field_dict["mailbox_passwords"] = mailbox_passwords
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if ownership_attested is not UNSET:
            field_dict["ownership_attested"] = ownership_attested
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.account_import_pick import AccountImportPick  # noqa: PLC0415
        from ..models.account_import_request_mailbox_passwords import AccountImportRequestMailboxPasswords  # noqa: PLC0415

        d = dict(src_dict)
        source = MigrationSource(d.pop("source"))

        host = d.pop("host")

        username = d.pop("username")

        picks = []
        _picks = d.pop("picks")
        for picks_item_data in _picks:
            picks_item = AccountImportPick.from_dict(picks_item_data)

            picks.append(picks_item)

        port = d.pop("port", UNSET)

        password = d.pop("password", UNSET)

        private_key = d.pop("private_key", UNSET)

        api_token = d.pop("api_token", UNSET)

        _mailbox_passwords = d.pop("mailbox_passwords", UNSET)
        mailbox_passwords: AccountImportRequestMailboxPasswords | Unset
        if isinstance(_mailbox_passwords, Unset):
            mailbox_passwords = UNSET
        else:
            mailbox_passwords = AccountImportRequestMailboxPasswords.from_dict(_mailbox_passwords)

        product_line = d.pop("product_line", UNSET)

        ownership_attested = d.pop("ownership_attested", UNSET)

        dry_run = d.pop("dry_run", UNSET)

        org_id = d.pop("org_id", UNSET)

        account_import_request = cls(
            source=source,
            host=host,
            username=username,
            picks=picks,
            port=port,
            password=password,
            private_key=private_key,
            api_token=api_token,
            mailbox_passwords=mailbox_passwords,
            product_line=product_line,
            ownership_attested=ownership_attested,
            dry_run=dry_run,
            org_id=org_id,
        )

        account_import_request.additional_properties = d
        return account_import_request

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
