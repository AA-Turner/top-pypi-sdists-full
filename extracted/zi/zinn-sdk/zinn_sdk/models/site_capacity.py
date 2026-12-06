from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_capacity_source import SiteCapacitySource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_capacity_breakdown import SiteCapacityBreakdown


T = TypeVar("T", bound="SiteCapacity")


@_attrs_define
class SiteCapacity:
    """The organization's site cap as the create applies it — who grants it, how big it is, and how much is spent.

    ⛔ `limit`, `used`, `remaining` and `entitling_org_id` are `null` in two distinguishable situations and a client must
    render **neither as a count**: `disclosed: false` (the plan is not this tenant's to see — say so in words, using
    `managed_elsewhere`), and `unlimited: true` (there is genuinely no cap). They are omitted rather than zeroed because
    a zero is a number, and a wrong one.

        Attributes:
            has_room (bool): Whether one more site may be created right now. Always answered, at every permission level — it
                discloses nothing a caller cannot obtain by POSTing. Advisory: no lock is taken, so a concurrent create may
                still win the last slot. Example: True.
            unlimited (bool): Whether the grant is uncapped. When true, `limit` and `remaining` are null. Example: False.
            source (SiteCapacitySource): What grants the allowance — `subscription`, `trial`, `staff`, or `none` when
                nothing in the organization chain grants hosting at all. Example: subscription.
            has_plan (bool): Whether anything grants hosting. `false` is the `PLAN_REQUIRED` state the create would refuse
                with, reported before the customer fills the form in. Example: True.
            broken_chain (bool): The organization's `parent_org` chain could not be walked — a data defect, not a customer
                without a plan. A client must say "contact support" for this, never "choose a plan", or it sells somebody a plan
                they may already have. Example: False.
            awaiting_provider_plan (bool): The organization is a client of a reseller and its provider has not set up a plan
                (package) for it yet, so nothing can be created (P5-157). It inherits nothing from the reseller's own plan. A
                client must say "your provider has not set up a plan for you yet" and never offer our plans; existing sites keep
                running. Example: False.
            disclosed (bool): Whether the figures below are populated. False when the caller lacks `billing.view`, or when
                the governing plan belongs to an organization outside their scope. Example: True.
            managed_elsewhere (bool): There IS a plan, and it is not this caller's to see — a client organization hosted
                under its parent's plan. The sentence to render instead of a number. Example: False.
            assign_plan_org_id (None | Unset | UUID): Set only by `GET /v1/sites/capacity` when `awaiting_provider_plan` is
                true AND the caller is the provider acting as this client (it holds `reseller.provision` on the reseller that
                owes the plan): that reseller's organization id. The client then says "Assign a plan to this client" and assigns
                it through `POST /v1/reseller/clients/{orgId}/plan` from that organization, never "ask your provider". `null`
                for everybody else, including the client's own staff.
            limit (int | None | Unset): How many sites the plan covers. Null when undisclosed or unlimited. Example: 25.
            used (int | None | Unset): Sites already consuming the allowance, counted across the entitling organization's
                whole subtree. Null when undisclosed. Example: 7.
            remaining (int | None | Unset): Slots left, never negative — a downgrade to a smaller tier does not delete
                existing sites, so `used` may legitimately exceed `limit`. Null when undisclosed or unlimited. Example: 18.
            added_slots (int | None | Unset): Website slots bought as add-ons on the plan's line, already included in
                `limit` — so a screen can say "25 in your plan + 3 added" without adding them a second time. Null exactly when
                `limit` is. Example: 0.
            entitling_org_id (None | Unset | UUID): Which organization's plan applied — this one, or an ancestor under
                hierarchical tenancy. Null when undisclosed.
            breakdown (SiteCapacityBreakdown | Unset): `used`, split by the site status holding each slot — the answer to
                "what are my occupied slots actually holding?". Keys are `SiteStatus` values; the counts sum to `used` exactly.

                ⛔ **`used` is true and incomplete without this.** Every status except `deleted` occupies a slot, deliberately: a
                failed build is retriable and a suspended site's content is retained on disk, so both keep their capacity.
                Measured on production 2026-08-21 through a real customer's own session: `used: 37` — active 15, failed 14,
                deleting 8. **22 of 37 occupied slots were not running sites**, and a customer at their cap who deletes one to
                make room gets nothing until the purge completes seven days later. Render this, or the figure you show is
                correct and misleading.

                Empty `{}` when the figures are undisclosed or the grant is unlimited (there is no total to explain). A status
                with no sites is **omitted**, never sent as `0`, so a client can render one clause per key without composing
                "and 0 failed". Example: {'active': 15, 'failed': 13, 'deleting': 8, 'provisioning': 1}.
    """

    has_room: bool
    unlimited: bool
    source: SiteCapacitySource
    has_plan: bool
    broken_chain: bool
    awaiting_provider_plan: bool
    disclosed: bool
    managed_elsewhere: bool
    assign_plan_org_id: None | Unset | UUID = UNSET
    limit: int | None | Unset = UNSET
    used: int | None | Unset = UNSET
    remaining: int | None | Unset = UNSET
    added_slots: int | None | Unset = UNSET
    entitling_org_id: None | Unset | UUID = UNSET
    breakdown: SiteCapacityBreakdown | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        has_room = self.has_room

        unlimited = self.unlimited

        source = self.source.value

        has_plan = self.has_plan

        broken_chain = self.broken_chain

        awaiting_provider_plan = self.awaiting_provider_plan

        disclosed = self.disclosed

        managed_elsewhere = self.managed_elsewhere

        assign_plan_org_id: None | str | Unset
        if isinstance(self.assign_plan_org_id, Unset):
            assign_plan_org_id = UNSET
        elif isinstance(self.assign_plan_org_id, UUID):
            assign_plan_org_id = str(self.assign_plan_org_id)
        else:
            assign_plan_org_id = self.assign_plan_org_id

        limit: int | None | Unset
        if isinstance(self.limit, Unset):
            limit = UNSET
        else:
            limit = self.limit

        used: int | None | Unset
        if isinstance(self.used, Unset):
            used = UNSET
        else:
            used = self.used

        remaining: int | None | Unset
        if isinstance(self.remaining, Unset):
            remaining = UNSET
        else:
            remaining = self.remaining

        added_slots: int | None | Unset
        if isinstance(self.added_slots, Unset):
            added_slots = UNSET
        else:
            added_slots = self.added_slots

        entitling_org_id: None | str | Unset
        if isinstance(self.entitling_org_id, Unset):
            entitling_org_id = UNSET
        elif isinstance(self.entitling_org_id, UUID):
            entitling_org_id = str(self.entitling_org_id)
        else:
            entitling_org_id = self.entitling_org_id

        breakdown: dict[str, Any] | Unset = UNSET
        if not isinstance(self.breakdown, Unset):
            breakdown = self.breakdown.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "has_room": has_room,
                "unlimited": unlimited,
                "source": source,
                "has_plan": has_plan,
                "broken_chain": broken_chain,
                "awaiting_provider_plan": awaiting_provider_plan,
                "disclosed": disclosed,
                "managed_elsewhere": managed_elsewhere,
            }
        )
        if assign_plan_org_id is not UNSET:
            field_dict["assign_plan_org_id"] = assign_plan_org_id
        if limit is not UNSET:
            field_dict["limit"] = limit
        if used is not UNSET:
            field_dict["used"] = used
        if remaining is not UNSET:
            field_dict["remaining"] = remaining
        if added_slots is not UNSET:
            field_dict["added_slots"] = added_slots
        if entitling_org_id is not UNSET:
            field_dict["entitling_org_id"] = entitling_org_id
        if breakdown is not UNSET:
            field_dict["breakdown"] = breakdown

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_capacity_breakdown import SiteCapacityBreakdown  # noqa: PLC0415

        d = dict(src_dict)
        has_room = d.pop("has_room")

        unlimited = d.pop("unlimited")

        source = SiteCapacitySource(d.pop("source"))

        has_plan = d.pop("has_plan")

        broken_chain = d.pop("broken_chain")

        awaiting_provider_plan = d.pop("awaiting_provider_plan")

        disclosed = d.pop("disclosed")

        managed_elsewhere = d.pop("managed_elsewhere")

        def _parse_assign_plan_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                assign_plan_org_id_type_0 = UUID(data)

                return assign_plan_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        assign_plan_org_id = _parse_assign_plan_org_id(d.pop("assign_plan_org_id", UNSET))

        def _parse_limit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        limit = _parse_limit(d.pop("limit", UNSET))

        def _parse_used(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        used = _parse_used(d.pop("used", UNSET))

        def _parse_remaining(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        remaining = _parse_remaining(d.pop("remaining", UNSET))

        def _parse_added_slots(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        added_slots = _parse_added_slots(d.pop("added_slots", UNSET))

        def _parse_entitling_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                entitling_org_id_type_1 = UUID(data)

                return entitling_org_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        entitling_org_id = _parse_entitling_org_id(d.pop("entitling_org_id", UNSET))

        _breakdown = d.pop("breakdown", UNSET)
        breakdown: SiteCapacityBreakdown | Unset
        if isinstance(_breakdown, Unset):
            breakdown = UNSET
        else:
            breakdown = SiteCapacityBreakdown.from_dict(_breakdown)

        site_capacity = cls(
            has_room=has_room,
            unlimited=unlimited,
            source=source,
            has_plan=has_plan,
            broken_chain=broken_chain,
            awaiting_provider_plan=awaiting_provider_plan,
            disclosed=disclosed,
            managed_elsewhere=managed_elsewhere,
            assign_plan_org_id=assign_plan_org_id,
            limit=limit,
            used=used,
            remaining=remaining,
            added_slots=added_slots,
            entitling_org_id=entitling_org_id,
            breakdown=breakdown,
        )

        site_capacity.additional_properties = d
        return site_capacity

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
