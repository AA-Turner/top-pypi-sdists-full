from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_ai_settings_digest_cadence import AgencyBoardAiSettingsDigestCadence
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardAiSettings")


@_attrs_define
class AgencyBoardAiSettings:
    """
    Attributes:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        auto_triage (bool): Triage a card when it lands in the intake column. Off by default.
        digest_cadence (AgencyBoardAiSettingsDigestCadence):
        auto_triage_applies (bool | Unset): Apply the triage suggestions, or only propose them. Separate from
            `auto_triage` because "tell me what you think" and "do it" are different appetites.
        digest_hour_utc (int | Unset):
        digest_next_at (datetime.datetime | None | Unset):
        digest_last_ok_at (datetime.datetime | None | Unset): When a digest last SUCCEEDED. Kept separate from
            `digest_next_at` deliberately: one column cannot serve both a cursor and a staleness alarm.
        preferred_provider (str | Unset):
        preferred_model (str | Unset): Blank means the cheapest model we can run, computed from the price table.
        entitled (bool | Unset): Whether this organisation's plan includes board AI at all, so a client can stop
            offering what the engine would refuse. `false` means every run on this board answers `200` with `skipped: true`
            and `skip_kind: not_entitled`; the customer needs a plan change, not a retry. ABSENT — never `null` and never
            `false` — when the caller did not scope the question to an organisation, so a client must block only on an
            explicit `false`: treating the missing case as "not entitled" tells a paying customer to upgrade while their
            settings are still loading. ⛔ It is a claim about ENTITLEMENT only. A run may still be refused for a reason this
            field cannot see — no credit, no provider key, an account not in good standing — so `true` is permission to
            OFFER the controls, never a promise the call will spend. ⛔⛔ AND SINCE 2026-09-08 `entitled: false` NO LONGER
            MEANS "no AI on this board" — read it together with `own_key`. An organisation without the entitlement may still
            run every function on ITS OWN provider key, because we spend nothing there; only the branch that spends OUR
            credits is refused. A client that blocks on `entitled === false` alone hides a working feature.
        own_key (bool | Unset): Whether this organisation holds a live BYO provider key. Present under exactly the same
            condition as `entitled` — both are omitted when the caller did not scope the question to an organisation — so a
            client blocks the panel only on `entitled === false && own_key === false`, and offers the controls otherwise. ⛔
            It is a PREDICTION, and deliberately weaker than the engine's own gate. The gate in `functions.run` reads the
            funding decision itself, so it can never wave a spend through; this field asks the cheaper question "is there a
            live credential" and can be wrong in both directions — a key for a different provider than the one requested
            still resolves to credits, and a key that exists may have been revoked upstream. Being wrong here costs a button
            that then refuses politely; being wrong in the gate would cost money, which is why only one of the two is
            allowed to be an inference. ⛔ NOT a claim the key WORKS. A dead key produces a `credential_problem` refusal
            naming the customer's own provider, which is the actionable answer.
    """

    board_id: UUID
    auto_triage: bool
    digest_cadence: AgencyBoardAiSettingsDigestCadence
    auto_triage_applies: bool | Unset = UNSET
    digest_hour_utc: int | Unset = UNSET
    digest_next_at: datetime.datetime | None | Unset = UNSET
    digest_last_ok_at: datetime.datetime | None | Unset = UNSET
    preferred_provider: str | Unset = UNSET
    preferred_model: str | Unset = UNSET
    entitled: bool | Unset = UNSET
    own_key: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        board_id = str(self.board_id)

        auto_triage = self.auto_triage

        digest_cadence = self.digest_cadence.value

        auto_triage_applies = self.auto_triage_applies

        digest_hour_utc = self.digest_hour_utc

        digest_next_at: None | str | Unset
        if isinstance(self.digest_next_at, Unset):
            digest_next_at = UNSET
        elif isinstance(self.digest_next_at, datetime.datetime):
            digest_next_at = self.digest_next_at.isoformat()
        else:
            digest_next_at = self.digest_next_at

        digest_last_ok_at: None | str | Unset
        if isinstance(self.digest_last_ok_at, Unset):
            digest_last_ok_at = UNSET
        elif isinstance(self.digest_last_ok_at, datetime.datetime):
            digest_last_ok_at = self.digest_last_ok_at.isoformat()
        else:
            digest_last_ok_at = self.digest_last_ok_at

        preferred_provider = self.preferred_provider

        preferred_model = self.preferred_model

        entitled = self.entitled

        own_key = self.own_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "board_id": board_id,
                "auto_triage": auto_triage,
                "digest_cadence": digest_cadence,
            }
        )
        if auto_triage_applies is not UNSET:
            field_dict["auto_triage_applies"] = auto_triage_applies
        if digest_hour_utc is not UNSET:
            field_dict["digest_hour_utc"] = digest_hour_utc
        if digest_next_at is not UNSET:
            field_dict["digest_next_at"] = digest_next_at
        if digest_last_ok_at is not UNSET:
            field_dict["digest_last_ok_at"] = digest_last_ok_at
        if preferred_provider is not UNSET:
            field_dict["preferred_provider"] = preferred_provider
        if preferred_model is not UNSET:
            field_dict["preferred_model"] = preferred_model
        if entitled is not UNSET:
            field_dict["entitled"] = entitled
        if own_key is not UNSET:
            field_dict["own_key"] = own_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        board_id = UUID(d.pop("board_id"))

        auto_triage = d.pop("auto_triage")

        digest_cadence = AgencyBoardAiSettingsDigestCadence(d.pop("digest_cadence"))

        auto_triage_applies = d.pop("auto_triage_applies", UNSET)

        digest_hour_utc = d.pop("digest_hour_utc", UNSET)

        def _parse_digest_next_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                digest_next_at_type_0 = datetime.datetime.fromisoformat(data)

                return digest_next_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        digest_next_at = _parse_digest_next_at(d.pop("digest_next_at", UNSET))

        def _parse_digest_last_ok_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                digest_last_ok_at_type_0 = datetime.datetime.fromisoformat(data)

                return digest_last_ok_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        digest_last_ok_at = _parse_digest_last_ok_at(d.pop("digest_last_ok_at", UNSET))

        preferred_provider = d.pop("preferred_provider", UNSET)

        preferred_model = d.pop("preferred_model", UNSET)

        entitled = d.pop("entitled", UNSET)

        own_key = d.pop("own_key", UNSET)

        agency_board_ai_settings = cls(
            board_id=board_id,
            auto_triage=auto_triage,
            digest_cadence=digest_cadence,
            auto_triage_applies=auto_triage_applies,
            digest_hour_utc=digest_hour_utc,
            digest_next_at=digest_next_at,
            digest_last_ok_at=digest_last_ok_at,
            preferred_provider=preferred_provider,
            preferred_model=preferred_model,
            entitled=entitled,
            own_key=own_key,
        )

        agency_board_ai_settings.additional_properties = d
        return agency_board_ai_settings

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
