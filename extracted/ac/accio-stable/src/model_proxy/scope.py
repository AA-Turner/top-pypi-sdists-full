"""Event-loop confined request records and scope snapshots."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field, replace
from typing import Any, Mapping
from uuid import uuid4

import httpx2

from model_proxy.errors import ProxyError
from model_proxy.protocols.responses_reasoning import ChatReasoningReplay, ReasoningReplay
from model_proxy.protocols.usage import counts, total
from model_proxy.types.errors import ErrorCode
from model_proxy.types.endpoint import ModelEndpoint
from model_proxy.types.reports import AttemptReport, ErrorReport, RequestReport, TurnScopeReport, UsageReport
from model_proxy.usage import messages_input_tokens
from model_proxy.types.request_id import new_request_id
from model_proxy.types.protocol import LLMCallProtocol
from model_proxy.types.telemetry import RequestCaptures


class ScopeError(RuntimeError):
    """An invalid scope identity or control transition; never an HTTP error."""


@dataclass
class ResponseOptions:
    """Request-local options for encoding the client's response."""

    client: dict[str, Any] | None = None
    replay: ReasoningReplay | ChatReasoningReplay | None = None
    chat_include_usage: bool = True


@dataclass
class RequestRecord:
    report: RequestReport
    task: asyncio.Task
    scope: TurnRequestScope | None
    endpoint: ModelEndpoint
    upstream: httpx2.Response | None = None
    stream: httpx2.AsyncByteStream | None = None
    children: set[asyncio.Task] = field(default_factory=set)
    hook_headers: Mapping[str, str] = field(default_factory=dict)
    prepared_headers: Mapping[str, str] = field(default_factory=dict)
    responses: ResponseOptions = field(default_factory=ResponseOptions)
    cancel_requested: bool = False
    exited: bool = False
    captures: RequestCaptures = field(default_factory=RequestCaptures)
    response_started: bool = False
    input_transform: dict | None = None

    def update(self, **fields) -> None:
        self.report = replace(self.report, **fields)

    def finish_attempt(self, error: ErrorReport | None = None) -> None:
        """Freeze each physical attempt once, including attempts that will be retried."""
        report = self.report
        if not report.upstream_attempts or any(
            item.attempt == report.upstream_attempts for item in report.attempt_reports
        ):
            return
        if report.upstream_complete:
            outcome, errors = "succeeded", ()
        else:
            outcome, errors = ("failed", (error,)) if error else (report.outcome, report.errors)
        attempt = AttemptReport(report.upstream_attempts, outcome, report.upstream_complete,
                                report.finish_reasons, errors)
        self.update(attempt_reports=(*report.attempt_reports, attempt))

    def error(self, error: ProxyError, source: str, *, phase: str | None = None) -> None:
        report = ErrorReport(source, error.code.value, error.message, error.http_status, phase, error.diagnostics)
        self.update(outcome="failed", errors=(*self.report.errors, report))

    def observe(self, payload: dict) -> None:
        usage = payload.get("usage")
        if usage is not None:
            observed = counts(usage, "prompt_tokens", "completion_tokens", "total_tokens")
            previous = self.report.usage
            self.update(usage=UsageReport(**{key: value if value is not None else getattr(previous, key)
                                            for key, value in observed.items()}))
        reasons = dict(self.report.finish_reasons)
        for choice in payload.get("choices", []):
            if choice.get("finish_reason") is not None:
                reasons[choice["index"]] = choice["finish_reason"]
        self.update(finish_reasons=tuple(sorted(reasons.items())))

    def observe_messages(self, payload: dict) -> None:
        usage = payload.get("usage")
        if usage is not None:
            observed = counts(usage, "input_tokens", "output_tokens")
            self.observe({"usage": {"prompt_tokens": messages_input_tokens(usage),
                                    "completion_tokens": observed["output_tokens"]}})
            current = self.report.usage
            self.update(usage=replace(current, total_tokens=total(current.prompt_tokens, current.completion_tokens)))
        reason = payload.get("stop_reason")
        if reason is not None:
            self.update(finish_reasons=((0, reason),))

    def complete_upstream(self) -> None:
        self.captures.diagnostic["stop_reason"] = "completed"
        usage = self.report.usage
        self.update(upstream_complete=True, usage=replace(
            usage, complete=usage.prompt_tokens is not None and usage.completion_tokens is not None))
        self.finish_attempt()

    def observe_responses(self, payload: dict) -> None:
        usage = payload.get("usage")
        if usage is not None:
            observed = counts(usage, "input_tokens", "output_tokens", "total_tokens")
            self.observe({"usage": {"prompt_tokens": observed["input_tokens"],
                                    "completion_tokens": observed["output_tokens"],
                                    "total_tokens": observed["total_tokens"]}})
        self.update(finish_reasons=((0, payload["status"]),))


def new_record(
    step: int | None,
    endpoint: ModelEndpoint,
    *,
    scope: TurnRequestScope | None,
) -> RequestRecord:
    protocol: LLMCallProtocol | str = (
        endpoint.value
        if endpoint is ModelEndpoint.MODELS
        else endpoint.llmcall_protocol
    )
    report = RequestReport(new_request_id(endpoint), step, protocol, False, "pending", "pending", None, None,
                           False, (), UsageReport(), (), ())
    task = asyncio.current_task()
    assert task is not None  # Request records are created by their executing ASGI task.
    return RequestRecord(report, task, scope, endpoint)


@dataclass
class TurnRequestScope:
    session_id: str
    turn_id: str
    scope_id: str = field(default_factory=lambda: uuid4().hex)
    admission_open: bool = True
    requests: list[RequestRecord] = field(default_factory=list)
    rejections: dict[str, int] = field(default_factory=dict)
    changed: asyncio.Event = field(default_factory=asyncio.Event)

    def admit(
        self, limit: int | None, endpoint: ModelEndpoint, *, defer_step: bool = False,
    ) -> RequestRecord:
        if not self.admission_open:
            self.reject(ErrorCode.CONFLICT)
        record = new_record(None, endpoint, scope=self)
        if not defer_step:
            self.assign_step(record, limit)
        # Record the fact at HTTP admission, before request preparation or upstream dispatch can yield.
        if self.requests:
            preceding = self.requests[-1]
            if preceding.report.sse_interrupted and preceding.endpoint == endpoint:
                record.captures.preceding_interrupted_request_id = preceding.report.request_id
        self.requests.append(record)
        return record

    def reject(self, code: ErrorCode) -> None:
        self.rejections[code.value] = self.rejections.get(code.value, 0) + 1
        raise ProxyError(code, "Model request admission rejected.")

    def assign_step(self, record: RequestRecord, limit: int | None) -> None:
        # A deferred record already owns this scope even if admission closed
        # while its body was being read. Allocation never yields to another task.
        admitted = sum(bool(item.report.step) for item in self.requests)
        if limit is not None and admitted >= limit:
            self.reject(ErrorCode.MAX_STEPS_EXCEEDED)
        record.update(step=admitted + 1)

    def snapshot(self) -> TurnScopeReport:
        inflight = sum(not request.exited for request in self.requests)
        reports = tuple(record.report for record in self.requests)
        return TurnScopeReport(self.scope_id, self.turn_id, self.admission_open,
                           sum(bool(report.step) for report in reports), inflight,
                           tuple(sorted(self.rejections.items())), reports,
                           not self.admission_open and not inflight and all(
                               record.report.cleanup == "complete" for record in self.requests))
