from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_credit_history_line import AiCreditHistoryLine
    from ..models.ai_credit_pack import AiCreditPack
    from ..models.ai_credit_settings import AiCreditSettings
    from ..models.ai_credit_spend import AiCreditSpend
    from ..models.ai_credit_state import AiCreditState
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
    """

    state: AiCreditState
    packs: list[AiCreditPack]
    settings: AiCreditSettings
    history: list[AiCreditHistoryLine]
    funding_routes: list[AiProviderFunding]
    spends: list[AiCreditSpend]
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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_credit_history_line import AiCreditHistoryLine  # noqa: PLC0415
        from ..models.ai_credit_pack import AiCreditPack  # noqa: PLC0415
        from ..models.ai_credit_settings import AiCreditSettings  # noqa: PLC0415
        from ..models.ai_credit_spend import AiCreditSpend  # noqa: PLC0415
        from ..models.ai_credit_state import AiCreditState  # noqa: PLC0415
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

        ai_credit_overview = cls(
            state=state,
            packs=packs,
            settings=settings,
            history=history,
            funding_routes=funding_routes,
            spends=spends,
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
