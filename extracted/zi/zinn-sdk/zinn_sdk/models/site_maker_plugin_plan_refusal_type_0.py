from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_maker_plugin_plan_refusal_type_0_kind import SiteMakerPluginPlanRefusalType0Kind

T = TypeVar("T", bound="SiteMakerPluginPlanRefusalType0")


@_attrs_define
class SiteMakerPluginPlanRefusalType0:
    """Set when the platform DECLINED on purpose rather than failed — out of AI credit, or an org not in good standing.
    `null` when no refusal happened. ⛔ A separate field from `notes` because a consumer has to tell *"we chose not to"*
    from *"the vendor was unavailable"*: the first has an action the customer can take and the second does not, and
    showing an outage message for a deliberate refusal tells a customer to watch a vendor's status page when the true
    answer is "top up".

        Attributes:
            kind (SiteMakerPluginPlanRefusalType0Kind): `out_of_credit` is the customer's to fix and carries a top-up
                action. `unavailable` is ours — no vendor is named and no status page is linked, because blaming a third party
                for our own configuration is the reverse of what the customer-facing AI failure rules exist to achieve.
            code (str): Machine-readable code, for a client to branch on.
            message (str): The sentence to show. Authored by the platform, never a vendor's error text.
            balance_micros (int): What the org holds right now, USD micros. Zero when it does not apply.
            can_buy (bool): Whether buying credit would actually clear this refusal. `false` for the platform's own
                ceilings, where a top-up button would send the customer to a screen that cannot help them.
    """

    kind: SiteMakerPluginPlanRefusalType0Kind
    code: str
    message: str
    balance_micros: int
    can_buy: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        code = self.code

        message = self.message

        balance_micros = self.balance_micros

        can_buy = self.can_buy

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "code": code,
                "message": message,
                "balanceMicros": balance_micros,
                "canBuy": can_buy,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SiteMakerPluginPlanRefusalType0Kind(d.pop("kind"))

        code = d.pop("code")

        message = d.pop("message")

        balance_micros = d.pop("balanceMicros")

        can_buy = d.pop("canBuy")

        site_maker_plugin_plan_refusal_type_0 = cls(
            kind=kind,
            code=code,
            message=message,
            balance_micros=balance_micros,
            can_buy=can_buy,
        )

        site_maker_plugin_plan_refusal_type_0.additional_properties = d
        return site_maker_plugin_plan_refusal_type_0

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
