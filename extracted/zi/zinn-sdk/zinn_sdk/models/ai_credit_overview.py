from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_credit_history_line import AiCreditHistoryLine
    from ..models.ai_credit_pack import AiCreditPack
    from ..models.ai_credit_settings import AiCreditSettings
    from ..models.ai_credit_spend import AiCreditSpend
    from ..models.ai_credit_state import AiCreditState
    from ..models.ai_own_key_plan import AiOwnKeyPlan
    from ..models.ai_provider_funding import AiProviderFunding


T = TypeVar("T", bound="AiCreditOverview")


@_attrs_define
class AiCreditOverview:
    """
    Attributes:
        state (AiCreditState):
        packs (list[AiCreditPack]):
        settings (AiCreditSettings): The customer's standing instruction about topping up, and what has become of it.

            Owner, 2026-08-24, reading `/ai` on production: *"The auto top section doesnt allow you to select when my
            balance reaches x (min should be $5) recharge with x amount. Its just a toggle with no settings."* Two of the
            fields he asked for already existed here and the screen never sent them, which is why it looked like a bare
            toggle while the model looked finished.
        history (list[AiCreditHistoryLine]): The 25 most recent movements, newest first.
        funding_routes (list[AiProviderFunding]): Who pays for the next call, per provider. Read on the SAME request as
            the balance, so a screen cannot render a funding claim from one moment beside a balance from another.
        spends (list[AiCreditSpend]): Everything this credit buys — the metered surfaces derived from the engine's own
            meter, the credit-only spends that write no usage row, and the fixed-price AI products.
        own_key_plan (AiOwnKeyPlan | Unset): The own-AI-key fee for this account (ANS-240, owner answers A099 + A240):
            one plan per account, USD 10 a month or USD 100 a year, covering every AI feature run on the customer's own key.
            While `in_force` is false nobody's own key is refused. An account on its 30 days' notice carries
            `required_from`; once `own_key_allowed` is false, a call the own key would pay for pauses with `422
            AI_OWN_KEY_PLAN` and nothing is charged.
    """

    state: AiCreditState
    packs: list[AiCreditPack]
    settings: AiCreditSettings
    history: list[AiCreditHistoryLine]
    funding_routes: list[AiProviderFunding]
    spends: list[AiCreditSpend]
    own_key_plan: AiOwnKeyPlan | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.to_dict()

        packs = []
        for packs_item_data in self.packs:
            packs_item = packs_item_data.to_dict()
            packs.append(packs_item)

        settings = self.settings.to_dict()

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        funding_routes = []
        for funding_routes_item_data in self.funding_routes:
            funding_routes_item = funding_routes_item_data.to_dict()
            funding_routes.append(funding_routes_item)

        spends = []
        for spends_item_data in self.spends:
            spends_item = spends_item_data.to_dict()
            spends.append(spends_item)

        own_key_plan: dict[str, Any] | Unset = UNSET
        if not isinstance(self.own_key_plan, Unset):
            own_key_plan = self.own_key_plan.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "packs": packs,
                "settings": settings,
                "history": history,
                "funding_routes": funding_routes,
                "spends": spends,
            }
        )
        if own_key_plan is not UNSET:
            field_dict["own_key_plan"] = own_key_plan

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_credit_history_line import AiCreditHistoryLine  # noqa: PLC0415
        from ..models.ai_credit_pack import AiCreditPack  # noqa: PLC0415
        from ..models.ai_credit_settings import AiCreditSettings  # noqa: PLC0415
        from ..models.ai_credit_spend import AiCreditSpend  # noqa: PLC0415
        from ..models.ai_credit_state import AiCreditState  # noqa: PLC0415
        from ..models.ai_own_key_plan import AiOwnKeyPlan  # noqa: PLC0415
        from ..models.ai_provider_funding import AiProviderFunding  # noqa: PLC0415

        d = dict(src_dict)
        state = AiCreditState.from_dict(d.pop("state"))

        packs = []
        _packs = d.pop("packs")
        for packs_item_data in _packs:
            packs_item = AiCreditPack.from_dict(packs_item_data)

            packs.append(packs_item)

        settings = AiCreditSettings.from_dict(d.pop("settings"))

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = AiCreditHistoryLine.from_dict(history_item_data)

            history.append(history_item)

        funding_routes = []
        _funding_routes = d.pop("funding_routes")
        for funding_routes_item_data in _funding_routes:
            funding_routes_item = AiProviderFunding.from_dict(funding_routes_item_data)

            funding_routes.append(funding_routes_item)

        spends = []
        _spends = d.pop("spends")
        for spends_item_data in _spends:
            spends_item = AiCreditSpend.from_dict(spends_item_data)

            spends.append(spends_item)

        _own_key_plan = d.pop("own_key_plan", UNSET)
        own_key_plan: AiOwnKeyPlan | Unset
        if isinstance(_own_key_plan, Unset):
            own_key_plan = UNSET
        else:
            own_key_plan = AiOwnKeyPlan.from_dict(_own_key_plan)

        ai_credit_overview = cls(
            state=state,
            packs=packs,
            settings=settings,
            history=history,
            funding_routes=funding_routes,
            spends=spends,
            own_key_plan=own_key_plan,
        )

        ai_credit_overview.additional_properties = d
        return ai_credit_overview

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
