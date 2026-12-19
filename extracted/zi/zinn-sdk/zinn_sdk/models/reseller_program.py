from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_program_pending_reason_type_1 import ResellerProgramPendingReasonType1
from ..models.reseller_program_pending_reason_type_2_type_1 import ResellerProgramPendingReasonType2Type1
from ..models.reseller_program_pending_reason_type_3_type_1 import ResellerProgramPendingReasonType3Type1
from ..models.reseller_program_refused_reason import ResellerProgramRefusedReason
from ..models.reseller_program_status import ResellerProgramStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerProgram")


@_attrs_define
class ResellerProgram:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (ResellerProgramStatus): Set by Zinn®, never by the reseller. `pending` can price but not sell. `refused`
            means the application was declined (see `refused_reason`).
        billing_day (int): Day of month the wholesale statement closes. Capped at 28 so every month has one — an anchor
            that moves double-bills at the seam.
        default_markup_bps (int): Basis points added to Zinn®'s list price for plans you have not priced explicitly. 0
            means "sell at list", which is not zero margin — you still keep the wholesale discount.
        has_invoicing_entity (bool): Whether we hold the company details your client invoices are issued under. False
            means you cannot invoice a client yet.
        can_sell (bool):
        created_at (datetime.datetime):
        enrolled (bool | Unset): `true` on the read of an enrolled org (`GET /v1/reseller/program`), which also answers
            `enrolled: false` for an org that is not enrolled.
        refused_reason (ResellerProgramRefusedReason | Unset): Why a `refused` application was declined; empty for every
            other status.
        legal_entity_id (None | Unset | UUID): Your own issuing entity for invoices to your clients.
        has_hosting_plan (bool | Unset): Whether any plan grants you hosting. `can_sell` is only your programme's
            status: an active programme with no reseller plan has `can_sell: true` and `has_hosting_plan: false`, and its
            first client order is refused with `PLAN_REQUIRED`. The billing modules' connection test reads both.
        bills_clients_directly (bool | Unset): Whether you invoice your own clients outside our system. When `true` we
            raise no document to them at all, and `has_invoicing_entity` being false is then a finished state rather than
            something still to do.
        collect_on_platform_gateway (bool | Unset): Whether your clients may check out on Zinn®'s payment account when
            you have usable gateway connected of your own. `true` (the default) means a client is never blocked by your
            onboarding: we take the payment, and credit what we collected back to you on your next wholesale statement, so
            you are billed the net. `false` restores the refusal — your clients cannot buy until you connect a gateway,
            which is the right setting only if you must be the sole merchant of record for them.
        client_free_domain (bool | Unset): Whether your clients get the free first-year domain that an annual hosting
            plan includes. Off by default: nothing is given away on your behalf. When on, each domain a client claims is
            billed to you on your wholesale statement at the domain price less your reseller domain discount.
        trial_ends_at (datetime.datetime | None | Unset): When this reseller's card-free 14-day trial ends. `null` when
            the org never had a reseller trial.
        pending_reason (None | ResellerProgramPendingReasonType1 | ResellerProgramPendingReasonType2Type1 |
            ResellerProgramPendingReasonType3Type1 | Unset): Why a `pending` applicant was not made a reseller at once, so
            the screen can name the step to take (for example, confirm your e-mail address). `null` unless the status is
            `pending`.
    """

    id: UUID
    status: ResellerProgramStatus
    billing_day: int
    default_markup_bps: int
    has_invoicing_entity: bool
    can_sell: bool
    created_at: datetime.datetime
    enrolled: bool | Unset = UNSET
    refused_reason: ResellerProgramRefusedReason | Unset = UNSET
    legal_entity_id: None | Unset | UUID = UNSET
    has_hosting_plan: bool | Unset = UNSET
    bills_clients_directly: bool | Unset = UNSET
    collect_on_platform_gateway: bool | Unset = UNSET
    client_free_domain: bool | Unset = UNSET
    trial_ends_at: datetime.datetime | None | Unset = UNSET
    pending_reason: (
        None
        | ResellerProgramPendingReasonType1
        | ResellerProgramPendingReasonType2Type1
        | ResellerProgramPendingReasonType3Type1
        | Unset
    ) = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        billing_day = self.billing_day

        default_markup_bps = self.default_markup_bps

        has_invoicing_entity = self.has_invoicing_entity

        can_sell = self.can_sell

        created_at = self.created_at.isoformat()

        enrolled = self.enrolled

        refused_reason: str | Unset = UNSET
        if not isinstance(self.refused_reason, Unset):
            refused_reason = self.refused_reason.value

        legal_entity_id: None | str | Unset
        if isinstance(self.legal_entity_id, Unset):
            legal_entity_id = UNSET
        elif isinstance(self.legal_entity_id, UUID):
            legal_entity_id = str(self.legal_entity_id)
        else:
            legal_entity_id = self.legal_entity_id

        has_hosting_plan = self.has_hosting_plan

        bills_clients_directly = self.bills_clients_directly

        collect_on_platform_gateway = self.collect_on_platform_gateway

        client_free_domain = self.client_free_domain

        trial_ends_at: None | str | Unset
        if isinstance(self.trial_ends_at, Unset):
            trial_ends_at = UNSET
        elif isinstance(self.trial_ends_at, datetime.datetime):
            trial_ends_at = self.trial_ends_at.isoformat()
        else:
            trial_ends_at = self.trial_ends_at

        pending_reason: None | str | Unset
        if isinstance(self.pending_reason, Unset):
            pending_reason = UNSET
        elif isinstance(self.pending_reason, ResellerProgramPendingReasonType1):
            pending_reason = self.pending_reason.value
        elif isinstance(self.pending_reason, ResellerProgramPendingReasonType2Type1):
            pending_reason = self.pending_reason.value
        elif isinstance(self.pending_reason, ResellerProgramPendingReasonType3Type1):
            pending_reason = self.pending_reason.value
        else:
            pending_reason = self.pending_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "billing_day": billing_day,
                "default_markup_bps": default_markup_bps,
                "has_invoicing_entity": has_invoicing_entity,
                "can_sell": can_sell,
                "created_at": created_at,
            }
        )
        if enrolled is not UNSET:
            field_dict["enrolled"] = enrolled
        if refused_reason is not UNSET:
            field_dict["refused_reason"] = refused_reason
        if legal_entity_id is not UNSET:
            field_dict["legal_entity_id"] = legal_entity_id
        if has_hosting_plan is not UNSET:
            field_dict["has_hosting_plan"] = has_hosting_plan
        if bills_clients_directly is not UNSET:
            field_dict["bills_clients_directly"] = bills_clients_directly
        if collect_on_platform_gateway is not UNSET:
            field_dict["collect_on_platform_gateway"] = collect_on_platform_gateway
        if client_free_domain is not UNSET:
            field_dict["client_free_domain"] = client_free_domain
        if trial_ends_at is not UNSET:
            field_dict["trial_ends_at"] = trial_ends_at
        if pending_reason is not UNSET:
            field_dict["pending_reason"] = pending_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = ResellerProgramStatus(d.pop("status"))

        billing_day = d.pop("billing_day")

        default_markup_bps = d.pop("default_markup_bps")

        has_invoicing_entity = d.pop("has_invoicing_entity")

        can_sell = d.pop("can_sell")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        enrolled = d.pop("enrolled", UNSET)

        _refused_reason = d.pop("refused_reason", UNSET)
        refused_reason: ResellerProgramRefusedReason | Unset
        if isinstance(_refused_reason, Unset):
            refused_reason = UNSET
        else:
            refused_reason = ResellerProgramRefusedReason(_refused_reason)

        def _parse_legal_entity_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                legal_entity_id_type_0 = UUID(data)

                return legal_entity_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        legal_entity_id = _parse_legal_entity_id(d.pop("legal_entity_id", UNSET))

        has_hosting_plan = d.pop("has_hosting_plan", UNSET)

        bills_clients_directly = d.pop("bills_clients_directly", UNSET)

        collect_on_platform_gateway = d.pop("collect_on_platform_gateway", UNSET)

        client_free_domain = d.pop("client_free_domain", UNSET)

        def _parse_trial_ends_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return trial_ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        trial_ends_at = _parse_trial_ends_at(d.pop("trial_ends_at", UNSET))

        def _parse_pending_reason(
            data: object,
        ) -> (
            None
            | ResellerProgramPendingReasonType1
            | ResellerProgramPendingReasonType2Type1
            | ResellerProgramPendingReasonType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pending_reason_type_1 = ResellerProgramPendingReasonType1(data)

                return pending_reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pending_reason_type_2_type_1 = ResellerProgramPendingReasonType2Type1(data)

                return pending_reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                pending_reason_type_3_type_1 = ResellerProgramPendingReasonType3Type1(data)

                return pending_reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | ResellerProgramPendingReasonType1
                | ResellerProgramPendingReasonType2Type1
                | ResellerProgramPendingReasonType3Type1
                | Unset,
                data,
            )

        pending_reason = _parse_pending_reason(d.pop("pending_reason", UNSET))

        reseller_program = cls(
            id=id,
            status=status,
            billing_day=billing_day,
            default_markup_bps=default_markup_bps,
            has_invoicing_entity=has_invoicing_entity,
            can_sell=can_sell,
            created_at=created_at,
            enrolled=enrolled,
            refused_reason=refused_reason,
            legal_entity_id=legal_entity_id,
            has_hosting_plan=has_hosting_plan,
            bills_clients_directly=bills_clients_directly,
            collect_on_platform_gateway=collect_on_platform_gateway,
            client_free_domain=client_free_domain,
            trial_ends_at=trial_ends_at,
            pending_reason=pending_reason,
        )

        reseller_program.additional_properties = d
        return reseller_program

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
