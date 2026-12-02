from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_service_package_option_direction import ResellerServicePackageOptionDirection
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.reseller_service_package_option_blocked_detail import ResellerServicePackageOptionBlockedDetail


T = TypeVar("T", bound="ResellerServicePackageOption")


@_attrs_define
class ResellerServicePackageOption:
    """One package this client's service could be moved onto, already scored against what they are actually using.

    Attributes:
        plan_code (str): The code to send to `changeResellerServicePackage`, and the value to put in the product's
            module settings in your billing panel.
        plan_name (str):
        direction (ResellerServicePackageOptionDirection): By list price — what the word means to a customer — not by
            allowance arithmetic across the entitlement matrix.
        eligible (bool): Whether this service may move onto it right now.
        blocked_reason (str | Unset): A **stable code**, never prose, so your panel can render it in its own language:
            `usage_exceeds` · `account_over_limit` · `platform_mismatch` · `no_price` · `unknown_package_type` ·
            `different_target` · `no_package_type`. Empty when `eligible` is true.
        blocked_detail (ResellerServicePackageOptionBlockedDetail | Unset): The numbers behind `usage_exceeds` and
            `account_over_limit` — limit identifier → `{in_use, allowed}` — so a screen can say which limit and by how much
            rather than "this is not allowed".
        wholesale_amount_minor (int | None | Unset): What **Zinn® charges you** for one period of this plan, after your
            programme's discount, in integer minor units. `null` — never `0` — when the catalogue holds no price in the
            currency asked for.
        wholesale_currency (None | str | Unset):
        sell_amount_minor (int | None | Unset): What **you charge your client**: your own price-list row where you have
            authored one, otherwise our list price plus your default markup. `null`, never `0`, when it cannot be resolved.
        sell_currency (None | str | Unset):
    """

    plan_code: str
    plan_name: str
    direction: ResellerServicePackageOptionDirection
    eligible: bool
    blocked_reason: str | Unset = UNSET
    blocked_detail: ResellerServicePackageOptionBlockedDetail | Unset = UNSET
    wholesale_amount_minor: int | None | Unset = UNSET
    wholesale_currency: None | str | Unset = UNSET
    sell_amount_minor: int | None | Unset = UNSET
    sell_currency: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        plan_name = self.plan_name

        direction = self.direction.value

        eligible = self.eligible

        blocked_reason = self.blocked_reason

        blocked_detail: dict[str, Any] | Unset = UNSET
        if not isinstance(self.blocked_detail, Unset):
            blocked_detail = self.blocked_detail.to_dict()

        wholesale_amount_minor: int | None | Unset
        if isinstance(self.wholesale_amount_minor, Unset):
            wholesale_amount_minor = UNSET
        else:
            wholesale_amount_minor = self.wholesale_amount_minor

        wholesale_currency: None | str | Unset
        if isinstance(self.wholesale_currency, Unset):
            wholesale_currency = UNSET
        else:
            wholesale_currency = self.wholesale_currency

        sell_amount_minor: int | None | Unset
        if isinstance(self.sell_amount_minor, Unset):
            sell_amount_minor = UNSET
        else:
            sell_amount_minor = self.sell_amount_minor

        sell_currency: None | str | Unset
        if isinstance(self.sell_currency, Unset):
            sell_currency = UNSET
        else:
            sell_currency = self.sell_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_code": plan_code,
                "plan_name": plan_name,
                "direction": direction,
                "eligible": eligible,
            }
        )
        if blocked_reason is not UNSET:
            field_dict["blocked_reason"] = blocked_reason
        if blocked_detail is not UNSET:
            field_dict["blocked_detail"] = blocked_detail
        if wholesale_amount_minor is not UNSET:
            field_dict["wholesale_amount_minor"] = wholesale_amount_minor
        if wholesale_currency is not UNSET:
            field_dict["wholesale_currency"] = wholesale_currency
        if sell_amount_minor is not UNSET:
            field_dict["sell_amount_minor"] = sell_amount_minor
        if sell_currency is not UNSET:
            field_dict["sell_currency"] = sell_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_service_package_option_blocked_detail import ResellerServicePackageOptionBlockedDetail  # noqa: PLC0415

        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        direction = ResellerServicePackageOptionDirection(d.pop("direction"))

        eligible = d.pop("eligible")

        blocked_reason = d.pop("blocked_reason", UNSET)

        _blocked_detail = d.pop("blocked_detail", UNSET)
        blocked_detail: ResellerServicePackageOptionBlockedDetail | Unset
        if isinstance(_blocked_detail, Unset):
            blocked_detail = UNSET
        else:
            blocked_detail = ResellerServicePackageOptionBlockedDetail.from_dict(_blocked_detail)

        def _parse_wholesale_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        wholesale_amount_minor = _parse_wholesale_amount_minor(d.pop("wholesale_amount_minor", UNSET))

        def _parse_wholesale_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        wholesale_currency = _parse_wholesale_currency(d.pop("wholesale_currency", UNSET))

        def _parse_sell_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        sell_amount_minor = _parse_sell_amount_minor(d.pop("sell_amount_minor", UNSET))

        def _parse_sell_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        sell_currency = _parse_sell_currency(d.pop("sell_currency", UNSET))

        reseller_service_package_option = cls(
            plan_code=plan_code,
            plan_name=plan_name,
            direction=direction,
            eligible=eligible,
            blocked_reason=blocked_reason,
            blocked_detail=blocked_detail,
            wholesale_amount_minor=wholesale_amount_minor,
            wholesale_currency=wholesale_currency,
            sell_amount_minor=sell_amount_minor,
            sell_currency=sell_currency,
        )

        reseller_service_package_option.additional_properties = d
        return reseller_service_package_option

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
