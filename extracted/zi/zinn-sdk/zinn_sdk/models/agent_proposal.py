from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agent_proposal_mode import AgentProposalMode
from ..models.agent_proposal_reversibility import AgentProposalReversibility
from ..models.agent_proposal_state import AgentProposalState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agent_sentence import AgentSentence


T = TypeVar("T", bound="AgentProposal")


@_attrs_define
class AgentProposal:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (str):
        action_title (str):
        state (AgentProposalState):
        mode (AgentProposalMode): How an approved proposal executes — decided by the authority ladder at the moment of
            approval, never frozen when the proposal was written. `attended` is a person clicking; `canary` and `fleet` are
            the agent acting under earned authority.
        created_at (datetime.datetime):
        conversation_id (None | Unset | UUID): The AI conversation this came out of, or `null` for one raised by a
            scheduled review. ⭐ Lets a chat surface show its own suggestions without a second endpoint, and lets `/ai` say
            where one came from.
        target_label (str | Unset):
        rationale (str | Unset): Why, citing the measurement. This is what a person reads before approving.
        reversibility (AgentProposalReversibility | Unset): Whether this change can be put back, carried on the proposal
            itself so a client rendering an undo control does not have to join this list against the capability catalogue —
            a second source of truth about the same fact, and the one that goes stale. `self_healing` means there is nothing
            to put back and `POST .../revert` answers `422` saying so.
        approval_means (str | Unset):
        approval_means_part (AgentSentence | None | Unset): `approval_means` as its coded sentence (`RUNS_ON_APPROVE`),
            so the assistant says it in the customer's language; null when the proposal is no longer awaiting a decision.
        needs_confirmation (bool | Unset): Approving this one needs a second yes, because it restores over a site, moves
            its address or takes more than one site offline at once. Ask the person again with `confirmation_part`, then
            send `confirmed: true`. Without it the decision is a `422` and nothing changes. Always false once decided.
        confirmation_part (AgentSentence | None | Unset): What that second question says: the site, the backup's date or
            the new address, and what is overwritten. Null when `needs_confirmation` is false, or when the row can no longer
            be described; then name `target_label`.
        outcome (str | Unset):
        outcome_parts (list[AgentSentence] | Unset): `outcome` as its sentences (they join with a space to `outcome`),
            so `/ai` renders it in the customer's language. A row written before 2026-11-27 is parsed back from its English
            only when every sentence matches a template exactly; otherwise this is empty and a client shows `outcome` as it
            is.
        proposed_by (str | Unset):
        decided_at (datetime.datetime | None | Unset):
        applied_at (datetime.datetime | None | Unset):
        reverted (bool | Unset):
    """

    id: UUID
    action: str
    action_title: str
    state: AgentProposalState
    mode: AgentProposalMode
    created_at: datetime.datetime
    conversation_id: None | Unset | UUID = UNSET
    target_label: str | Unset = UNSET
    rationale: str | Unset = UNSET
    reversibility: AgentProposalReversibility | Unset = UNSET
    approval_means: str | Unset = UNSET
    approval_means_part: AgentSentence | None | Unset = UNSET
    needs_confirmation: bool | Unset = UNSET
    confirmation_part: AgentSentence | None | Unset = UNSET
    outcome: str | Unset = UNSET
    outcome_parts: list[AgentSentence] | Unset = UNSET
    proposed_by: str | Unset = UNSET
    decided_at: datetime.datetime | None | Unset = UNSET
    applied_at: datetime.datetime | None | Unset = UNSET
    reverted: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agent_sentence import AgentSentence  # noqa: PLC0415

        id = str(self.id)

        action = self.action

        action_title = self.action_title

        state = self.state.value

        mode = self.mode.value

        created_at = self.created_at.isoformat()

        conversation_id: None | str | Unset
        if isinstance(self.conversation_id, Unset):
            conversation_id = UNSET
        elif isinstance(self.conversation_id, UUID):
            conversation_id = str(self.conversation_id)
        else:
            conversation_id = self.conversation_id

        target_label = self.target_label

        rationale = self.rationale

        reversibility: str | Unset = UNSET
        if not isinstance(self.reversibility, Unset):
            reversibility = self.reversibility.value

        approval_means = self.approval_means

        approval_means_part: dict[str, Any] | None | Unset
        if isinstance(self.approval_means_part, Unset):
            approval_means_part = UNSET
        elif isinstance(self.approval_means_part, AgentSentence):
            approval_means_part = self.approval_means_part.to_dict()
        else:
            approval_means_part = self.approval_means_part

        needs_confirmation = self.needs_confirmation

        confirmation_part: dict[str, Any] | None | Unset
        if isinstance(self.confirmation_part, Unset):
            confirmation_part = UNSET
        elif isinstance(self.confirmation_part, AgentSentence):
            confirmation_part = self.confirmation_part.to_dict()
        else:
            confirmation_part = self.confirmation_part

        outcome = self.outcome

        outcome_parts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.outcome_parts, Unset):
            outcome_parts = []
            for outcome_parts_item_data in self.outcome_parts:
                outcome_parts_item = outcome_parts_item_data.to_dict()
                outcome_parts.append(outcome_parts_item)

        proposed_by = self.proposed_by

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        applied_at: None | str | Unset
        if isinstance(self.applied_at, Unset):
            applied_at = UNSET
        elif isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        reverted = self.reverted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "action": action,
                "action_title": action_title,
                "state": state,
                "mode": mode,
                "created_at": created_at,
            }
        )
        if conversation_id is not UNSET:
            field_dict["conversation_id"] = conversation_id
        if target_label is not UNSET:
            field_dict["target_label"] = target_label
        if rationale is not UNSET:
            field_dict["rationale"] = rationale
        if reversibility is not UNSET:
            field_dict["reversibility"] = reversibility
        if approval_means is not UNSET:
            field_dict["approval_means"] = approval_means
        if approval_means_part is not UNSET:
            field_dict["approval_means_part"] = approval_means_part
        if needs_confirmation is not UNSET:
            field_dict["needs_confirmation"] = needs_confirmation
        if confirmation_part is not UNSET:
            field_dict["confirmation_part"] = confirmation_part
        if outcome is not UNSET:
            field_dict["outcome"] = outcome
        if outcome_parts is not UNSET:
            field_dict["outcome_parts"] = outcome_parts
        if proposed_by is not UNSET:
            field_dict["proposed_by"] = proposed_by
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at
        if applied_at is not UNSET:
            field_dict["applied_at"] = applied_at
        if reverted is not UNSET:
            field_dict["reverted"] = reverted

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_sentence import AgentSentence  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        action = d.pop("action")

        action_title = d.pop("action_title")

        state = AgentProposalState(d.pop("state"))

        mode = AgentProposalMode(d.pop("mode"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_conversation_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                conversation_id_type_1 = UUID(data)

                return conversation_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        conversation_id = _parse_conversation_id(d.pop("conversation_id", UNSET))

        target_label = d.pop("target_label", UNSET)

        rationale = d.pop("rationale", UNSET)

        _reversibility = d.pop("reversibility", UNSET)
        reversibility: AgentProposalReversibility | Unset
        if isinstance(_reversibility, Unset):
            reversibility = UNSET
        else:
            reversibility = AgentProposalReversibility(_reversibility)

        approval_means = d.pop("approval_means", UNSET)

        def _parse_approval_means_part(data: object) -> AgentSentence | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                approval_means_part_type_0 = AgentSentence.from_dict(data)

                return approval_means_part_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgentSentence | None | Unset, data)

        approval_means_part = _parse_approval_means_part(d.pop("approval_means_part", UNSET))

        needs_confirmation = d.pop("needs_confirmation", UNSET)

        def _parse_confirmation_part(data: object) -> AgentSentence | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                confirmation_part_type_0 = AgentSentence.from_dict(data)

                return confirmation_part_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgentSentence | None | Unset, data)

        confirmation_part = _parse_confirmation_part(d.pop("confirmation_part", UNSET))

        outcome = d.pop("outcome", UNSET)

        _outcome_parts = d.pop("outcome_parts", UNSET)
        outcome_parts: list[AgentSentence] | Unset = UNSET
        if _outcome_parts is not UNSET:
            outcome_parts = []
            for outcome_parts_item_data in _outcome_parts:
                outcome_parts_item = AgentSentence.from_dict(outcome_parts_item_data)

                outcome_parts.append(outcome_parts_item)

        proposed_by = d.pop("proposed_by", UNSET)

        def _parse_decided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        decided_at = _parse_decided_at(d.pop("decided_at", UNSET))

        def _parse_applied_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        applied_at = _parse_applied_at(d.pop("applied_at", UNSET))

        reverted = d.pop("reverted", UNSET)

        agent_proposal = cls(
            id=id,
            action=action,
            action_title=action_title,
            state=state,
            mode=mode,
            created_at=created_at,
            conversation_id=conversation_id,
            target_label=target_label,
            rationale=rationale,
            reversibility=reversibility,
            approval_means=approval_means,
            approval_means_part=approval_means_part,
            needs_confirmation=needs_confirmation,
            confirmation_part=confirmation_part,
            outcome=outcome,
            outcome_parts=outcome_parts,
            proposed_by=proposed_by,
            decided_at=decided_at,
            applied_at=applied_at,
            reverted=reverted,
        )

        agent_proposal.additional_properties = d
        return agent_proposal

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
