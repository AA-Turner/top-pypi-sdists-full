from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_funding import AiFunding

T = TypeVar("T", bound="AiUsageLine")


@_attrs_define
class AiUsageLine:
    """One (surface, funding) pair's metered usage over the window.

    Attributes:
        surface (str): Which product consumed it — `assistant`, `webmaster`, `staff_agent`, `triage`.
        funding (AiFunding): Who paid for one AI call (D4). ⛔ A **field on the one meter**, never a second subsystem:
            BYO, credits and the included allowance differ only in this value.
        calls (int):
        input_tokens (int):
        output_tokens (int):
        charged_micros (int): What we charged, in **micros** of `credit_currency` (1 minor unit = 10,000 micros; 1 USD =
            1,000,000). Always `0` for `byo` and `included`, and stored as an explicit zero rather than null so "we charged
            nothing" and "we do not know" stay different answers. Micros rather than minor units because one call costs a
            fraction of one cent and rounding each to a penny over-bills by orders of magnitude.
    """

    surface: str
    funding: AiFunding
    calls: int
    input_tokens: int
    output_tokens: int
    charged_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        surface = self.surface

        funding = self.funding.value

        calls = self.calls

        input_tokens = self.input_tokens

        output_tokens = self.output_tokens

        charged_micros = self.charged_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "surface": surface,
                "funding": funding,
                "calls": calls,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "charged_micros": charged_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        surface = d.pop("surface")

        funding = AiFunding(d.pop("funding"))

        calls = d.pop("calls")

        input_tokens = d.pop("input_tokens")

        output_tokens = d.pop("output_tokens")

        charged_micros = d.pop("charged_micros")

        ai_usage_line = cls(
            surface=surface,
            funding=funding,
            calls=calls,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            charged_micros=charged_micros,
        )

        ai_usage_line.additional_properties = d
        return ai_usage_line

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
