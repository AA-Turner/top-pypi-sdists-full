from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.provider_account_intake import ProviderAccountIntake
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.provider_account_update_credentials import ProviderAccountUpdateCredentials


T = TypeVar("T", bound="ProviderAccountUpdate")


@_attrs_define
class ProviderAccountUpdate:
    """At least one field. Scope, category and vendor are deliberately absent — changing them would re-point every placed
    site at a different provider.

        Attributes:
            label (str | Unset):
            enabled (bool | Unset):
            intake (ProviderAccountIntake | Unset): Whether the account may receive NEW placements. `closed` means the
                account is healthy, keeps serving every site already placed on it, and is never elected for anything new — the
                legacy upstream reseller account carrying the V1 estate is the case this exists for. It is deliberately not the
                same as `enabled: false`, which says something is wrong with the account; conflating them files a load-bearing
                account under "broken", where the next triage pass turns it back on.
            notes (str | Unset):
            capacity (int | None | Unset): Raise, lower or clear the ceiling. `null` clears it back to unbounded, so "sent
                as null" and "not sent" are different requests. Lowering it BELOW the live `site_count` is allowed on purpose:
                that is how an operator says "stop putting new sites here" after discovering a real limit, and it must not
                require evicting live sites to express.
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
            monthly_budget_minor (int | None | Unset): Set, change or clear (`null`) the provider-side monthly budget, in
                integer minor units. Setting it requires `budget_currency` (422 otherwise): a bare number is not a budget, and
                the alarm never guesses an FX rate.
            budget_currency (str | Unset): ISO 4217 currency of `monthly_budget_minor`, e.g. USD.
            supplier_cost_cap_minor (int | None | Unset): Set, raise or clear (`null`) the supplier's own monthly cost
                ceiling, in US cents. Raising it (or `capacity`) re-opens selling on the next catalogue read: the supplier's
                refusal flag and the cached headroom are dropped.
            credentials (ProviderAccountUpdateCredentials | Unset): Rotates the secret in place at the account's existing
                Vault path.
    """

    label: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    intake: ProviderAccountIntake | Unset = UNSET
    notes: str | Unset = UNSET
    capacity: int | None | Unset = UNSET
    serves_lines: list[str] | Unset = UNSET
    monthly_budget_minor: int | None | Unset = UNSET
    budget_currency: str | Unset = UNSET
    supplier_cost_cap_minor: int | None | Unset = UNSET
    credentials: ProviderAccountUpdateCredentials | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        enabled = self.enabled

        intake: str | Unset = UNSET
        if not isinstance(self.intake, Unset):
            intake = self.intake.value

        notes = self.notes

        capacity: int | None | Unset
        if isinstance(self.capacity, Unset):
            capacity = UNSET
        else:
            capacity = self.capacity

        serves_lines: list[str] | Unset = UNSET
        if not isinstance(self.serves_lines, Unset):
            serves_lines = self.serves_lines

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

        credentials: dict[str, Any] | Unset = UNSET
        if not isinstance(self.credentials, Unset):
            credentials = self.credentials.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if label is not UNSET:
            field_dict["label"] = label
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if intake is not UNSET:
            field_dict["intake"] = intake
        if notes is not UNSET:
            field_dict["notes"] = notes
        if capacity is not UNSET:
            field_dict["capacity"] = capacity
        if serves_lines is not UNSET:
            field_dict["serves_lines"] = serves_lines
        if monthly_budget_minor is not UNSET:
            field_dict["monthly_budget_minor"] = monthly_budget_minor
        if budget_currency is not UNSET:
            field_dict["budget_currency"] = budget_currency
        if supplier_cost_cap_minor is not UNSET:
            field_dict["supplier_cost_cap_minor"] = supplier_cost_cap_minor
        if credentials is not UNSET:
            field_dict["credentials"] = credentials

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.provider_account_update_credentials import ProviderAccountUpdateCredentials  # noqa: PLC0415

        d = dict(src_dict)
        label = d.pop("label", UNSET)

        enabled = d.pop("enabled", UNSET)

        _intake = d.pop("intake", UNSET)
        intake: ProviderAccountIntake | Unset
        if isinstance(_intake, Unset):
            intake = UNSET
        else:
            intake = ProviderAccountIntake(_intake)

        notes = d.pop("notes", UNSET)

        def _parse_capacity(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        capacity = _parse_capacity(d.pop("capacity", UNSET))

        serves_lines = cast(list[str], d.pop("serves_lines", UNSET))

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

        _credentials = d.pop("credentials", UNSET)
        credentials: ProviderAccountUpdateCredentials | Unset
        if isinstance(_credentials, Unset):
            credentials = UNSET
        else:
            credentials = ProviderAccountUpdateCredentials.from_dict(_credentials)

        provider_account_update = cls(
            label=label,
            enabled=enabled,
            intake=intake,
            notes=notes,
            capacity=capacity,
            serves_lines=serves_lines,
            monthly_budget_minor=monthly_budget_minor,
            budget_currency=budget_currency,
            supplier_cost_cap_minor=supplier_cost_cap_minor,
            credentials=credentials,
        )

        provider_account_update.additional_properties = d
        return provider_account_update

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
