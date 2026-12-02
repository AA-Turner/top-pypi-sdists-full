from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_plan_detail_allow_lists import AdminPlanDetailAllowLists
    from ..models.admin_plan_detail_limits import AdminPlanDetailLimits
    from ..models.admin_plan_detail_line_allow_list_defaults import AdminPlanDetailLineAllowListDefaults
    from ..models.admin_plan_detail_line_defaults import AdminPlanDetailLineDefaults
    from ..models.admin_plan_detail_version_allow_lists import AdminPlanDetailVersionAllowLists
    from ..models.admin_plan_detail_version_limits import AdminPlanDetailVersionLimits
    from ..models.admin_plan_price import AdminPlanPrice


T = TypeVar("T", bound="AdminPlanDetail")


@_attrs_define
class AdminPlanDetail:
    """One plan with everything the edit drawer needs. BOTH halves of the entitlement resolution are sent, not just the
    effective answer: `line_defaults` is the product line's underlay and `version_limits` is what this plan's version
    overrides on top. A staff member editing "disk" needs to know whether the 50 they see is the plan's own or
    inherited, because an edit always writes to the plan.

        Attributes:
            code (str):
            name (str):
            product_line (str):
            is_active (bool):
            sort_order (int):
            recommended (bool): The plan card that carries the public "Recommended" badge.
            version (int):
            limits (AdminPlanDetailLimits): Effective quota values - the line defaults overlaid with this version's own.
                **-1 means unlimited**, never "none".
            version_limits (AdminPlanDetailVersionLimits): The version's own quota overrides - the subset an edit is
                changing.
            line_defaults (AdminPlanDetailLineDefaults): The product line's quota underlay.
            allow_lists (AdminPlanDetailAllowLists): Effective allow-list values - the line defaults overlaid with this
                version's own. Today the only key is `included_domain_tlds`: which TLDs the plan's free domain
                (`included_domains`) may be spent on. **An absent or empty list means NO TLD is eligible**, never "any" - a plan
                gives away nothing until staff say what it covers. The wildcard is the single member `*`.
            version_allow_lists (AdminPlanDetailVersionAllowLists): The version's own allow-list overrides - the subset an
                edit changes.
            line_allow_list_defaults (AdminPlanDetailLineAllowListDefaults): The product line's allow-list underlay.
            prices (list[AdminPlanPrice]):
            editable_limits (list[str]):
            editable_allow_lists (list[str]): Every ALLOW_LIST entitlement code, in registry order - what `allow_lists` may
                carry on a revision. Served rather than hardcoded in the console for the same reason `editable_limits` is: a
                newly-registered key is editable the day it lands, and the two sides cannot drift.
            subscribers (int): Live subscriptions pinned to the CURRENT version. A revision does not move them - they keep
                the version they bought - so staff should see how many people that is before deciding whether an edit alone is
                enough.
    """

    code: str
    name: str
    product_line: str
    is_active: bool
    sort_order: int
    recommended: bool
    version: int
    limits: AdminPlanDetailLimits
    version_limits: AdminPlanDetailVersionLimits
    line_defaults: AdminPlanDetailLineDefaults
    allow_lists: AdminPlanDetailAllowLists
    version_allow_lists: AdminPlanDetailVersionAllowLists
    line_allow_list_defaults: AdminPlanDetailLineAllowListDefaults
    prices: list[AdminPlanPrice]
    editable_limits: list[str]
    editable_allow_lists: list[str]
    subscribers: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        product_line = self.product_line

        is_active = self.is_active

        sort_order = self.sort_order

        recommended = self.recommended

        version = self.version

        limits = self.limits.to_dict()

        version_limits = self.version_limits.to_dict()

        line_defaults = self.line_defaults.to_dict()

        allow_lists = self.allow_lists.to_dict()

        version_allow_lists = self.version_allow_lists.to_dict()

        line_allow_list_defaults = self.line_allow_list_defaults.to_dict()

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        editable_limits = self.editable_limits

        editable_allow_lists = self.editable_allow_lists

        subscribers = self.subscribers

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "product_line": product_line,
                "is_active": is_active,
                "sort_order": sort_order,
                "recommended": recommended,
                "version": version,
                "limits": limits,
                "version_limits": version_limits,
                "line_defaults": line_defaults,
                "allow_lists": allow_lists,
                "version_allow_lists": version_allow_lists,
                "line_allow_list_defaults": line_allow_list_defaults,
                "prices": prices,
                "editable_limits": editable_limits,
                "editable_allow_lists": editable_allow_lists,
                "subscribers": subscribers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_plan_detail_allow_lists import AdminPlanDetailAllowLists  # noqa: PLC0415
        from ..models.admin_plan_detail_limits import AdminPlanDetailLimits  # noqa: PLC0415
        from ..models.admin_plan_detail_line_allow_list_defaults import AdminPlanDetailLineAllowListDefaults  # noqa: PLC0415
        from ..models.admin_plan_detail_line_defaults import AdminPlanDetailLineDefaults  # noqa: PLC0415
        from ..models.admin_plan_detail_version_allow_lists import AdminPlanDetailVersionAllowLists  # noqa: PLC0415
        from ..models.admin_plan_detail_version_limits import AdminPlanDetailVersionLimits  # noqa: PLC0415
        from ..models.admin_plan_price import AdminPlanPrice  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        product_line = d.pop("product_line")

        is_active = d.pop("is_active")

        sort_order = d.pop("sort_order")

        recommended = d.pop("recommended")

        version = d.pop("version")

        limits = AdminPlanDetailLimits.from_dict(d.pop("limits"))

        version_limits = AdminPlanDetailVersionLimits.from_dict(d.pop("version_limits"))

        line_defaults = AdminPlanDetailLineDefaults.from_dict(d.pop("line_defaults"))

        allow_lists = AdminPlanDetailAllowLists.from_dict(d.pop("allow_lists"))

        version_allow_lists = AdminPlanDetailVersionAllowLists.from_dict(d.pop("version_allow_lists"))

        line_allow_list_defaults = AdminPlanDetailLineAllowListDefaults.from_dict(d.pop("line_allow_list_defaults"))

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = AdminPlanPrice.from_dict(prices_item_data)

            prices.append(prices_item)

        editable_limits = cast(list[str], d.pop("editable_limits"))

        editable_allow_lists = cast(list[str], d.pop("editable_allow_lists"))

        subscribers = d.pop("subscribers")

        admin_plan_detail = cls(
            code=code,
            name=name,
            product_line=product_line,
            is_active=is_active,
            sort_order=sort_order,
            recommended=recommended,
            version=version,
            limits=limits,
            version_limits=version_limits,
            line_defaults=line_defaults,
            allow_lists=allow_lists,
            version_allow_lists=version_allow_lists,
            line_allow_list_defaults=line_allow_list_defaults,
            prices=prices,
            editable_limits=editable_limits,
            editable_allow_lists=editable_allow_lists,
            subscribers=subscribers,
        )

        admin_plan_detail.additional_properties = d
        return admin_plan_detail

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
