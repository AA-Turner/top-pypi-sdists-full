from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_ai_run_funding import AgencyBoardAiRunFunding
from ..models.agency_board_ai_run_skip_kind import AgencyBoardAiRunSkipKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_ai_run_payload import AgencyBoardAiRunPayload
    from ..models.agency_board_ai_run_skip_params import AgencyBoardAiRunSkipParams
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="AgencyBoardAiRun")


@_attrs_define
class AgencyBoardAiRun:
    """
    Attributes:
        function (str):
        text (str): The output, or the reason it was skipped.
        skipped (bool): **Read this.** True means nothing ran and nothing was charged. A caller that treats `200` as "it
            worked" records a success for a call that did nothing.
        payload (AgencyBoardAiRunPayload | Unset): Structured result — labels, sub-tasks, candidate duplicates.
        model (None | str | Unset): The model that served it. Null on a skip, because none was chosen.
        provider (None | str | Unset):
        funding (AgencyBoardAiRunFunding | Unset): Who paid. `byo` is the customer's own provider key; `credits` and
            `included` are Zinn®'s. All three are recorded on the same meter.
        usage_id (None | Unset | UUID): The meter row, so board history and AI spend join up. Null on a skip.
        skip_reason (None | str | Unset): Machine-readable cause, e.g. `AI_BUDGET_EXHAUSTED`,
            `PLAN_CREDITS_AI_HOSTING_ONLY` (only AI Hosting plan-included credit is left, and it pays for AI Hosting only),
            `AI_NOT_IN_GOOD_STANDING`, `not_enough_discussion`, `nothing_blocked`.
        skip_kind (AgencyBoardAiRunSkipKind | Unset): The CLASS of the skip, beside its code. `nothing_to_do` is the
            product working (a healthy board has nothing blocked; a thread is too short to summarise) and is good news, not
            a fault. `not_in_good_standing` and `not_entitled` are the customer's to act on. `unavailable` is ours. A client
            paints the tone from this field, never by matching `skip_reason`, whose vocabulary is open. Null when the call
            ran.
        skip_params (AgencyBoardAiRunSkipParams | Unset): The values the refusal sentence quotes (`count`, `column`),
            sent structurally so a client can render that sentence in the customer's own language rather than the engine's
            English. ABSENT — never `{}` — when this engine did not author the sentence: `ai_budget` and `ai_unresolved`
            carry the meter's and the resolver's own text over an open code vocabulary, and a client must fall back to
            `text` for those rather than substitute a vaguer translated line that drops the only words telling the customer
            what to do.
        failure (VendorFailure | Unset): One vendor failure, in the shape every AI surface renders. ⚖️ `CLAUDE.md` §57,
            owner ruling 2026-09-03: when an AI call fails, tell the customer whether the **provider** is down or whether
            **their own** account with that provider needs attention, and link that provider's own status board in a new
            tab.

            ⛔⛔ The vendor is named only when the CUSTOMER chose it — an AI provider they may hold the key for, their Stripe,
            their Xero, their own mail server. The suppliers *we* chose (hosting, compute, CDN, network) are never named:
            the customer bought hosting and never picked them, so naming one leaks our supply chain, teaches them a vendor
            to blame, and gives them nothing they can act on. The registry behind this is default-deny, so an unregistered
            vendor is silent rather than exposed.
        cached (bool | Unset): Served from the previous identical run rather than the model.
        created_card_ids (list[UUID] | Unset):
        run_id (None | Unset | UUID):
    """

    function: str
    text: str
    skipped: bool
    payload: AgencyBoardAiRunPayload | Unset = UNSET
    model: None | str | Unset = UNSET
    provider: None | str | Unset = UNSET
    funding: AgencyBoardAiRunFunding | Unset = UNSET
    usage_id: None | Unset | UUID = UNSET
    skip_reason: None | str | Unset = UNSET
    skip_kind: AgencyBoardAiRunSkipKind | Unset = UNSET
    skip_params: AgencyBoardAiRunSkipParams | Unset = UNSET
    failure: VendorFailure | Unset = UNSET
    cached: bool | Unset = UNSET
    created_card_ids: list[UUID] | Unset = UNSET
    run_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        function = self.function

        text = self.text

        skipped = self.skipped

        payload: dict[str, Any] | Unset = UNSET
        if not isinstance(self.payload, Unset):
            payload = self.payload.to_dict()

        model: None | str | Unset
        if isinstance(self.model, Unset):
            model = UNSET
        else:
            model = self.model

        provider: None | str | Unset
        if isinstance(self.provider, Unset):
            provider = UNSET
        else:
            provider = self.provider

        funding: str | Unset = UNSET
        if not isinstance(self.funding, Unset):
            funding = self.funding.value

        usage_id: None | str | Unset
        if isinstance(self.usage_id, Unset):
            usage_id = UNSET
        elif isinstance(self.usage_id, UUID):
            usage_id = str(self.usage_id)
        else:
            usage_id = self.usage_id

        skip_reason: None | str | Unset
        if isinstance(self.skip_reason, Unset):
            skip_reason = UNSET
        else:
            skip_reason = self.skip_reason

        skip_kind: str | Unset = UNSET
        if not isinstance(self.skip_kind, Unset):
            skip_kind = self.skip_kind.value

        skip_params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.skip_params, Unset):
            skip_params = self.skip_params.to_dict()

        failure: dict[str, Any] | Unset = UNSET
        if not isinstance(self.failure, Unset):
            failure = self.failure.to_dict()

        cached = self.cached

        created_card_ids: list[str] | Unset = UNSET
        if not isinstance(self.created_card_ids, Unset):
            created_card_ids = []
            for created_card_ids_item_data in self.created_card_ids:
                created_card_ids_item = str(created_card_ids_item_data)
                created_card_ids.append(created_card_ids_item)

        run_id: None | str | Unset
        if isinstance(self.run_id, Unset):
            run_id = UNSET
        elif isinstance(self.run_id, UUID):
            run_id = str(self.run_id)
        else:
            run_id = self.run_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "function": function,
                "text": text,
                "skipped": skipped,
            }
        )
        if payload is not UNSET:
            field_dict["payload"] = payload
        if model is not UNSET:
            field_dict["model"] = model
        if provider is not UNSET:
            field_dict["provider"] = provider
        if funding is not UNSET:
            field_dict["funding"] = funding
        if usage_id is not UNSET:
            field_dict["usage_id"] = usage_id
        if skip_reason is not UNSET:
            field_dict["skip_reason"] = skip_reason
        if skip_kind is not UNSET:
            field_dict["skip_kind"] = skip_kind
        if skip_params is not UNSET:
            field_dict["skip_params"] = skip_params
        if failure is not UNSET:
            field_dict["failure"] = failure
        if cached is not UNSET:
            field_dict["cached"] = cached
        if created_card_ids is not UNSET:
            field_dict["created_card_ids"] = created_card_ids
        if run_id is not UNSET:
            field_dict["run_id"] = run_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_ai_run_payload import AgencyBoardAiRunPayload  # noqa: PLC0415
        from ..models.agency_board_ai_run_skip_params import AgencyBoardAiRunSkipParams  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        function = d.pop("function")

        text = d.pop("text")

        skipped = d.pop("skipped")

        _payload = d.pop("payload", UNSET)
        payload: AgencyBoardAiRunPayload | Unset
        if isinstance(_payload, Unset):
            payload = UNSET
        else:
            payload = AgencyBoardAiRunPayload.from_dict(_payload)

        def _parse_model(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        model = _parse_model(d.pop("model", UNSET))

        def _parse_provider(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        provider = _parse_provider(d.pop("provider", UNSET))

        _funding = d.pop("funding", UNSET)
        funding: AgencyBoardAiRunFunding | Unset
        if isinstance(_funding, Unset):
            funding = UNSET
        else:
            funding = AgencyBoardAiRunFunding(_funding)

        def _parse_usage_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                usage_id_type_1 = UUID(data)

                return usage_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        usage_id = _parse_usage_id(d.pop("usage_id", UNSET))

        def _parse_skip_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        skip_reason = _parse_skip_reason(d.pop("skip_reason", UNSET))

        _skip_kind = d.pop("skip_kind", UNSET)
        skip_kind: AgencyBoardAiRunSkipKind | Unset
        if isinstance(_skip_kind, Unset):
            skip_kind = UNSET
        else:
            skip_kind = AgencyBoardAiRunSkipKind(_skip_kind)

        _skip_params = d.pop("skip_params", UNSET)
        skip_params: AgencyBoardAiRunSkipParams | Unset
        if isinstance(_skip_params, Unset):
            skip_params = UNSET
        else:
            skip_params = AgencyBoardAiRunSkipParams.from_dict(_skip_params)

        _failure = d.pop("failure", UNSET)
        failure: VendorFailure | Unset
        if isinstance(_failure, Unset):
            failure = UNSET
        else:
            failure = VendorFailure.from_dict(_failure)

        cached = d.pop("cached", UNSET)

        _created_card_ids = d.pop("created_card_ids", UNSET)
        created_card_ids: list[UUID] | Unset = UNSET
        if _created_card_ids is not UNSET:
            created_card_ids = []
            for created_card_ids_item_data in _created_card_ids:
                created_card_ids_item = UUID(created_card_ids_item_data)

                created_card_ids.append(created_card_ids_item)

        def _parse_run_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                run_id_type_1 = UUID(data)

                return run_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        run_id = _parse_run_id(d.pop("run_id", UNSET))

        agency_board_ai_run = cls(
            function=function,
            text=text,
            skipped=skipped,
            payload=payload,
            model=model,
            provider=provider,
            funding=funding,
            usage_id=usage_id,
            skip_reason=skip_reason,
            skip_kind=skip_kind,
            skip_params=skip_params,
            failure=failure,
            cached=cached,
            created_card_ids=created_card_ids,
            run_id=run_id,
        )

        agency_board_ai_run.additional_properties = d
        return agency_board_ai_run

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
