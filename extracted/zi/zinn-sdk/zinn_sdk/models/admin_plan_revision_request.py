from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_plan_revision_request_interval import AdminPlanRevisionRequestInterval
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_plan_revision_request_allow_lists import AdminPlanRevisionRequestAllowLists
    from ..models.admin_plan_revision_request_limits import AdminPlanRevisionRequestLimits


T = TypeVar("T", bound="AdminPlanRevisionRequest")


@_attrs_define
class AdminPlanRevisionRequest:
    """Change what a package allows, or what it costs, or both. `limits` is a PARTIAL map of QUOTA entitlement code to a
    whole number, where **-1 means unlimited**. An omitted key is left as it is; there is no way to REMOVE a limit,
    because an absent `max_sites` is read as a cap of zero by the quota gate (it fails closed, deliberately), so "no
    limit" must be said out loud as -1 rather than by deletion.

    **At least one of `limits`, `allow_lists` or `price_minor` is required** — a revision that changes nothing is
    refused, because it would mint a new version, retire the old one and return 201 while the catalogue was untouched,
    and the version ordinal is exactly what staff read to confirm an edit took effect. Note the distinction that makes
    this precise: `allow_lists: {"included_domain_tlds": []}` IS a change (it withdraws the free domain from every TLD),
    while `allow_lists: {}` is not.

    ⛔ `limits` is optional, which it was NOT before #1739: it was required and non-empty, so changing only a price was
    impossible even though that is the owner's standing ruling for this console. Worse, the workaround corrupted the
    plan — restating an unrelated quota MATERIALISES it onto the new version as an override, severing the plan's
    inheritance from its product line's defaults.

        Attributes:
            limits (AdminPlanRevisionRequestLimits | Unset):
            allow_lists (AdminPlanRevisionRequestAllowLists | Unset): A PARTIAL map of ALLOW_LIST entitlement code to its
                members. Today the only key is `included_domain_tlds` — which TLDs this plan's free domain may be spent on
                (owner ruling 2026-08-14: a staff-editable eligible-TLD allow-list per plan).

                Members are normalised on write: lower-cased, stripped of a leading dot, and de-duplicated, so `.CO.UK` is
                stored as `co.uk` — the spelling the matcher compares against. A blank member is refused rather than dropped.
                The single member `*` is the wildcard meaning every TLD.

                ⛔ **An empty array means NO TLD is eligible**, which is a real and saveable decision, not a no-op. An omitted
                key is left as it is.
            price_minor (int | Unset): Optional new USD list price for `interval` on the new version. A `Price` is immutable
                too, so this is the only way to change one.
            interval (AdminPlanRevisionRequestInterval | Unset):  Default: AdminPlanRevisionRequestInterval.MONTHLY.
            reason (str | Unset):
    """

    limits: AdminPlanRevisionRequestLimits | Unset = UNSET
    allow_lists: AdminPlanRevisionRequestAllowLists | Unset = UNSET
    price_minor: int | Unset = UNSET
    interval: AdminPlanRevisionRequestInterval | Unset = AdminPlanRevisionRequestInterval.MONTHLY
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        limits: dict[str, Any] | Unset = UNSET
        if not isinstance(self.limits, Unset):
            limits = self.limits.to_dict()

        allow_lists: dict[str, Any] | Unset = UNSET
        if not isinstance(self.allow_lists, Unset):
            allow_lists = self.allow_lists.to_dict()

        price_minor = self.price_minor

        interval: str | Unset = UNSET
        if not isinstance(self.interval, Unset):
            interval = self.interval.value

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if limits is not UNSET:
            field_dict["limits"] = limits
        if allow_lists is not UNSET:
            field_dict["allow_lists"] = allow_lists
        if price_minor is not UNSET:
            field_dict["price_minor"] = price_minor
        if interval is not UNSET:
            field_dict["interval"] = interval
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_plan_revision_request_allow_lists import AdminPlanRevisionRequestAllowLists  # noqa: PLC0415
        from ..models.admin_plan_revision_request_limits import AdminPlanRevisionRequestLimits  # noqa: PLC0415

        d = dict(src_dict)
        _limits = d.pop("limits", UNSET)
        limits: AdminPlanRevisionRequestLimits | Unset
        if isinstance(_limits, Unset):
            limits = UNSET
        else:
            limits = AdminPlanRevisionRequestLimits.from_dict(_limits)

        _allow_lists = d.pop("allow_lists", UNSET)
        allow_lists: AdminPlanRevisionRequestAllowLists | Unset
        if isinstance(_allow_lists, Unset):
            allow_lists = UNSET
        else:
            allow_lists = AdminPlanRevisionRequestAllowLists.from_dict(_allow_lists)

        price_minor = d.pop("price_minor", UNSET)

        _interval = d.pop("interval", UNSET)
        interval: AdminPlanRevisionRequestInterval | Unset
        if isinstance(_interval, Unset):
            interval = UNSET
        else:
            interval = AdminPlanRevisionRequestInterval(_interval)

        reason = d.pop("reason", UNSET)

        admin_plan_revision_request = cls(
            limits=limits,
            allow_lists=allow_lists,
            price_minor=price_minor,
            interval=interval,
            reason=reason,
        )

        admin_plan_revision_request.additional_properties = d
        return admin_plan_revision_request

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
