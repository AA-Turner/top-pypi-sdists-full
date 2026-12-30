from __future__ import annotations

# Python internals
import datetime
from collections.abc import Mapping
from typing import Any, Self, TypeVar, cast
from uuid import UUID

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="JobResultResponse")


@_attrs_define
class JobResultResponse:
    """
    Attributes:
        created_at (datetime.datetime): When the result was first stored, UTC.
        engine_version (int): Result format version; 1 when not declared.
        id (UUID): Id of the job result.
        job_ref (str): The job that declared the result.
        job_run_id (UUID): Job run that declared the result.
        result_type (str): `job.{category}.{name}`, for example `job.background_agent.{name}`.
        updated_at (datetime.datetime): When the result was last stored, UTC.
        agent_status (None | str | Unset): The agent's self-report, which may legitimately disagree with the run's own
            status: a failed agent inside a succeeded run is normal.
        cost_usd (None | str | Unset): Cost in USD the agent reported, as a decimal string. `null` when the result
            carries no agent trace, as for non-agent jobs.
        input_tokens (int | None | Unset): Input tokens the agent used. `null` when the result carries no agent trace,
            as for non-agent jobs.
        loop_type (None | str | Unset): Agent loop that ran. `null` when the result carries no agent trace, as for non-
            agent jobs.
        model (None | str | Unset): Model the agent ran with. `null` when the result carries no agent trace, as for non-
            agent jobs.
        output_tokens (int | None | Unset): Output tokens the agent used. `null` when the result carries no agent trace,
            as for non-agent jobs.
        result (Any | Unset): The job's declared output. Shape is job-defined.
        stop_reason (None | str | Unset): Why the agent stopped. `null` when the result carries no agent trace, as for
            non-agent jobs.
        summary (None | str | Unset): Model-authored markdown, unbounded. Untrusted — render as user content.
        total_tokens (int | None | Unset): Total tokens the agent used. `null` when the result carries no agent trace,
            as for non-agent jobs.
        turn_count (int | None | Unset): Number of turns the agent took. `null` when the result carries no agent trace,
            as for non-agent jobs.
    """

    created_at: datetime.datetime
    engine_version: int
    id: UUID
    job_ref: str
    job_run_id: UUID
    result_type: str
    updated_at: datetime.datetime
    agent_status: None | str | Unset = UNSET
    cost_usd: None | str | Unset = UNSET
    input_tokens: int | None | Unset = UNSET
    loop_type: None | str | Unset = UNSET
    model: None | str | Unset = UNSET
    output_tokens: int | None | Unset = UNSET
    result: Any | Unset = UNSET
    stop_reason: None | str | Unset = UNSET
    summary: None | str | Unset = UNSET
    total_tokens: int | None | Unset = UNSET
    turn_count: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created_at = self.created_at.isoformat()

        engine_version = self.engine_version

        id = str(self.id)

        job_ref = self.job_ref

        job_run_id = str(self.job_run_id)

        result_type = self.result_type

        updated_at = self.updated_at.isoformat()

        agent_status: None | str | Unset
        if isinstance(self.agent_status, Unset):
            agent_status = UNSET
        else:
            agent_status = self.agent_status

        cost_usd: None | str | Unset
        if isinstance(self.cost_usd, Unset):
            cost_usd = UNSET
        else:
            cost_usd = self.cost_usd

        input_tokens: int | None | Unset
        if isinstance(self.input_tokens, Unset):
            input_tokens = UNSET
        else:
            input_tokens = self.input_tokens

        loop_type: None | str | Unset
        if isinstance(self.loop_type, Unset):
            loop_type = UNSET
        else:
            loop_type = self.loop_type

        model: None | str | Unset
        if isinstance(self.model, Unset):
            model = UNSET
        else:
            model = self.model

        output_tokens: int | None | Unset
        if isinstance(self.output_tokens, Unset):
            output_tokens = UNSET
        else:
            output_tokens = self.output_tokens

        result = self.result

        stop_reason: None | str | Unset
        if isinstance(self.stop_reason, Unset):
            stop_reason = UNSET
        else:
            stop_reason = self.stop_reason

        summary: None | str | Unset
        if isinstance(self.summary, Unset):
            summary = UNSET
        else:
            summary = self.summary

        total_tokens: int | None | Unset
        if isinstance(self.total_tokens, Unset):
            total_tokens = UNSET
        else:
            total_tokens = self.total_tokens

        turn_count: int | None | Unset
        if isinstance(self.turn_count, Unset):
            turn_count = UNSET
        else:
            turn_count = self.turn_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "created_at": created_at,
                "engine_version": engine_version,
                "id": id,
                "job_ref": job_ref,
                "job_run_id": job_run_id,
                "result_type": result_type,
                "updated_at": updated_at,
            }
        )
        if agent_status is not UNSET:
            field_dict["agent_status"] = agent_status
        if cost_usd is not UNSET:
            field_dict["cost_usd"] = cost_usd
        if input_tokens is not UNSET:
            field_dict["input_tokens"] = input_tokens
        if loop_type is not UNSET:
            field_dict["loop_type"] = loop_type
        if model is not UNSET:
            field_dict["model"] = model
        if output_tokens is not UNSET:
            field_dict["output_tokens"] = output_tokens
        if result is not UNSET:
            field_dict["result"] = result
        if stop_reason is not UNSET:
            field_dict["stop_reason"] = stop_reason
        if summary is not UNSET:
            field_dict["summary"] = summary
        if total_tokens is not UNSET:
            field_dict["total_tokens"] = total_tokens
        if turn_count is not UNSET:
            field_dict["turn_count"] = turn_count

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        engine_version = d.pop("engine_version")

        id = UUID(d.pop("id"))

        job_ref = d.pop("job_ref")

        job_run_id = UUID(d.pop("job_run_id"))

        result_type = d.pop("result_type")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        def _parse_agent_status(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        agent_status = _parse_agent_status(d.pop("agent_status", UNSET))

        def _parse_cost_usd(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        cost_usd = _parse_cost_usd(d.pop("cost_usd", UNSET))

        def _parse_input_tokens(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        input_tokens = _parse_input_tokens(d.pop("input_tokens", UNSET))

        def _parse_loop_type(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        loop_type = _parse_loop_type(d.pop("loop_type", UNSET))

        def _parse_model(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        model = _parse_model(d.pop("model", UNSET))

        def _parse_output_tokens(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        output_tokens = _parse_output_tokens(d.pop("output_tokens", UNSET))

        result = d.pop("result", UNSET)

        def _parse_stop_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        stop_reason = _parse_stop_reason(d.pop("stop_reason", UNSET))

        def _parse_summary(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        summary = _parse_summary(d.pop("summary", UNSET))

        def _parse_total_tokens(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        total_tokens = _parse_total_tokens(d.pop("total_tokens", UNSET))

        def _parse_turn_count(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        turn_count = _parse_turn_count(d.pop("turn_count", UNSET))

        job_result_response = cls(
            created_at=created_at,
            engine_version=engine_version,
            id=id,
            job_ref=job_ref,
            job_run_id=job_run_id,
            result_type=result_type,
            updated_at=updated_at,
            agent_status=agent_status,
            cost_usd=cost_usd,
            input_tokens=input_tokens,
            loop_type=loop_type,
            model=model,
            output_tokens=output_tokens,
            result=result,
            stop_reason=stop_reason,
            summary=summary,
            total_tokens=total_tokens,
            turn_count=turn_count,
        )

        job_result_response.additional_properties = d
        return job_result_response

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
