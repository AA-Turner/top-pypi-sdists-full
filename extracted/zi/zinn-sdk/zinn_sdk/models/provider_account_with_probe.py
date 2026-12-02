from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.provider_account_intake import ProviderAccountIntake
from ..models.provider_account_scope import ProviderAccountScope
from ..models.provider_account_status import ProviderAccountStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.account_probe_result import AccountProbeResult


T = TypeVar("T", bound="ProviderAccountWithProbe")


@_attrs_define
class ProviderAccountWithProbe:
    """
    Attributes:
        id (UUID):
        org_id (UUID): The owning organization. Platform-scoped accounts carry the platform organization's id rather
            than null, which is what keeps row-level security and every uniqueness rule enforcing on them.
        scope (ProviderAccountScope): `platform` is the pool Zinn® owns and balances across; `org` is a customer's own
            BYO account, which always wins over the platform pool for that customer's sites.
        category (str): A DriverCategory value (cdn, dns, registrar, …).
        vendor (str):
        label (str):
        enabled (bool): Operator on/off, independent of health.
        intake (ProviderAccountIntake): Whether the account may receive NEW placements. `closed` means the account is
            healthy, keeps serving every site already placed on it, and is never elected for anything new — the legacy
            upstream reseller account carrying the V1 estate is the case this exists for. It is deliberately not the same as
            `enabled: false`, which says something is wrong with the account; conflating them files a load-bearing account
            under "broken", where the next triage pass turns it back on.
        status (ProviderAccountStatus): `unknown` is a first-class value and is the DEFAULT — an account no probe has
            confirmed is never shown as healthy. `degraded` means reachable but a capability the adapter needs is provably
            absent (the read-only-token case). `dead` is three consecutive failed probes, and is skipped by the balancer.
        failure_count (int):
        capabilities (list[str]):
        unverified (list[str]):
        missing (list[str]): What the adapter advertises that the last probe checked and did NOT find. The red set:
            render it as "connected, cannot X", never as a green tick.
        has_probe (bool): Whether a real connection test exists for this (category, vendor). False explains a `status`
            of `unknown` that will never change on its own.
        site_count (int):
        capacity (int | None): The most sites this account may carry, or `null` for **no ceiling known**, which is the
            default. A row rather than a constant because every vendor answers differently and most will not answer at all —
            Cloudflare publishes no zones-per-account figure, ClouDNS is a privately negotiated number, deSEC is a quota an
            operator can have raised by asking. `null` means unbounded, never zero: a pool that refused to place because
            nobody typed a number would be a self-inflicted outage.
        headroom (int | None): Sites this account may still take (`capacity - site_count`, floored at zero), or `null`
            when there is no ceiling. Derived and sent anyway: the floor and the null rule are decisions, and a client re-
            implementing them eventually renders `-3` for an account whose cached count has drifted.
        at_capacity (bool): Whether this account can take no further sites. The balancer's own predicate, so a badge
            here and a placement decision cannot disagree.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        last_error (str | Unset):
        last_checked_at (datetime.datetime | None | Unset): Null means never checked — which is not the same as checked
            and failed.
        account_ref (str | Unset):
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
        notes (str | Unset):
        monthly_budget_minor (int | None | Unset): The provider-side budget: what this account may cost us in a calendar
            month, in integer minor units of `budget_currency`. `null` = no budget set, which the `VendorAccountBudgetUnset`
            alert reports for an account that can state its spend.
        budget_currency (str | Unset): ISO 4217 currency of `monthly_budget_minor`; empty when no budget is set.
            Example: USD.
        supplier_cost_cap_minor (int | None | Unset): The SUPPLIER's own monthly cost ceiling on this compute account
            (Vultr's "max instance cost"), in US cents, copied from the supplier's console because its API does not state
            it. With `capacity` (its "max instances"), new orders on this supplier stop at 80 % of either, counting in-
            flight orders. `null` = no cap. Not the budget: the budget is alert-only.
        vault_mount (str | Unset):
        vault_path (str | Unset):
        probe (AccountProbeResult | Unset): The outcome of a real authenticated call against one account. `capabilities`
            is what the probe PROVED; `unverified` is what the provider would not enumerate (amber — render as "verified on
            first use", never as a green tick); `missing` is what the probe asked for and did NOT find (red — "connected,
            cannot X").
    """

    id: UUID
    org_id: UUID
    scope: ProviderAccountScope
    category: str
    vendor: str
    label: str
    enabled: bool
    intake: ProviderAccountIntake
    status: ProviderAccountStatus
    failure_count: int
    capabilities: list[str]
    unverified: list[str]
    missing: list[str]
    has_probe: bool
    site_count: int
    capacity: int | None
    headroom: int | None
    at_capacity: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime
    last_error: str | Unset = UNSET
    last_checked_at: datetime.datetime | None | Unset = UNSET
    account_ref: str | Unset = UNSET
    serves_lines: list[str] | Unset = UNSET
    notes: str | Unset = UNSET
    monthly_budget_minor: int | None | Unset = UNSET
    budget_currency: str | Unset = UNSET
    supplier_cost_cap_minor: int | None | Unset = UNSET
    vault_mount: str | Unset = UNSET
    vault_path: str | Unset = UNSET
    probe: AccountProbeResult | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        scope = self.scope.value

        category = self.category

        vendor = self.vendor

        label = self.label

        enabled = self.enabled

        intake = self.intake.value

        status = self.status.value

        failure_count = self.failure_count

        capabilities = self.capabilities

        unverified = self.unverified

        missing = self.missing

        has_probe = self.has_probe

        site_count = self.site_count

        capacity: int | None
        capacity = self.capacity

        headroom: int | None
        headroom = self.headroom

        at_capacity = self.at_capacity

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        last_error = self.last_error

        last_checked_at: None | str | Unset
        if isinstance(self.last_checked_at, Unset):
            last_checked_at = UNSET
        elif isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        account_ref = self.account_ref

        serves_lines: list[str] | Unset = UNSET
        if not isinstance(self.serves_lines, Unset):
            serves_lines = self.serves_lines

        notes = self.notes

        monthly_budget_minor: int | None | Unset
        if isinstance(self.monthly_budget_minor, Unset):
            monthly_budget_minor = UNSET
        else:
            monthly_budget_minor = self.monthly_budget_minor

        budget_currency = self.budget_currency

        supplier_cost_cap_minor: int | None | Unset
        if isinstance(self.supplier_cost_cap_minor, Unset):
            supplier_cost_cap_minor = UNSET
        else:
            supplier_cost_cap_minor = self.supplier_cost_cap_minor

        vault_mount = self.vault_mount

        vault_path = self.vault_path

        probe: dict[str, Any] | Unset = UNSET
        if not isinstance(self.probe, Unset):
            probe = self.probe.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "scope": scope,
                "category": category,
                "vendor": vendor,
                "label": label,
                "enabled": enabled,
                "intake": intake,
                "status": status,
                "failure_count": failure_count,
                "capabilities": capabilities,
                "unverified": unverified,
                "missing": missing,
                "has_probe": has_probe,
                "site_count": site_count,
                "capacity": capacity,
                "headroom": headroom,
                "at_capacity": at_capacity,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at
        if account_ref is not UNSET:
            field_dict["account_ref"] = account_ref
        if serves_lines is not UNSET:
            field_dict["serves_lines"] = serves_lines
        if notes is not UNSET:
            field_dict["notes"] = notes
        if monthly_budget_minor is not UNSET:
            field_dict["monthly_budget_minor"] = monthly_budget_minor
        if budget_currency is not UNSET:
            field_dict["budget_currency"] = budget_currency
        if supplier_cost_cap_minor is not UNSET:
            field_dict["supplier_cost_cap_minor"] = supplier_cost_cap_minor
        if vault_mount is not UNSET:
            field_dict["vault_mount"] = vault_mount
        if vault_path is not UNSET:
            field_dict["vault_path"] = vault_path
        if probe is not UNSET:
            field_dict["probe"] = probe

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.account_probe_result import AccountProbeResult  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        scope = ProviderAccountScope(d.pop("scope"))

        category = d.pop("category")

        vendor = d.pop("vendor")

        label = d.pop("label")

        enabled = d.pop("enabled")

        intake = ProviderAccountIntake(d.pop("intake"))

        status = ProviderAccountStatus(d.pop("status"))

        failure_count = d.pop("failure_count")

        capabilities = cast(list[str], d.pop("capabilities"))

        unverified = cast(list[str], d.pop("unverified"))

        missing = cast(list[str], d.pop("missing"))

        has_probe = d.pop("has_probe")

        site_count = d.pop("site_count")

        def _parse_capacity(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        capacity = _parse_capacity(d.pop("capacity"))

        def _parse_headroom(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        headroom = _parse_headroom(d.pop("headroom"))

        at_capacity = d.pop("at_capacity")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        last_error = d.pop("last_error", UNSET)

        def _parse_last_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at", UNSET))

        account_ref = d.pop("account_ref", UNSET)

        serves_lines = cast(list[str], d.pop("serves_lines", UNSET))

        notes = d.pop("notes", UNSET)

        def _parse_monthly_budget_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        monthly_budget_minor = _parse_monthly_budget_minor(d.pop("monthly_budget_minor", UNSET))

        budget_currency = d.pop("budget_currency", UNSET)

        def _parse_supplier_cost_cap_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        supplier_cost_cap_minor = _parse_supplier_cost_cap_minor(d.pop("supplier_cost_cap_minor", UNSET))

        vault_mount = d.pop("vault_mount", UNSET)

        vault_path = d.pop("vault_path", UNSET)

        _probe = d.pop("probe", UNSET)
        probe: AccountProbeResult | Unset
        if isinstance(_probe, Unset):
            probe = UNSET
        else:
            probe = AccountProbeResult.from_dict(_probe)

        provider_account_with_probe = cls(
            id=id,
            org_id=org_id,
            scope=scope,
            category=category,
            vendor=vendor,
            label=label,
            enabled=enabled,
            intake=intake,
            status=status,
            failure_count=failure_count,
            capabilities=capabilities,
            unverified=unverified,
            missing=missing,
            has_probe=has_probe,
            site_count=site_count,
            capacity=capacity,
            headroom=headroom,
            at_capacity=at_capacity,
            created_at=created_at,
            updated_at=updated_at,
            last_error=last_error,
            last_checked_at=last_checked_at,
            account_ref=account_ref,
            serves_lines=serves_lines,
            notes=notes,
            monthly_budget_minor=monthly_budget_minor,
            budget_currency=budget_currency,
            supplier_cost_cap_minor=supplier_cost_cap_minor,
            vault_mount=vault_mount,
            vault_path=vault_path,
            probe=probe,
        )

        provider_account_with_probe.additional_properties = d
        return provider_account_with_probe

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
