from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_maker_plugin_plan_refusal_type_0_kind import SiteMakerPluginPlanRefusalType0Kind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0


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
            sentence (None | SiteMakerSentenceType0 | Unset): The catalogue form of the English sentence beside it: a
                `refusal.*` `key` plus its `params`, so a screen can write it in the reader's language. Null when there is no
                sentence or the platform did not write it; show the text as given then.
    """

    kind: SiteMakerPluginPlanRefusalType0Kind
    code: str
    message: str
    balance_micros: int
    can_buy: bool
    sentence: None | SiteMakerSentenceType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0  # noqa: PLC0415

        kind = self.kind.value

        code = self.code

        message = self.message

        balance_micros = self.balance_micros

        can_buy = self.can_buy

        sentence: dict[str, Any] | None | Unset
        if isinstance(self.sentence, Unset):
            sentence = UNSET
        elif isinstance(self.sentence, SiteMakerSentenceType0):
            sentence = self.sentence.to_dict()
        else:
            sentence = self.sentence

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
        if sentence is not UNSET:
            field_dict["sentence"] = sentence

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0  # noqa: PLC0415

        d = dict(src_dict)
        kind = SiteMakerPluginPlanRefusalType0Kind(d.pop("kind"))

        code = d.pop("code")

        message = d.pop("message")

        balance_micros = d.pop("balanceMicros")

        can_buy = d.pop("canBuy")

        def _parse_sentence(data: object) -> None | SiteMakerSentenceType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_site_maker_sentence_type_0 = SiteMakerSentenceType0.from_dict(data)

                return componentsschemas_site_maker_sentence_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteMakerSentenceType0 | Unset, data)

        sentence = _parse_sentence(d.pop("sentence", UNSET))

        site_maker_plugin_plan_refusal_type_0 = cls(
            kind=kind,
            code=code,
            message=message,
            balance_micros=balance_micros,
            can_buy=can_buy,
            sentence=sentence,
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
