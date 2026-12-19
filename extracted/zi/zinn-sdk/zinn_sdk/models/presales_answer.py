from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.presales_answer_plans_item import PresalesAnswerPlansItem


T = TypeVar("T", bound="PresalesAnswer")


@_attrs_define
class PresalesAnswer:
    """One answer. ⛔⛔ `grounded: false` is a SUCCESS, not a failure — see the operation's description. Render it as a route
    to a human; never as an error.

        Attributes:
            answer (str): The reply, in the language the visitor wrote in.
            grounded (bool): True when the answer came from the supplied articles and catalogue. False when the assistant
                said it could not answer from them — which is the honest outcome and the one this surface exists to make
                possible.
            citations (list[str]): Slugs of published articles the answer used, for `/kb/{slug}`, each as its current
                translated slug in the request `locale` (English when it has none). ⛔ Filtered to the ones actually supplied to
                the model, so a fabricated citation can never render as a link to a 404.
            plan_codes (list[str]): Catalogue plan codes the answer recommends or prices, filtered the same way. The site
                turns these into links to the page that sells them.
            plans (list[PresalesAnswerPlansItem]): The plans in `plan_codes`, in the same order, with the name a visitor
                sees. ⛔ A code is an internal identifier and is never shown; the answer text has already had every supplied code
                replaced by its name.
    """

    answer: str
    grounded: bool
    citations: list[str]
    plan_codes: list[str]
    plans: list[PresalesAnswerPlansItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        answer = self.answer

        grounded = self.grounded

        citations = self.citations

        plan_codes = self.plan_codes

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "answer": answer,
                "grounded": grounded,
                "citations": citations,
                "plan_codes": plan_codes,
                "plans": plans,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.presales_answer_plans_item import PresalesAnswerPlansItem  # noqa: PLC0415

        d = dict(src_dict)
        answer = d.pop("answer")

        grounded = d.pop("grounded")

        citations = cast(list[str], d.pop("citations"))

        plan_codes = cast(list[str], d.pop("plan_codes"))

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = PresalesAnswerPlansItem.from_dict(plans_item_data)

            plans.append(plans_item)

        presales_answer = cls(
            answer=answer,
            grounded=grounded,
            citations=citations,
            plan_codes=plan_codes,
            plans=plans,
        )

        presales_answer.additional_properties = d
        return presales_answer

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
