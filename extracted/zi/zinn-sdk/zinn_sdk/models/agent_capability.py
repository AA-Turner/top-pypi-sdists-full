from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agent_capability_canary_scope import AgentCapabilityCanaryScope
from ..models.agent_capability_reversibility import AgentCapabilityReversibility
from ..models.agent_capability_rung import AgentCapabilityRung
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agent_sentence import AgentSentence


T = TypeVar("T", bound="AgentCapability")


@_attrs_define
class AgentCapability:
    """One action's earned authority (docs/133 D3). ⛔ Authority is per ACTION, never for the agent as a whole — "the agent
    is trusted" is not a state that exists.

        Attributes:
            action (str):
            title (str):
            rung (AgentCapabilityRung): 1 propose · 2 canary · 3 fleet.
            rung_label (str):
            blockers_for_canary (list[str]): What must happen before rung 2. Empty means rung 2 is available now.
            blockers_for_fleet (list[str]):
            summary (str | Unset):
            reversibility (AgentCapabilityReversibility | Unset): How the world is put back. `manual` means a person must,
                so such an action can **never** reach rung 3 however much confidence accumulates. A property of the action, not
                of the row — no operator can tick it away.
            canary_scope (AgentCapabilityCanaryScope | Unset):
            canary_target (str | Unset): The ONE thing rung 2 may practise on. ⛔ Blank matches NOTHING — an empty target
                meaning "everything" would make rung 2 a wider grant than rung 3.
            canary_target_label (str | Unset): The canary's hostname when `canary_target` is a site we hold, else blank. The
                id stays in `canary_target`; this is what a person reads (W39-U, 2026-09-05).
            golden_signal (str | Unset):
            revert_verified_at (datetime.datetime | None | Unset): Stamped when a real revert RAN, by the code that ran it —
                never by an admin form. A checkbox records an intention; rung 2 needs an event.
            rehearsal_at (datetime.datetime | None | Unset):
            rehearsal_note (str | Unset):
            changed_by (str | Unset):
            blocker_parts_for_canary (list[AgentSentence] | Unset): `blockers_for_canary` item for item, each with the code
                it was written from, so a console renders it in the reader's language and falls back to `text`.
            blocker_parts_for_fleet (list[AgentSentence] | Unset): `blockers_for_fleet` item for item, coded like
                `blocker_parts_for_canary`.
    """

    action: str
    title: str
    rung: AgentCapabilityRung
    rung_label: str
    blockers_for_canary: list[str]
    blockers_for_fleet: list[str]
    summary: str | Unset = UNSET
    reversibility: AgentCapabilityReversibility | Unset = UNSET
    canary_scope: AgentCapabilityCanaryScope | Unset = UNSET
    canary_target: str | Unset = UNSET
    canary_target_label: str | Unset = UNSET
    golden_signal: str | Unset = UNSET
    revert_verified_at: datetime.datetime | None | Unset = UNSET
    rehearsal_at: datetime.datetime | None | Unset = UNSET
    rehearsal_note: str | Unset = UNSET
    changed_by: str | Unset = UNSET
    blocker_parts_for_canary: list[AgentSentence] | Unset = UNSET
    blocker_parts_for_fleet: list[AgentSentence] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action

        title = self.title

        rung = self.rung.value

        rung_label = self.rung_label

        blockers_for_canary = self.blockers_for_canary

        blockers_for_fleet = self.blockers_for_fleet

        summary = self.summary

        reversibility: str | Unset = UNSET
        if not isinstance(self.reversibility, Unset):
            reversibility = self.reversibility.value

        canary_scope: str | Unset = UNSET
        if not isinstance(self.canary_scope, Unset):
            canary_scope = self.canary_scope.value

        canary_target = self.canary_target

        canary_target_label = self.canary_target_label

        golden_signal = self.golden_signal

        revert_verified_at: None | str | Unset
        if isinstance(self.revert_verified_at, Unset):
            revert_verified_at = UNSET
        elif isinstance(self.revert_verified_at, datetime.datetime):
            revert_verified_at = self.revert_verified_at.isoformat()
        else:
            revert_verified_at = self.revert_verified_at

        rehearsal_at: None | str | Unset
        if isinstance(self.rehearsal_at, Unset):
            rehearsal_at = UNSET
        elif isinstance(self.rehearsal_at, datetime.datetime):
            rehearsal_at = self.rehearsal_at.isoformat()
        else:
            rehearsal_at = self.rehearsal_at

        rehearsal_note = self.rehearsal_note

        changed_by = self.changed_by

        blocker_parts_for_canary: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.blocker_parts_for_canary, Unset):
            blocker_parts_for_canary = []
            for blocker_parts_for_canary_item_data in self.blocker_parts_for_canary:
                blocker_parts_for_canary_item = blocker_parts_for_canary_item_data.to_dict()
                blocker_parts_for_canary.append(blocker_parts_for_canary_item)

        blocker_parts_for_fleet: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.blocker_parts_for_fleet, Unset):
            blocker_parts_for_fleet = []
            for blocker_parts_for_fleet_item_data in self.blocker_parts_for_fleet:
                blocker_parts_for_fleet_item = blocker_parts_for_fleet_item_data.to_dict()
                blocker_parts_for_fleet.append(blocker_parts_for_fleet_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "title": title,
                "rung": rung,
                "rung_label": rung_label,
                "blockers_for_canary": blockers_for_canary,
                "blockers_for_fleet": blockers_for_fleet,
            }
        )
        if summary is not UNSET:
            field_dict["summary"] = summary
        if reversibility is not UNSET:
            field_dict["reversibility"] = reversibility
        if canary_scope is not UNSET:
            field_dict["canary_scope"] = canary_scope
        if canary_target is not UNSET:
            field_dict["canary_target"] = canary_target
        if canary_target_label is not UNSET:
            field_dict["canary_target_label"] = canary_target_label
        if golden_signal is not UNSET:
            field_dict["golden_signal"] = golden_signal
        if revert_verified_at is not UNSET:
            field_dict["revert_verified_at"] = revert_verified_at
        if rehearsal_at is not UNSET:
            field_dict["rehearsal_at"] = rehearsal_at
        if rehearsal_note is not UNSET:
            field_dict["rehearsal_note"] = rehearsal_note
        if changed_by is not UNSET:
            field_dict["changed_by"] = changed_by
        if blocker_parts_for_canary is not UNSET:
            field_dict["blocker_parts_for_canary"] = blocker_parts_for_canary
        if blocker_parts_for_fleet is not UNSET:
            field_dict["blocker_parts_for_fleet"] = blocker_parts_for_fleet

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_sentence import AgentSentence  # noqa: PLC0415

        d = dict(src_dict)
        action = d.pop("action")

        title = d.pop("title")

        rung = AgentCapabilityRung(d.pop("rung"))

        rung_label = d.pop("rung_label")

        blockers_for_canary = cast(list[str], d.pop("blockers_for_canary"))

        blockers_for_fleet = cast(list[str], d.pop("blockers_for_fleet"))

        summary = d.pop("summary", UNSET)

        _reversibility = d.pop("reversibility", UNSET)
        reversibility: AgentCapabilityReversibility | Unset
        if isinstance(_reversibility, Unset):
            reversibility = UNSET
        else:
            reversibility = AgentCapabilityReversibility(_reversibility)

        _canary_scope = d.pop("canary_scope", UNSET)
        canary_scope: AgentCapabilityCanaryScope | Unset
        if isinstance(_canary_scope, Unset):
            canary_scope = UNSET
        else:
            canary_scope = AgentCapabilityCanaryScope(_canary_scope)

        canary_target = d.pop("canary_target", UNSET)

        canary_target_label = d.pop("canary_target_label", UNSET)

        golden_signal = d.pop("golden_signal", UNSET)

        def _parse_revert_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revert_verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return revert_verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        revert_verified_at = _parse_revert_verified_at(d.pop("revert_verified_at", UNSET))

        def _parse_rehearsal_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rehearsal_at_type_0 = datetime.datetime.fromisoformat(data)

                return rehearsal_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        rehearsal_at = _parse_rehearsal_at(d.pop("rehearsal_at", UNSET))

        rehearsal_note = d.pop("rehearsal_note", UNSET)

        changed_by = d.pop("changed_by", UNSET)

        _blocker_parts_for_canary = d.pop("blocker_parts_for_canary", UNSET)
        blocker_parts_for_canary: list[AgentSentence] | Unset = UNSET
        if _blocker_parts_for_canary is not UNSET:
            blocker_parts_for_canary = []
            for blocker_parts_for_canary_item_data in _blocker_parts_for_canary:
                blocker_parts_for_canary_item = AgentSentence.from_dict(blocker_parts_for_canary_item_data)

                blocker_parts_for_canary.append(blocker_parts_for_canary_item)

        _blocker_parts_for_fleet = d.pop("blocker_parts_for_fleet", UNSET)
        blocker_parts_for_fleet: list[AgentSentence] | Unset = UNSET
        if _blocker_parts_for_fleet is not UNSET:
            blocker_parts_for_fleet = []
            for blocker_parts_for_fleet_item_data in _blocker_parts_for_fleet:
                blocker_parts_for_fleet_item = AgentSentence.from_dict(blocker_parts_for_fleet_item_data)

                blocker_parts_for_fleet.append(blocker_parts_for_fleet_item)

        agent_capability = cls(
            action=action,
            title=title,
            rung=rung,
            rung_label=rung_label,
            blockers_for_canary=blockers_for_canary,
            blockers_for_fleet=blockers_for_fleet,
            summary=summary,
            reversibility=reversibility,
            canary_scope=canary_scope,
            canary_target=canary_target,
            canary_target_label=canary_target_label,
            golden_signal=golden_signal,
            revert_verified_at=revert_verified_at,
            rehearsal_at=rehearsal_at,
            rehearsal_note=rehearsal_note,
            changed_by=changed_by,
            blocker_parts_for_canary=blocker_parts_for_canary,
            blocker_parts_for_fleet=blocker_parts_for_fleet,
        )

        agent_capability.additional_properties = d
        return agent_capability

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
