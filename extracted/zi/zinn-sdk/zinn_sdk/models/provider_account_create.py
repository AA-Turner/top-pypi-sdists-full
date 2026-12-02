from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.provider_account_intake import ProviderAccountIntake
from ..models.provider_account_scope import ProviderAccountScope
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.provider_account_create_credentials import ProviderAccountCreateCredentials


T = TypeVar("T", bound="ProviderAccountCreate")


@_attrs_define
class ProviderAccountCreate:
    """
    Attributes:
        category (str):
        vendor (str):
        label (str):
        credentials (ProviderAccountCreateCredentials): The credential bundle, keyed exactly as the adapter's required
            settings name it. Written STRAIGHT to Vault and never readable back through this API.
        scope (ProviderAccountScope | Unset): `platform` is the pool Zinn® owns and balances across; `org` is a
            customer's own BYO account, which always wins over the platform pool for that customer's sites.
        org_id (UUID | Unset): Required for `scope: org`; rejected for `scope: platform`, which is filed under the
            platform organization automatically.
        notes (str | Unset):
        enabled (bool | Unset):  Default: True.
        intake (ProviderAccountIntake | Unset): Whether the account may receive NEW placements. `closed` means the
            account is healthy, keeps serving every site already placed on it, and is never elected for anything new — the
            legacy upstream reseller account carrying the V1 estate is the case this exists for. It is deliberately not the
            same as `enabled: false`, which says something is wrong with the account; conflating them files a load-bearing
            account under "broken", where the next triage pass turns it back on.
        capacity (int | None | Unset): The account's ceiling. Omit for no ceiling, which is the honest default. The
            minimum is 1 because a ceiling of zero is not a ceiling, it is a disabled account — and `enabled` already says
            that in a way the balancer, the probe sweep and the console all understand.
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
        validate_only (bool | Unset): Probe and return the result without storing anything. Default: False.
    """

    category: str
    vendor: str
    label: str
    credentials: ProviderAccountCreateCredentials
    scope: ProviderAccountScope | Unset = UNSET
    org_id: UUID | Unset = UNSET
    notes: str | Unset = UNSET
    enabled: bool | Unset = True
    intake: ProviderAccountIntake | Unset = UNSET
    capacity: int | None | Unset = UNSET
    serves_lines: list[str] | Unset = UNSET
    validate_only: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        category = self.category

        vendor = self.vendor

        label = self.label

        credentials = self.credentials.to_dict()

        scope: str | Unset = UNSET
        if not isinstance(self.scope, Unset):
            scope = self.scope.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        notes = self.notes

        enabled = self.enabled

        intake: str | Unset = UNSET
        if not isinstance(self.intake, Unset):
            intake = self.intake.value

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
                "label": label,
                "credentials": credentials,
            }
        )
        if scope is not UNSET:
            field_dict["scope"] = scope
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if notes is not UNSET:
            field_dict["notes"] = notes
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if intake is not UNSET:
            field_dict["intake"] = intake
        if capacity is not UNSET:
            field_dict["capacity"] = capacity
        if serves_lines is not UNSET:
            field_dict["serves_lines"] = serves_lines
        if validate_only is not UNSET:
            field_dict["validate_only"] = validate_only

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.provider_account_create_credentials import ProviderAccountCreateCredentials  # noqa: PLC0415

        d = dict(src_dict)
        category = d.pop("category")

        vendor = d.pop("vendor")

        label = d.pop("label")

        credentials = ProviderAccountCreateCredentials.from_dict(d.pop("credentials"))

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

        notes = d.pop("notes", UNSET)

        enabled = d.pop("enabled", UNSET)

        _intake = d.pop("intake", UNSET)
        intake: ProviderAccountIntake | Unset
        if isinstance(_intake, Unset):
            intake = UNSET
        else:
            intake = ProviderAccountIntake(_intake)

        def _parse_capacity(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        capacity = _parse_capacity(d.pop("capacity", UNSET))

        serves_lines = cast(list[str], d.pop("serves_lines", UNSET))

        validate_only = d.pop("validate_only", UNSET)

        provider_account_create = cls(
            category=category,
            vendor=vendor,
            label=label,
            credentials=credentials,
            scope=scope,
            org_id=org_id,
            notes=notes,
            enabled=enabled,
            intake=intake,
            capacity=capacity,
            serves_lines=serves_lines,
            validate_only=validate_only,
        )

        provider_account_create.additional_properties = d
        return provider_account_create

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
