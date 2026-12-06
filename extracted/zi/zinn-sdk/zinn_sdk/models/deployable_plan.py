from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_capacity_source import SiteCapacitySource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.deployable_plan_lines_item import DeployablePlanLinesItem
    from ..models.site_capacity_breakdown import SiteCapacityBreakdown


T = TypeVar("T", bound="DeployablePlan")


@_attrs_define
class DeployablePlan:
    """One plan the customer already holds that a site can be deployed into, plus the product lines it can take. Every
    field `SiteCapacity` defines means the same thing here and is disclosed under the same two gates; the fields below
    are what turns a capacity answer into somewhere a customer can actually click.

    ⛔ A **card is a plan, not a line.** A single agency or reseller plan covers every line it can deploy to, so
    rendering one tile per line would put the customer back in front of the flat catalogue this endpoint exists to
    replace.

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
            product_line (str): The product line this entry's figures were resolved for — the plan's own line. Empty only
                for a staff grant, which has no plan. Example: footprint_free.
            covers_all_lines (bool): Whether this grant covers every site-hosting line rather than just its own. True for a
                staff organization and for an agency/reseller plan, whose whole purpose is hosting other people's sites — a
                reseller's client organizations hold no plan of their own, so a plan that covered only its own line would refuse
                every client site. Derived from the plan's `client_orgs` grant, never from a list of line codes. Example: False.
            lines (list[DeployablePlanLinesItem]): The product lines a site may be created on against this plan. Never empty
                — a grant that can take a site on no line at all is not a deploy target and is omitted from `data` entirely.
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
            plan_code (None | str | Unset): The plan's catalogue code. Null for a staff grant or a trial. Example: pbn_25.
            plan_name (None | str | Unset): The plan's name, as the customer knows it. This is what a Deploy card is titled
                and what a refusal names, so the customer knows which plan to upgrade rather than being told "your plan" when
                they hold several. Example: PBN 25.
            subscription_id (None | Unset | UUID): The subscription being spent, so a deploy can be attributed to it. Null
                for a staff grant or a trial, neither of which has one. ⚖️ DAY-0030: an org holding several plans on one line
                gets ONE ENTRY PER PLAN, each with its own `limit`/`used`/`remaining`, and the create must name the one it uses.
            trial_id (None | Unset | UUID): The trial behind this entry when `source` is `trial` (send it as
                `SiteCreate.trial_id`). Each live trial is its own entry. Null otherwise.
            region (None | str | Unset): The region the package was bought for (`Subscription.region`), a preference rather
                than a guarantee. Null when none was chosen. Example: eu-central.
            unavailable_reason (None | str | Unset): The refusal key a create into this package would get for standing
                (`refusal.hosting.packageNotInGoodStanding`), so the picker shows the package disabled with the reason. Null
                when it may be chosen; a full package is told by `has_room`, which is also false whenever this is set. Example:
                refusal.hosting.packageNotInGoodStanding.
            slot_addon (None | str | Unset): The catalogue code of the add-on that buys one more website slot on this plan
                (`POST /v1/extras/{code}/purchase`), priced from the plan's own ladder. Null when the figures are undisclosed,
                the plan is uncapped, the plan belongs to a parent organization, or the line's ladder has no slot gap to price.
                Example: site_slot_footprint_free.
    """

    has_room: bool
    unlimited: bool
    source: SiteCapacitySource
    has_plan: bool
    broken_chain: bool
    awaiting_provider_plan: bool
    disclosed: bool
    managed_elsewhere: bool
    product_line: str
    covers_all_lines: bool
    lines: list[DeployablePlanLinesItem]
    assign_plan_org_id: None | Unset | UUID = UNSET
    limit: int | None | Unset = UNSET
    used: int | None | Unset = UNSET
    remaining: int | None | Unset = UNSET
    added_slots: int | None | Unset = UNSET
    entitling_org_id: None | Unset | UUID = UNSET
    breakdown: SiteCapacityBreakdown | Unset = UNSET
    plan_code: None | str | Unset = UNSET
    plan_name: None | str | Unset = UNSET
    subscription_id: None | Unset | UUID = UNSET
    trial_id: None | Unset | UUID = UNSET
    region: None | str | Unset = UNSET
    unavailable_reason: None | str | Unset = UNSET
    slot_addon: None | str | Unset = UNSET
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

        product_line = self.product_line

        covers_all_lines = self.covers_all_lines

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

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

        plan_code: None | str | Unset
        if isinstance(self.plan_code, Unset):
            plan_code = UNSET
        else:
            plan_code = self.plan_code

        plan_name: None | str | Unset
        if isinstance(self.plan_name, Unset):
            plan_name = UNSET
        else:
            plan_name = self.plan_name

        subscription_id: None | str | Unset
        if isinstance(self.subscription_id, Unset):
            subscription_id = UNSET
        elif isinstance(self.subscription_id, UUID):
            subscription_id = str(self.subscription_id)
        else:
            subscription_id = self.subscription_id

        trial_id: None | str | Unset
        if isinstance(self.trial_id, Unset):
            trial_id = UNSET
        elif isinstance(self.trial_id, UUID):
            trial_id = str(self.trial_id)
        else:
            trial_id = self.trial_id

        region: None | str | Unset
        if isinstance(self.region, Unset):
            region = UNSET
        else:
            region = self.region

        unavailable_reason: None | str | Unset
        if isinstance(self.unavailable_reason, Unset):
            unavailable_reason = UNSET
        else:
            unavailable_reason = self.unavailable_reason

        slot_addon: None | str | Unset
        if isinstance(self.slot_addon, Unset):
            slot_addon = UNSET
        else:
            slot_addon = self.slot_addon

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
                "product_line": product_line,
                "covers_all_lines": covers_all_lines,
                "lines": lines,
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
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if plan_name is not UNSET:
            field_dict["plan_name"] = plan_name
        if subscription_id is not UNSET:
            field_dict["subscription_id"] = subscription_id
        if trial_id is not UNSET:
            field_dict["trial_id"] = trial_id
        if region is not UNSET:
            field_dict["region"] = region
        if unavailable_reason is not UNSET:
            field_dict["unavailable_reason"] = unavailable_reason
        if slot_addon is not UNSET:
            field_dict["slot_addon"] = slot_addon

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.deployable_plan_lines_item import DeployablePlanLinesItem  # noqa: PLC0415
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

        product_line = d.pop("product_line")

        covers_all_lines = d.pop("covers_all_lines")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = DeployablePlanLinesItem.from_dict(lines_item_data)

            lines.append(lines_item)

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

        def _parse_plan_code(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        plan_code = _parse_plan_code(d.pop("plan_code", UNSET))

        def _parse_plan_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        plan_name = _parse_plan_name(d.pop("plan_name", UNSET))

        def _parse_subscription_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                subscription_id_type_1 = UUID(data)

                return subscription_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        subscription_id = _parse_subscription_id(d.pop("subscription_id", UNSET))

        def _parse_trial_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_id_type_1 = UUID(data)

                return trial_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        trial_id = _parse_trial_id(d.pop("trial_id", UNSET))

        def _parse_region(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        region = _parse_region(d.pop("region", UNSET))

        def _parse_unavailable_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        unavailable_reason = _parse_unavailable_reason(d.pop("unavailable_reason", UNSET))

        def _parse_slot_addon(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        slot_addon = _parse_slot_addon(d.pop("slot_addon", UNSET))

        deployable_plan = cls(
            has_room=has_room,
            unlimited=unlimited,
            source=source,
            has_plan=has_plan,
            broken_chain=broken_chain,
            awaiting_provider_plan=awaiting_provider_plan,
            disclosed=disclosed,
            managed_elsewhere=managed_elsewhere,
            product_line=product_line,
            covers_all_lines=covers_all_lines,
            lines=lines,
            assign_plan_org_id=assign_plan_org_id,
            limit=limit,
            used=used,
            remaining=remaining,
            added_slots=added_slots,
            entitling_org_id=entitling_org_id,
            breakdown=breakdown,
            plan_code=plan_code,
            plan_name=plan_name,
            subscription_id=subscription_id,
            trial_id=trial_id,
            region=region,
            unavailable_reason=unavailable_reason,
            slot_addon=slot_addon,
        )

        deployable_plan.additional_properties = d
        return deployable_plan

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
