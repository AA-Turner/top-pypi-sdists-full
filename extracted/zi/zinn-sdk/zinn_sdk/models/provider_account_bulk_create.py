from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.provider_account_scope import ProviderAccountScope
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.provider_account_bulk_entry import ProviderAccountBulkEntry


T = TypeVar("T", bound="ProviderAccountBulkCreate")


@_attrs_define
class ProviderAccountBulkCreate:
    """The shared header, once, plus the entries. Scope is a header field on purpose and not per entry: a paste that mixed
    platform and customer accounts would put a customer's credential in the platform pool on one mistyped line, and no
    response field would show it.

        Attributes:
            category (str):
            vendor (str):
            accounts (list[ProviderAccountBulkEntry]): Bounded at 100. Each entry costs a live vendor probe and a Vault
                write inside one synchronous staff request; an unbounded list would sit past every proxy timeout with no way to
                tell a slow batch from a hung one.
            scope (ProviderAccountScope | Unset): `platform` is the pool Zinn® owns and balances across; `org` is a
                customer's own BYO account, which always wins over the platform pool for that customer's sites.
            org_id (UUID | Unset): Required for `scope: org`; rejected for `scope: platform`.
            enabled (bool | Unset):  Default: True.
            capacity (int | None | Unset): Applied to every entry that does not carry its own — one typed number for a whole
                paste of same-plan accounts, which is the common case.
            serves_lines (list[str] | Unset): Which product lines this account may serve. An **empty array means any line**,
                which is what every account created before this field existed means, and is therefore the only safe default —
                never read it as "serves nothing".

                Entries are catalogue `ProductLine.code` values and are canonicalised on write, so `pbn`, `PBN` and `footprint-
                free` are all stored as `footprint_free`. A code the catalogue does not sell is a `422`, validated against the
                table rather than against a list in code — product lines are seeded rows an operator can add without a deploy,
                so a hardcoded allow-list here would refuse a line that genuinely exists.

                This is the platform's **footprint fence**, not a preference. Four DNS pool accounts are PBN-only because
                neither deSEC nor Hetzner offers vanity nameservers, while the Bunny DNS account serves customer zones on
                `ns1/ns2.zinndigital.com`. Placing a Footprint-Free site on the latter puts a whole PBN network one `dig NS`
                away from being clustered to one operator, which is what happened before the fence existed. Narrowing it governs
                **new** placements only — a site already assigned keeps its account for ever — so it can be tightened on a live
                pool without moving anything.
            validate_only (bool | Unset): Probe every entry and report, storing nothing. Default: False.
    """

    category: str
    vendor: str
    accounts: list[ProviderAccountBulkEntry]
    scope: ProviderAccountScope | Unset = UNSET
    org_id: UUID | Unset = UNSET
    enabled: bool | Unset = True
    capacity: int | None | Unset = UNSET
    serves_lines: list[str] | Unset = UNSET
    validate_only: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        category = self.category

        vendor = self.vendor

        accounts = []
        for accounts_item_data in self.accounts:
            accounts_item = accounts_item_data.to_dict()
            accounts.append(accounts_item)

        scope: str | Unset = UNSET
        if not isinstance(self.scope, Unset):
            scope = self.scope.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        enabled = self.enabled

        capacity: int | None | Unset
        if isinstance(self.capacity, Unset):
            capacity = UNSET
        else:
            capacity = self.capacity

        serves_lines: list[str] | Unset = UNSET
        if not isinstance(self.serves_lines, Unset):
            serves_lines = self.serves_lines

        validate_only = self.validate_only

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "category": category,
                "vendor": vendor,
                "accounts": accounts,
            }
        )
        if scope is not UNSET:
            field_dict["scope"] = scope
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if capacity is not UNSET:
            field_dict["capacity"] = capacity
        if serves_lines is not UNSET:
            field_dict["serves_lines"] = serves_lines
        if validate_only is not UNSET:
            field_dict["validate_only"] = validate_only

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.provider_account_bulk_entry import ProviderAccountBulkEntry  # noqa: PLC0415

        d = dict(src_dict)
        category = d.pop("category")

        vendor = d.pop("vendor")

        accounts = []
        _accounts = d.pop("accounts")
        for accounts_item_data in _accounts:
            accounts_item = ProviderAccountBulkEntry.from_dict(accounts_item_data)

            accounts.append(accounts_item)

        _scope = d.pop("scope", UNSET)
        scope: ProviderAccountScope | Unset
        if isinstance(_scope, Unset):
            scope = UNSET
        else:
            scope = ProviderAccountScope(_scope)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        enabled = d.pop("enabled", UNSET)

        def _parse_capacity(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        capacity = _parse_capacity(d.pop("capacity", UNSET))

        serves_lines = cast(list[str], d.pop("serves_lines", UNSET))

        validate_only = d.pop("validate_only", UNSET)

        provider_account_bulk_create = cls(
            category=category,
            vendor=vendor,
            accounts=accounts,
            scope=scope,
            org_id=org_id,
            enabled=enabled,
            capacity=capacity,
            serves_lines=serves_lines,
            validate_only=validate_only,
        )

        provider_account_bulk_create.additional_properties = d
        return provider_account_bulk_create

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
