from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_serving_operation_error_code_type_1 import SiteServingOperationErrorCodeType1
from ..models.site_serving_operation_error_code_type_2_type_1 import SiteServingOperationErrorCodeType2Type1
from ..models.site_serving_operation_error_code_type_3_type_1 import SiteServingOperationErrorCodeType3Type1
from ..models.site_serving_operation_kind import SiteServingOperationKind
from ..models.site_serving_operation_policy import SiteServingOperationPolicy
from ..models.site_serving_operation_state import SiteServingOperationState

T = TypeVar("T", bound="SiteServingOperation")


@_attrs_define
class SiteServingOperation:
    """One serving change (pause, resume, restrict, quarantine) and how it stands (D50800; every authority since D50801 —
    see `policy`). The change runs as a durable workflow, not inside the request: it waits for the site's server to
    confirm the site is serving or stopped, retries with backoff, and after the last attempt re-applies the engine's
    status on the box and alerts staff. Poll `getSiteServingOperation` until `state` is `succeeded` or `failed`.

        Attributes:
            id (UUID):
            site_id (UUID):
            policy (SiteServingOperationPolicy): Which authority asked: `malware` (staff security overrides), `abuse` (the
                abuse desk), `reseller` (a reseller's non-payment hold) or `nonpayment` (a support unfreeze after payment). Each
                keeps its own lock (D50801).
            kind (SiteServingOperationKind):
            state (SiteServingOperationState): `queued` (recorded, not started), `running` (being applied on the server; a
                retry keeps it here and raises `attempts`), `succeeded`, or `failed`.
            from_status (str): The site's status when the change was asked for.
            to_status (str): The status the change takes the site to. A resume from `quarantined` lands on `restricted`,
                because quarantine's exit is two-stage (docs/12 §6).
            result_status (None | str): The site's status when the operation finished, either way; `null` until then.
            error_code (None | SiteServingOperationErrorCodeType1 | SiteServingOperationErrorCodeType2Type1 |
                SiteServingOperationErrorCodeType3Type1): Why it failed, `null` otherwise. `conflict`: the site's state no
                longer allows the change. `unsupported`: the hosting platform cannot apply that rung. `box_unconfirmed`: the
                server did not confirm the change after every retry; the site is on `result_status`, on the box as in the
                engine. `gone`: the site was deleted first. A failure with no code means the change could not be started;
                nothing changed.
            attempts (int): Attempts made on the server so far.
            created_at (datetime.datetime):
            started_at (datetime.datetime | None):
            finished_at (datetime.datetime | None):
    """

    id: UUID
    site_id: UUID
    policy: SiteServingOperationPolicy
    kind: SiteServingOperationKind
    state: SiteServingOperationState
    from_status: str
    to_status: str
    result_status: None | str
    error_code: (
        None
        | SiteServingOperationErrorCodeType1
        | SiteServingOperationErrorCodeType2Type1
        | SiteServingOperationErrorCodeType3Type1
    )
    attempts: int
    created_at: datetime.datetime
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        policy = self.policy.value

        kind = self.kind.value

        state = self.state.value

        from_status = self.from_status

        to_status = self.to_status

        result_status: None | str
        result_status = self.result_status

        error_code: None | str
        if isinstance(self.error_code, SiteServingOperationErrorCodeType1):
            error_code = self.error_code.value
        elif isinstance(self.error_code, SiteServingOperationErrorCodeType2Type1):
            error_code = self.error_code.value
        elif isinstance(self.error_code, SiteServingOperationErrorCodeType3Type1):
            error_code = self.error_code.value
        else:
            error_code = self.error_code

        attempts = self.attempts

        created_at = self.created_at.isoformat()

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "policy": policy,
                "kind": kind,
                "state": state,
                "from_status": from_status,
                "to_status": to_status,
                "result_status": result_status,
                "error_code": error_code,
                "attempts": attempts,
                "created_at": created_at,
                "started_at": started_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        policy = SiteServingOperationPolicy(d.pop("policy"))

        kind = SiteServingOperationKind(d.pop("kind"))

        state = SiteServingOperationState(d.pop("state"))

        from_status = d.pop("from_status")

        to_status = d.pop("to_status")

        def _parse_result_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        result_status = _parse_result_status(d.pop("result_status"))

        def _parse_error_code(
            data: object,
        ) -> (
            None
            | SiteServingOperationErrorCodeType1
            | SiteServingOperationErrorCodeType2Type1
            | SiteServingOperationErrorCodeType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                error_code_type_1 = SiteServingOperationErrorCodeType1(data)

                return error_code_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                error_code_type_2_type_1 = SiteServingOperationErrorCodeType2Type1(data)

                return error_code_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                error_code_type_3_type_1 = SiteServingOperationErrorCodeType3Type1(data)

                return error_code_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteServingOperationErrorCodeType1
                | SiteServingOperationErrorCodeType2Type1
                | SiteServingOperationErrorCodeType3Type1,
                data,
            )

        error_code = _parse_error_code(d.pop("error_code"))

        attempts = d.pop("attempts")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        site_serving_operation = cls(
            id=id,
            site_id=site_id,
            policy=policy,
            kind=kind,
            state=state,
            from_status=from_status,
            to_status=to_status,
            result_status=result_status,
            error_code=error_code,
            attempts=attempts,
            created_at=created_at,
            started_at=started_at,
            finished_at=finished_at,
        )

        site_serving_operation.additional_properties = d
        return site_serving_operation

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
