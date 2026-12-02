from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_trial_guard_org_envelope_data_decision import AdminTrialGuardOrgEnvelopeDataDecision
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_trial_guard_org_envelope_data_history import AdminTrialGuardOrgEnvelopeDataHistory
    from ..models.admin_trial_guard_org_ref import AdminTrialGuardOrgRef
    from ..models.admin_trial_guard_reason import AdminTrialGuardReason


T = TypeVar("T", bound="AdminTrialGuardOrgEnvelopeData")


@_attrs_define
class AdminTrialGuardOrgEnvelopeData:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        decision (AdminTrialGuardOrgEnvelopeDataDecision):
        reasons (list[AdminTrialGuardReason]):
        history (AdminTrialGuardOrgEnvelopeDataHistory):
        org (AdminTrialGuardOrgRef | None | Unset):
    """

    org_id: UUID
    decision: AdminTrialGuardOrgEnvelopeDataDecision
    reasons: list[AdminTrialGuardReason]
    history: AdminTrialGuardOrgEnvelopeDataHistory
    org: AdminTrialGuardOrgRef | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_trial_guard_org_ref import AdminTrialGuardOrgRef  # noqa: PLC0415

        org_id = str(self.org_id)

        decision = self.decision.value

        reasons = []
        for reasons_item_data in self.reasons:
            reasons_item = reasons_item_data.to_dict()
            reasons.append(reasons_item)

        history = self.history.to_dict()

        org: dict[str, Any] | None | Unset
        if isinstance(self.org, Unset):
            org = UNSET
        elif isinstance(self.org, AdminTrialGuardOrgRef):
            org = self.org.to_dict()
        else:
            org = self.org

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "decision": decision,
                "reasons": reasons,
                "history": history,
            }
        )
        if org is not UNSET:
            field_dict["org"] = org

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_trial_guard_org_envelope_data_history import AdminTrialGuardOrgEnvelopeDataHistory  # noqa: PLC0415
        from ..models.admin_trial_guard_org_ref import AdminTrialGuardOrgRef  # noqa: PLC0415
        from ..models.admin_trial_guard_reason import AdminTrialGuardReason  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        decision = AdminTrialGuardOrgEnvelopeDataDecision(d.pop("decision"))

        reasons = []
        _reasons = d.pop("reasons")
        for reasons_item_data in _reasons:
            reasons_item = AdminTrialGuardReason.from_dict(reasons_item_data)

            reasons.append(reasons_item)

        history = AdminTrialGuardOrgEnvelopeDataHistory.from_dict(d.pop("history"))

        def _parse_org(data: object) -> AdminTrialGuardOrgRef | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                org_type_1 = AdminTrialGuardOrgRef.from_dict(data)

                return org_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminTrialGuardOrgRef | None | Unset, data)

        org = _parse_org(d.pop("org", UNSET))

        admin_trial_guard_org_envelope_data = cls(
            org_id=org_id,
            decision=decision,
            reasons=reasons,
            history=history,
            org=org,
        )

        admin_trial_guard_org_envelope_data.additional_properties = d
        return admin_trial_guard_org_envelope_data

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
