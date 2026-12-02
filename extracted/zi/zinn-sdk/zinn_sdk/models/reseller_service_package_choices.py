from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.reseller_service_package_option import ResellerServicePackageOption


T = TypeVar("T", bound="ResellerServicePackageChoices")


@_attrs_define
class ResellerServicePackageChoices:
    """Where this service sits now, and everywhere it could move to.

    Attributes:
        changeable (bool): False when the surface is shut whatever plan is picked — see `reason`. Your panel should hide
            the upgrade control rather than offer one that cannot work.
        options (list[ResellerServicePackageOption]):
        current_plan_code (None | str | Unset):
        current_plan_name (None | str | Unset):
        reason (str | Unset): Why, when `changeable` is false. A stable code: `no_subscription` · `not_billable` ·
            `no_package_type` · `subscription_not_live` · `renewal_unpaid` (the subscription owes an unpaid renewal; pay it
            first, then change plan).

            ⛔ `shared_subscription` is retired (2026-09-08) and is never returned again — a plan covering several sites is
            changed for all of them rather than declined.
    """

    changeable: bool
    options: list[ResellerServicePackageOption]
    current_plan_code: None | str | Unset = UNSET
    current_plan_name: None | str | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        changeable = self.changeable

        options = []
        for options_item_data in self.options:
            options_item = options_item_data.to_dict()
            options.append(options_item)

        current_plan_code: None | str | Unset
        if isinstance(self.current_plan_code, Unset):
            current_plan_code = UNSET
        else:
            current_plan_code = self.current_plan_code

        current_plan_name: None | str | Unset
        if isinstance(self.current_plan_name, Unset):
            current_plan_name = UNSET
        else:
            current_plan_name = self.current_plan_name

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "changeable": changeable,
                "options": options,
            }
        )
        if current_plan_code is not UNSET:
            field_dict["current_plan_code"] = current_plan_code
        if current_plan_name is not UNSET:
            field_dict["current_plan_name"] = current_plan_name
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_service_package_option import ResellerServicePackageOption  # noqa: PLC0415

        d = dict(src_dict)
        changeable = d.pop("changeable")

        options = []
        _options = d.pop("options")
        for options_item_data in _options:
            options_item = ResellerServicePackageOption.from_dict(options_item_data)

            options.append(options_item)

        def _parse_current_plan_code(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        current_plan_code = _parse_current_plan_code(d.pop("current_plan_code", UNSET))

        def _parse_current_plan_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        current_plan_name = _parse_current_plan_name(d.pop("current_plan_name", UNSET))

        reason = d.pop("reason", UNSET)

        reseller_service_package_choices = cls(
            changeable=changeable,
            options=options,
            current_plan_code=current_plan_code,
            current_plan_name=current_plan_name,
            reason=reason,
        )

        reseller_service_package_choices.additional_properties = d
        return reseller_service_package_choices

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
