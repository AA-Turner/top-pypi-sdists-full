from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.extra_seo_price import ExtraSeoPrice


T = TypeVar("T", bound="ExtraSeoTerms")


@_attrs_define
class ExtraSeoTerms:
    """⚖️ D19 (2026-09-25): V1's SEO pricing rules. Three or more SEO tools held (V2-only SEO SKUs count) take **20%** off
    every one of them; paying twelve months at once takes **16.67%** off the remainder, half-up to the minor unit. The
    bundle is a holding: it is added at the third tool and removed from renewals when a cancellation takes the
    organisation below three. Figures are in `currency`, converted live from USD.

        Attributes:
            tool (str): The SEO tool this row belongs to; a pack shares its tool's key. Example: rank.
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            yearly_offered (bool):
            monthly (ExtraSeoPrice):
            yearly (ExtraSeoPrice | None):
            tools_held (int): How many distinct SEO tools the organisation pays for today.
            bundle_applies (bool): Whether buying this row now takes the organisation to three or more tools.
            bundle_min_tools (int):  Example: 3.
            bundle_bps (int): The bundle saving in basis points. Example: 2000.
            annual_bps (int): The yearly saving in basis points. Example: 1667.
    """

    tool: str
    currency: str
    yearly_offered: bool
    monthly: ExtraSeoPrice
    yearly: ExtraSeoPrice | None
    tools_held: int
    bundle_applies: bool
    bundle_min_tools: int
    bundle_bps: int
    annual_bps: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.extra_seo_price import ExtraSeoPrice  # noqa: PLC0415

        tool = self.tool

        currency = self.currency

        yearly_offered = self.yearly_offered

        monthly = self.monthly.to_dict()

        yearly: dict[str, Any] | None
        if isinstance(self.yearly, ExtraSeoPrice):
            yearly = self.yearly.to_dict()
        else:
            yearly = self.yearly

        tools_held = self.tools_held

        bundle_applies = self.bundle_applies

        bundle_min_tools = self.bundle_min_tools

        bundle_bps = self.bundle_bps

        annual_bps = self.annual_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tool": tool,
                "currency": currency,
                "yearly_offered": yearly_offered,
                "monthly": monthly,
                "yearly": yearly,
                "tools_held": tools_held,
                "bundle_applies": bundle_applies,
                "bundle_min_tools": bundle_min_tools,
                "bundle_bps": bundle_bps,
                "annual_bps": annual_bps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.extra_seo_price import ExtraSeoPrice  # noqa: PLC0415

        d = dict(src_dict)
        tool = d.pop("tool")

        currency = d.pop("currency")

        yearly_offered = d.pop("yearly_offered")

        monthly = ExtraSeoPrice.from_dict(d.pop("monthly"))

        def _parse_yearly(data: object) -> ExtraSeoPrice | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                yearly_type_0 = ExtraSeoPrice.from_dict(data)

                return yearly_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExtraSeoPrice | None, data)

        yearly = _parse_yearly(d.pop("yearly"))

        tools_held = d.pop("tools_held")

        bundle_applies = d.pop("bundle_applies")

        bundle_min_tools = d.pop("bundle_min_tools")

        bundle_bps = d.pop("bundle_bps")

        annual_bps = d.pop("annual_bps")

        extra_seo_terms = cls(
            tool=tool,
            currency=currency,
            yearly_offered=yearly_offered,
            monthly=monthly,
            yearly=yearly,
            tools_held=tools_held,
            bundle_applies=bundle_applies,
            bundle_min_tools=bundle_min_tools,
            bundle_bps=bundle_bps,
            annual_bps=annual_bps,
        )

        extra_seo_terms.additional_properties = d
        return extra_seo_terms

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
