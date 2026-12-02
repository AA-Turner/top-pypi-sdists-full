from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerClientPlanSet")


@_attrs_define
class ResellerClientPlanSet:
    """
    Attributes:
        plan_code (str): The plan to put this client on, by code — the value your product's module settings carry. The
            newest active version of it is always what is granted.
        interval (str | Unset): Billing interval for the wholesale line. Defaults to `monthly`.
    """

    plan_code: str
    interval: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        interval = self.interval

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_code": plan_code,
            }
        )
        if interval is not UNSET:
            field_dict["interval"] = interval

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        interval = d.pop("interval", UNSET)

        reseller_client_plan_set = cls(
            plan_code=plan_code,
            interval=interval,
        )

        return reseller_client_plan_set
