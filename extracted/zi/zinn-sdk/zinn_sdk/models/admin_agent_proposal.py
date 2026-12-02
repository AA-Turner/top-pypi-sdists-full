from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_agent_proposal_reversibility import AdminAgentProposalReversibility
from ..models.agent_proposal_mode import AgentProposalMode
from ..models.agent_proposal_state import AgentProposalState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_agent_proposal_evidence import AdminAgentProposalEvidence
    from ..models.agent_sentence import AgentSentence


T = TypeVar("T", bound="AdminAgentProposal")


@_attrs_define
class AdminAgentProposal:
    """A proposal as staff see it — with the tenant and the evidence attached.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (str):
        action_title (str):
        state (AgentProposalState):
        mode (AgentProposalMode): How an approved proposal executes — decided by the authority ladder at the moment of
            approval, never frozen when the proposal was written. `attended` is a person clicking; `canary` and `fleet` are
            the agent acting under earned authority.
        created_at (datetime.datetime):
        target_label (str | Unset):
        rationale (str | Unset):
        evidence (AdminAgentProposalEvidence | Unset): What the agent read to reach the conclusion. ⛔ Every measurement
            upstream carries its own `available` flag; absent is not zero, and a proposal built on an absent signal says so
            here.
        reversibility (AdminAgentProposalReversibility | Unset): Whether this change can be put back, carried on the
            proposal itself so a client rendering an undo control does not have to join this list against the capability
            catalogue — a second source of truth about the same fact, and the one that goes stale. `self_healing` means
            there is nothing to put back and `POST .../revert` answers `422` saying so.
        outcome (str | Unset):
        outcome_parts (list[AgentSentence] | Unset): `outcome` as its sentences (they join with a space to `outcome`). A
            row written before 2026-11-27 is parsed back from its English only when every sentence matches a template
            exactly; otherwise this is empty and a console shows `outcome` as it is.
        proposed_by (str | Unset):
        decided_by (str | Unset):
        applied_at (datetime.datetime | None | Unset):
        reverted_at (datetime.datetime | None | Unset):
    """

    id: UUID
    org_id: UUID
    action: str
    action_title: str
    state: AgentProposalState
    mode: AgentProposalMode
    created_at: datetime.datetime
    target_label: str | Unset = UNSET
    rationale: str | Unset = UNSET
    evidence: AdminAgentProposalEvidence | Unset = UNSET
    reversibility: AdminAgentProposalReversibility | Unset = UNSET
    outcome: str | Unset = UNSET
    outcome_parts: list[AgentSentence] | Unset = UNSET
    proposed_by: str | Unset = UNSET
    decided_by: str | Unset = UNSET
    applied_at: datetime.datetime | None | Unset = UNSET
    reverted_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        action = self.action

        action_title = self.action_title

        state = self.state.value

        mode = self.mode.value

        created_at = self.created_at.isoformat()

        target_label = self.target_label

        rationale = self.rationale

        evidence: dict[str, Any] | Unset = UNSET
        if not isinstance(self.evidence, Unset):
            evidence = self.evidence.to_dict()

        reversibility: str | Unset = UNSET
        if not isinstance(self.reversibility, Unset):
            reversibility = self.reversibility.value

        outcome = self.outcome

        outcome_parts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.outcome_parts, Unset):
            outcome_parts = []
            for outcome_parts_item_data in self.outcome_parts:
                outcome_parts_item = outcome_parts_item_data.to_dict()
                outcome_parts.append(outcome_parts_item)

        proposed_by = self.proposed_by

        decided_by = self.decided_by

        applied_at: None | str | Unset
        if isinstance(self.applied_at, Unset):
            applied_at = UNSET
        elif isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        reverted_at: None | str | Unset
        if isinstance(self.reverted_at, Unset):
            reverted_at = UNSET
        elif isinstance(self.reverted_at, datetime.datetime):
            reverted_at = self.reverted_at.isoformat()
        else:
            reverted_at = self.reverted_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "action": action,
                "action_title": action_title,
                "state": state,
                "mode": mode,
                "created_at": created_at,
            }
        )
        if target_label is not UNSET:
            field_dict["target_label"] = target_label
        if rationale is not UNSET:
            field_dict["rationale"] = rationale
        if evidence is not UNSET:
            field_dict["evidence"] = evidence
        if reversibility is not UNSET:
            field_dict["reversibility"] = reversibility
        if outcome is not UNSET:
            field_dict["outcome"] = outcome
        if outcome_parts is not UNSET:
            field_dict["outcome_parts"] = outcome_parts
        if proposed_by is not UNSET:
            field_dict["proposed_by"] = proposed_by
        if decided_by is not UNSET:
            field_dict["decided_by"] = decided_by
        if applied_at is not UNSET:
            field_dict["applied_at"] = applied_at
        if reverted_at is not UNSET:
            field_dict["reverted_at"] = reverted_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_agent_proposal_evidence import AdminAgentProposalEvidence  # noqa: PLC0415
        from ..models.agent_sentence import AgentSentence  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        action = d.pop("action")

        action_title = d.pop("action_title")

        state = AgentProposalState(d.pop("state"))

        mode = AgentProposalMode(d.pop("mode"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        target_label = d.pop("target_label", UNSET)

        rationale = d.pop("rationale", UNSET)

        _evidence = d.pop("evidence", UNSET)
        evidence: AdminAgentProposalEvidence | Unset
        if isinstance(_evidence, Unset):
            evidence = UNSET
        else:
            evidence = AdminAgentProposalEvidence.from_dict(_evidence)

        _reversibility = d.pop("reversibility", UNSET)
        reversibility: AdminAgentProposalReversibility | Unset
        if isinstance(_reversibility, Unset):
            reversibility = UNSET
        else:
            reversibility = AdminAgentProposalReversibility(_reversibility)

        outcome = d.pop("outcome", UNSET)

        _outcome_parts = d.pop("outcome_parts", UNSET)
        outcome_parts: list[AgentSentence] | Unset = UNSET
        if _outcome_parts is not UNSET:
            outcome_parts = []
            for outcome_parts_item_data in _outcome_parts:
                outcome_parts_item = AgentSentence.from_dict(outcome_parts_item_data)

                outcome_parts.append(outcome_parts_item)

        proposed_by = d.pop("proposed_by", UNSET)

        decided_by = d.pop("decided_by", UNSET)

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

        def _parse_reverted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reverted_at_type_0 = datetime.datetime.fromisoformat(data)

                return reverted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        reverted_at = _parse_reverted_at(d.pop("reverted_at", UNSET))

        admin_agent_proposal = cls(
            id=id,
            org_id=org_id,
            action=action,
            action_title=action_title,
            state=state,
            mode=mode,
            created_at=created_at,
            target_label=target_label,
            rationale=rationale,
            evidence=evidence,
            reversibility=reversibility,
            outcome=outcome,
            outcome_parts=outcome_parts,
            proposed_by=proposed_by,
            decided_by=decided_by,
            applied_at=applied_at,
            reverted_at=reverted_at,
        )

        admin_agent_proposal.additional_properties = d
        return admin_agent_proposal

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
