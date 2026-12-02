from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.support_recommendation_code_care_kind import SupportRecommendationCodeCareKind
from ..models.support_recommendation_kind import SupportRecommendationKind
from ..models.support_recommendation_state import SupportRecommendationState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.support_recommendation_evidence import SupportRecommendationEvidence


T = TypeVar("T", bound="SupportRecommendation")


@_attrs_define
class SupportRecommendation:
    """One thing the support AI told a customer, and whether they did it.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (SupportRecommendationKind): Why the platform said something. `upgrade_plan` — the site needs a bigger
            plan; `customer_action` — something only the customer can do; `fix_applied` — we fixed it ourselves. Only the
            first two can be ignored.
        state (SupportRecommendationState): `ignored` is **measured**, never typed by a person: it is set automatically
            after the grace period with no plan change and no fix. A staff member who disagrees uses `dismissed`, which
            records who decided and why.
        finding_code (str): The diagnostic finding, e.g. `lve_ep_faults`, `php_version_eol`.
        created_at (datetime.datetime):
        site_id (str | Unset):
        ticket_id (str | Unset): The ticket that surfaced it, or empty. ⛔ Usually empty, and that is the interesting
            case: the commonest diagnosis runs before any ticket exists.
        message_key (str | Unset): The i18n key of the sentence the customer was shown. ⛔ Never the sentence — the row
            is read back months later, possibly in another language.
        evidence (SupportRecommendationEvidence | Unset): The measurement behind the advice — fault counts, the window,
            the tier.
        current_tier (str | Unset):
        advised_tier (str | Unset):
        remedy_key (str | Unset):
        code_care_kind (SupportRecommendationCodeCareKind | Unset): P1-127. When this finding is a fault in the
            customer's OWN code (a PHP fatal, a database error the page prints, a plugin faulting, a slow query, a failed
            deploy), the dev-request kind a Code Care request opens with; empty for every finding support fixes for free (a
            platform finding is never sold).
        notified_at (datetime.datetime | None | Unset):
        acted_at (datetime.datetime | None | Unset):
        ignored_at (datetime.datetime | None | Unset):
        dismissed_at (datetime.datetime | None | Unset):
        dismissed_by (str | Unset):
        dismissal_reason (str | Unset):
    """

    id: UUID
    kind: SupportRecommendationKind
    state: SupportRecommendationState
    finding_code: str
    created_at: datetime.datetime
    site_id: str | Unset = UNSET
    ticket_id: str | Unset = UNSET
    message_key: str | Unset = UNSET
    evidence: SupportRecommendationEvidence | Unset = UNSET
    current_tier: str | Unset = UNSET
    advised_tier: str | Unset = UNSET
    remedy_key: str | Unset = UNSET
    code_care_kind: SupportRecommendationCodeCareKind | Unset = UNSET
    notified_at: datetime.datetime | None | Unset = UNSET
    acted_at: datetime.datetime | None | Unset = UNSET
    ignored_at: datetime.datetime | None | Unset = UNSET
    dismissed_at: datetime.datetime | None | Unset = UNSET
    dismissed_by: str | Unset = UNSET
    dismissal_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        state = self.state.value

        finding_code = self.finding_code

        created_at = self.created_at.isoformat()

        site_id = self.site_id

        ticket_id = self.ticket_id

        message_key = self.message_key

        evidence: dict[str, Any] | Unset = UNSET
        if not isinstance(self.evidence, Unset):
            evidence = self.evidence.to_dict()

        current_tier = self.current_tier

        advised_tier = self.advised_tier

        remedy_key = self.remedy_key

        code_care_kind: str | Unset = UNSET
        if not isinstance(self.code_care_kind, Unset):
            code_care_kind = self.code_care_kind.value

        notified_at: None | str | Unset
        if isinstance(self.notified_at, Unset):
            notified_at = UNSET
        elif isinstance(self.notified_at, datetime.datetime):
            notified_at = self.notified_at.isoformat()
        else:
            notified_at = self.notified_at

        acted_at: None | str | Unset
        if isinstance(self.acted_at, Unset):
            acted_at = UNSET
        elif isinstance(self.acted_at, datetime.datetime):
            acted_at = self.acted_at.isoformat()
        else:
            acted_at = self.acted_at

        ignored_at: None | str | Unset
        if isinstance(self.ignored_at, Unset):
            ignored_at = UNSET
        elif isinstance(self.ignored_at, datetime.datetime):
            ignored_at = self.ignored_at.isoformat()
        else:
            ignored_at = self.ignored_at

        dismissed_at: None | str | Unset
        if isinstance(self.dismissed_at, Unset):
            dismissed_at = UNSET
        elif isinstance(self.dismissed_at, datetime.datetime):
            dismissed_at = self.dismissed_at.isoformat()
        else:
            dismissed_at = self.dismissed_at

        dismissed_by = self.dismissed_by

        dismissal_reason = self.dismissal_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "state": state,
                "finding_code": finding_code,
                "created_at": created_at,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if ticket_id is not UNSET:
            field_dict["ticket_id"] = ticket_id
        if message_key is not UNSET:
            field_dict["message_key"] = message_key
        if evidence is not UNSET:
            field_dict["evidence"] = evidence
        if current_tier is not UNSET:
            field_dict["current_tier"] = current_tier
        if advised_tier is not UNSET:
            field_dict["advised_tier"] = advised_tier
        if remedy_key is not UNSET:
            field_dict["remedy_key"] = remedy_key
        if code_care_kind is not UNSET:
            field_dict["code_care_kind"] = code_care_kind
        if notified_at is not UNSET:
            field_dict["notified_at"] = notified_at
        if acted_at is not UNSET:
            field_dict["acted_at"] = acted_at
        if ignored_at is not UNSET:
            field_dict["ignored_at"] = ignored_at
        if dismissed_at is not UNSET:
            field_dict["dismissed_at"] = dismissed_at
        if dismissed_by is not UNSET:
            field_dict["dismissed_by"] = dismissed_by
        if dismissal_reason is not UNSET:
            field_dict["dismissal_reason"] = dismissal_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.support_recommendation_evidence import SupportRecommendationEvidence  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SupportRecommendationKind(d.pop("kind"))

        state = SupportRecommendationState(d.pop("state"))

        finding_code = d.pop("finding_code")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        site_id = d.pop("site_id", UNSET)

        ticket_id = d.pop("ticket_id", UNSET)

        message_key = d.pop("message_key", UNSET)

        _evidence = d.pop("evidence", UNSET)
        evidence: SupportRecommendationEvidence | Unset
        if isinstance(_evidence, Unset):
            evidence = UNSET
        else:
            evidence = SupportRecommendationEvidence.from_dict(_evidence)

        current_tier = d.pop("current_tier", UNSET)

        advised_tier = d.pop("advised_tier", UNSET)

        remedy_key = d.pop("remedy_key", UNSET)

        _code_care_kind = d.pop("code_care_kind", UNSET)
        code_care_kind: SupportRecommendationCodeCareKind | Unset
        if isinstance(_code_care_kind, Unset):
            code_care_kind = UNSET
        else:
            code_care_kind = SupportRecommendationCodeCareKind(_code_care_kind)

        def _parse_notified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notified_at_type_0 = datetime.datetime.fromisoformat(data)

                return notified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        notified_at = _parse_notified_at(d.pop("notified_at", UNSET))

        def _parse_acted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                acted_at_type_0 = datetime.datetime.fromisoformat(data)

                return acted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        acted_at = _parse_acted_at(d.pop("acted_at", UNSET))

        def _parse_ignored_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ignored_at_type_0 = datetime.datetime.fromisoformat(data)

                return ignored_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ignored_at = _parse_ignored_at(d.pop("ignored_at", UNSET))

        def _parse_dismissed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                dismissed_at_type_0 = datetime.datetime.fromisoformat(data)

                return dismissed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        dismissed_at = _parse_dismissed_at(d.pop("dismissed_at", UNSET))

        dismissed_by = d.pop("dismissed_by", UNSET)

        dismissal_reason = d.pop("dismissal_reason", UNSET)

        support_recommendation = cls(
            id=id,
            kind=kind,
            state=state,
            finding_code=finding_code,
            created_at=created_at,
            site_id=site_id,
            ticket_id=ticket_id,
            message_key=message_key,
            evidence=evidence,
            current_tier=current_tier,
            advised_tier=advised_tier,
            remedy_key=remedy_key,
            code_care_kind=code_care_kind,
            notified_at=notified_at,
            acted_at=acted_at,
            ignored_at=ignored_at,
            dismissed_at=dismissed_at,
            dismissed_by=dismissed_by,
            dismissal_reason=dismissal_reason,
        )

        support_recommendation.additional_properties = d
        return support_recommendation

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
