from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="PluginAiCompleteResultResultsItem")


@_attrs_define
class PluginAiCompleteResultResultsItem:
    """
    Attributes:
        id (str):
        ok (bool):
        text (str | Unset):
        data (Any | Unset): The structured answer when a `schema` was sent.
        model (str | Unset):
        input_tokens (int | Unset):
        output_tokens (int | Unset):
        charged_micros (int | Unset):
        failure (VendorFailure | Unset): One vendor failure, in the shape every AI surface renders. ⚖️ `CLAUDE.md` §57,
            owner ruling 2026-09-03: when an AI call fails, tell the customer whether the **provider** is down or whether
            **their own** account with that provider needs attention, and link that provider's own status board in a new
            tab.

            ⛔⛔ The vendor is named only when the CUSTOMER chose it — an AI provider they may hold the key for, their Stripe,
            their Xero, their own mail server. The suppliers *we* chose (hosting, compute, CDN, network) are never named:
            the customer bought hosting and never picked them, so naming one leaks our supply chain, teaches them a vendor
            to blame, and gives them nothing they can act on. The registry behind this is default-deny, so an unregistered
            vendor is silent rather than exposed.
    """

    id: str
    ok: bool
    text: str | Unset = UNSET
    data: Any | Unset = UNSET
    model: str | Unset = UNSET
    input_tokens: int | Unset = UNSET
    output_tokens: int | Unset = UNSET
    charged_micros: int | Unset = UNSET
    failure: VendorFailure | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        ok = self.ok

        text = self.text

        data = self.data

        model = self.model

        input_tokens = self.input_tokens

        output_tokens = self.output_tokens

        charged_micros = self.charged_micros

        failure: dict[str, Any] | Unset = UNSET
        if not isinstance(self.failure, Unset):
            failure = self.failure.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "ok": ok,
            }
        )
        if text is not UNSET:
            field_dict["text"] = text
        if data is not UNSET:
            field_dict["data"] = data
        if model is not UNSET:
            field_dict["model"] = model
        if input_tokens is not UNSET:
            field_dict["input_tokens"] = input_tokens
        if output_tokens is not UNSET:
            field_dict["output_tokens"] = output_tokens
        if charged_micros is not UNSET:
            field_dict["charged_micros"] = charged_micros
        if failure is not UNSET:
            field_dict["failure"] = failure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        ok = d.pop("ok")

        text = d.pop("text", UNSET)

        data = d.pop("data", UNSET)

        model = d.pop("model", UNSET)

        input_tokens = d.pop("input_tokens", UNSET)

        output_tokens = d.pop("output_tokens", UNSET)

        charged_micros = d.pop("charged_micros", UNSET)

        _failure = d.pop("failure", UNSET)
        failure: VendorFailure | Unset
        if isinstance(_failure, Unset):
            failure = UNSET
        else:
            failure = VendorFailure.from_dict(_failure)

        plugin_ai_complete_result_results_item = cls(
            id=id,
            ok=ok,
            text=text,
            data=data,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            charged_micros=charged_micros,
            failure=failure,
        )

        plugin_ai_complete_result_results_item.additional_properties = d
        return plugin_ai_complete_result_results_item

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
