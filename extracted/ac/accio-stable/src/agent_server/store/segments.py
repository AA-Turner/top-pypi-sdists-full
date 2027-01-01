"""Turn-local prefix matching and self-contained, message-level trajectory segments."""

from __future__ import annotations

import asyncio
from copy import deepcopy
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path

from agent_server.store.index import publish_index
from agent_server.store.normalization import (
    Unrepresentable, canonical, generation_message, message_content, normalize, prefix_options, public_messages,
    reasoning_audit, validate_tools,
)
from agent_server.store.response_capture import capture_response, finish_reason
from agent_server.types import llmcall
from agent_server.types.trajectory import FinishReason, SCHEMA_VERSION
from model_proxy.artifacts import atomic_text
from model_proxy.types.llmcall import RETRY_OF_HEADER
from model_proxy.usage import rollout_usage
from model_proxy.types.protocol import LLMCallProtocol


_SAMPLING = {"temperature": "temperature", "top_p": "top_p", "top_k": "top_k", "seed": "sampling_seed",
             "reasoning_effort": "reasoning_effort", "max_tokens": "max_completion_tokens",
             "thinking_budget": "reasoning_budget",
             "max_completion_tokens": "max_completion_tokens", "max_output_tokens": "max_completion_tokens"}
_EXPORT_ERRORS = (Unrepresentable, ValueError, TypeError, KeyError, IndexError, AttributeError)
_REWRITE_FINISH_REASONS = {FinishReason.STOP.value, FinishReason.TOOL_CALLS.value}


def _prefixes(items):
    digest = hashlib.sha256()
    for item in message_content(items):
        raw = canonical(item).encode()
        digest.update(len(raw).to_bytes(8, "big"))
        digest.update(raw)
        yield digest.digest()


@dataclass
class _Endpoint:
    call: object
    segment: dict
    length: int
    key: bytes
    decision: dict
    source: list
    exported_length: int
    output_length: int


def _same_messages(left, right):
    return canonical(message_content(left)) == canonical(message_content(right))


def _arguments_rewritten(previous, incoming):
    """Recognize a changed tool-argument replay, without guessing semantic equivalence."""
    if previous.get("role") != "assistant" or not previous.get("tool_calls"):
        return False
    old, new = message_content([previous, incoming])
    for message in (old, new):
        for tool in message.get("tool_calls", []):
            tool.pop("arguments", None)
    return (canonical(old) == canonical(new)
            and canonical(previous["tool_calls"]) != canonical(incoming.get("tool_calls")))


def _space(call, tools):
    context, body = call.context, call.request_messages
    headers = context.request_headers
    agent_id = headers.get(llmcall.AGENT_ID_HEADER, headers.get("x-claude-code-agent-id"))
    role = headers.get(llmcall.AGENT_ROLE_HEADER, "unknown")
    # A named child is isolated even when native parent attribution is unavailable.
    if role == "subagent" and not agent_id:
        agent_id = context.request_id
    strict = [tool.get("function", tool).get("strict") for tool in body.get("tools") or []]
    if context.protocol == LLMCallProtocol.OPENAI_CHAT_COMPLETIONS:
        strict = [False if value is None else value for value in strict]
    constraints = prefix_options(body, context.protocol)
    return canonical([context.session_id, context.turn_id, context.scope_id,
                      str(context.protocol), context.upstream_protocol,
                      body.get("model"), tools, strict, constraints, role, agent_id,
                      headers.get(llmcall.REQUEST_TYPE_HEADER, "unknown"),
                      (context.input_transform or {}).get("policy_sha256")])


def _sampling(body, provider, protocol):
    values = {target: body[key] for key, target in _SAMPLING.items() if key in body}
    if provider is not None:
        # Other explicit proxy options override the prepared request. The output
        # budget is a default before conversion-target removals; absent backend
        # defaults remain unknown.
        values.update({target: provider.extra_body[key] for key, target in _SAMPLING.items()
                       if key in provider.extra_body})
        values.update({_SAMPLING.get(key, key): value for key, value in vars(provider.generation).items()
                       if value is not None and key != "max_completion_tokens"})
        budget = {key: body[key] for key in ("max_tokens", "max_completion_tokens", "max_output_tokens")
                  if key in body}
        target = {LLMCallProtocol.ANTHROPIC_MESSAGES: "max_tokens",
                  LLMCallProtocol.OPENAI_RESPONSES: "max_output_tokens"}.get(provider.protocol, "max_completion_tokens")
        if budget and protocol != provider.protocol:
            budget = {target: next(reversed(budget.values()))}
        if not budget and provider.generation.max_completion_tokens is not None:
            budget[target] = provider.generation.max_completion_tokens
        for field in provider.drop_params:
            budget.pop(field, None)
        values.pop("max_completion_tokens", None)
        if budget:
            values["max_completion_tokens"] = next(reversed(budget.values()))
    return {key: value for key, value in values.items() if value is not None}


def _termination(call, report):
    """Per-call diagnostic summary for the audit log, outside the SFT schema."""
    if report is None:
        return {"outcome": "unknown"}
    result = {"outcome": report.outcome, "upstream_complete": report.upstream_complete,
              "cleanup": report.cleanup}
    if report.sse_interrupted:
        result["sse_interrupted"] = True
    if len(report.finish_reasons) == 1:
        result["finish_reason"] = report.finish_reasons[0][1]
    # Native Responses reports a status; retain its more specific reason when
    # present in the captured response. Never infer one from partial text.
    if call is not None and result.get("finish_reason") == "incomplete":
        for event in reversed(call.response_messages):
            raw = event if isinstance(event, dict) else event.model_dump(mode="json", exclude_unset=True)
            response = raw.get("response", raw)
            details = response.get("incomplete_details") if isinstance(response, dict) else None
            if isinstance(details, dict) and isinstance(details.get("reason"), str):
                result["finish_reason"] = details["reason"]
                break
    errors = list(dict.fromkeys(error.code for error in (*report.errors, *report.cleanup_errors)))
    if errors:
        result["error_codes"] = errors
    return result


def _attempt_report(call, report):
    if report is not None:
        for attempt in report.attempt_reports:
            if attempt.attempt == call.context.attempt:
                final = attempt.attempt == report.upstream_attempts
                return replace(report, outcome=attempt.outcome, upstream_complete=attempt.upstream_complete,
                               finish_reasons=attempt.finish_reasons, errors=attempt.errors,
                               cleanup=report.cleanup if final else "complete",
                               cleanup_errors=report.cleanup_errors if final else (),
                               sse_interrupted=final and report.sse_interrupted)
    if report is not None and 0 < call.context.attempt < report.upstream_attempts:
        errors = report.upstream_attempt_errors[call.context.attempt - 1:call.context.attempt]
        return replace(report, outcome="failed", upstream_complete=False, finish_reasons=(), errors=errors,
                       cleanup="complete", cleanup_errors=(), sse_interrupted=False)
    return report


@dataclass
class _Call:
    observed: object
    history: list
    output: list
    tools: list
    model: str
    response_model: str | None
    space: str
    complete: bool
    auxiliary: bool
    compacted: bool
    termination: dict
    source_output: list
    finish_evidence: dict
    audit: dict


def _replayable_finish(call, capture, report, reason):
    if reason in {FinishReason.STOP, FinishReason.TOOL_CALLS, FinishReason.STOP_SEQUENCE}:
        return True
    # A complete Chat stop can be replayed even when its specific stop sequence is unknown.
    return (reason is FinishReason.UNKNOWN and call.context.protocol == LLMCallProtocol.OPENAI_CHAT_COMPLETIONS
            and not capture.inconsistent and capture.reasons == {"stop"}
            and report.finish_reasons in ((), ((0, "stop"),)))


def _project_generation(call, capture, report, source_output, *, summary_as_cot):
    generation = generation_message(source_output)
    output = public_messages(generation, summary_as_cot=summary_as_cot)
    reason = finish_reason(call, capture, report, bool(output and output[0].get("tool_calls")))
    complete = bool(report and report.outcome == "succeeded" and report.upstream_complete
                    and report.cleanup == "complete" and source_output
                    and _replayable_finish(call, capture, report, reason))
    if output:
        has_hidden_reasoning = generation[0].get("_reasoning_summary") or any(
            message.get("_reasoning_state") for message in source_output)
        supervised = complete and (bool(output[0].get("reasoning_content")) or not has_hidden_reasoning)
        output[0].update(mask=int(supervised), finish_reason=reason.value)
    return output, complete, reason


def _project(call, report, capture, predecessor, *, summary_as_cot):
    history, source_output, tools, response_model = normalize(
        call, capture,
        response_prefix=predecessor.history + predecessor.source_output if predecessor else None)
    if not history:
        raise Unrepresentable("empty context")
    output, complete, reason = _project_generation(
        call, capture, report, source_output, summary_as_cot=summary_as_cot)
    for message in history:
        if message["role"] == "assistant":
            message["finish_reason"] = FinishReason.UNKNOWN.value
    validate_tools(history + output, tools)
    model = response_model or call.request_messages.get("model")
    if not isinstance(model, str) or not model:
        raise Unrepresentable("missing model identity")
    return _Call(call, history, output, tools, model, response_model, _space(call, tools), complete,
                 call.context.request_headers.get(llmcall.REQUEST_TYPE_HEADER) in {"compaction", "auxiliary"},
                 bool(call.context.request_headers.get(llmcall.CONTEXT_COMPACTED_HEADER)),
                 _termination(call, report), source_output,
                 {"protocol": call.context.protocol.value, "raw_reasons": sorted(capture.reasons),
                  "consistent": not capture.inconsistent and len(capture.reasons) <= 1,
                  "terminal_observed": capture.terminal,
                  "finish_reason": reason.value}, reasoning_audit(call, capture))


@dataclass(frozen=True)
class _Retry:
    index: int
    inferred: bool = False


def _retry_successors(calls):
    requests = {}
    for index, call in enumerate(calls):
        context = call.context
        scope = (context.session_id, context.turn_id, context.scope_id)
        requests.setdefault((*scope, context.request_id), []).append(index)

    successors, inferred = {}, {}
    for (*scope, _), attempts in requests.items():
        for first, second in zip(attempts, attempts[1:]):
            if 0 < calls[first].context.attempt < calls[second].context.attempt:
                successors.setdefault(first, []).append(_Retry(second))
        context = calls[attempts[0]].context
        retry_of = context.request_headers.get(RETRY_OF_HEADER)
        previous = requests.get((*scope, retry_of or context.preceding_interrupted_request_id))
        if previous and previous[-1] < attempts[0]:
            if retry_of:
                successors.setdefault(previous[-1], []).append(_Retry(attempts[0]))
            elif previous[-1] + 1 == attempts[0]:
                inferred[previous[-1]] = _Retry(attempts[0], inferred=True)
    for index, retry in inferred.items():
        successors.setdefault(index, [retry])
    return successors


def _same_retry_request(item, successor):
    old, new = item.observed, successor.observed
    return (old.response_seq < new.request_seq and item.compacted == successor.compacted
            and canonical({key: value for key, value in old.request_messages.items() if key != "stream"})
            == canonical({key: value for key, value in new.request_messages.items() if key != "stream"})
            and item.space == successor.space)


def _retry_recoveries(calls, projected):
    """Resolve unambiguous attempt chains for retention and audit."""
    successors = _retry_successors(calls)
    recovered = {}
    for index in reversed(range(len(calls))):
        item = projected.get(index)
        following = successors.get(index, ())
        if (item is None or len(following) != 1
                or item.termination.get("outcome") not in {"failed", "cancelled", "disconnected"}
                or item.termination.get("upstream_complete") is not False):
            continue
        if item.output and (not item.observed.context.streaming
                            or item.finish_evidence["finish_reason"] != FinishReason.INTERRUPTED.value):
            continue
        retry, = following
        successor = projected.get(retry.index)
        if successor is None or not _same_retry_request(item, successor):
            continue
        recovery = _Retry(retry.index) if successor.complete else recovered.get(retry.index)
        if recovery is None:
            continue
        if retry.inferred:
            # The adjacent request itself must succeed. Its physical attempts must
            # be contiguous so no other call can move the original segment tail.
            request_id = successor.observed.context.request_id
            if any(call.context.request_id != request_id for call in calls[retry.index:recovery.index + 1]):
                continue
            recovery = _Retry(recovery.index, inferred=True)
        recovered[index] = recovery
    return recovered


def _without_segment(item, recovery, *, inferred=False):
    context = item.observed.context
    detail = ("no_generation" if not item.output else "retry_recovered" if recovery else "sse_interrupted")
    return {"request_id": context.request_id, "attempt": context.attempt, "reason": "not_exported",
            "detail": detail,
            "termination": item.termination, "finish_evidence": item.finish_evidence,
            **({"recovered_by": {"request_id": recovery.request_id, "attempt": recovery.attempt}}
               if recovery else {}),
            **({"retry_inferred": True} if inferred else {}),
            **({"input_transform": deepcopy(dict(context.input_transform))} if context.input_transform else {}),
            **item.audit}


def _not_exported(call, report, detail):
    return {"request_id": call.context.request_id, "attempt": call.context.attempt,
            "reason": "not_exported", "detail": detail, "termination": _termination(None, report)}


def _response_key(call, response_id):
    context = call.context
    return context.session_id, context.turn_id, context.scope_id, context.protocol, response_id


def _reference_predecessor(call, capture, responses):
    body = call.request_messages
    reference = body.get("previous_response_id")
    if not reference:
        return None
    if (call.context.protocol != LLMCallProtocol.OPENAI_RESPONSES or not isinstance(reference, str)
            or reference != capture.previous_response_id):
        raise Unrepresentable("context_unresolved")
    candidates = responses.get(_response_key(call, reference), ())
    if len(candidates) != 1:
        raise Unrepresentable("context_unresolved")
    predecessor, = candidates
    previous = predecessor.observed.request_messages
    if (predecessor.observed.response_seq >= call.request_seq
            or previous.get("instructions") != body.get("instructions")
            or any(request.get("truncation") not in (None, "disabled") or request.get("context_management")
                   for request in (previous, body))):
        raise Unrepresentable("context_unresolved")
    return predecessor


def _project_attempts(calls, reports, *, summary_as_cot):
    projected, rejected, responses = {}, {}, {}
    for index, call in enumerate(calls):
        report = _attempt_report(call, reports.get(call.context.request_id))
        try:
            capture = capture_response(call)
            predecessor = _reference_predecessor(call, capture, responses)
            item = _project(call, report, capture, predecessor, summary_as_cot=summary_as_cot)
            if predecessor and (predecessor.space != item.space
                                or (predecessor.response_model and item.response_model
                                    and predecessor.response_model != item.response_model)):
                raise Unrepresentable("context_unresolved")
            if predecessor:
                item.audit["referenced_request_id"] = predecessor.observed.context.request_id
            projected[index] = item
            if item.complete and isinstance(capture.response_id, str) and capture.response_id:
                responses.setdefault(_response_key(call, capture.response_id), []).append(item)
        except _EXPORT_ERRORS as exc:
            rejected[index] = _not_exported(call, report, str(exc))
    return projected, rejected


class _Builder:
    def __init__(self, metadata, harness, first_id, provider, *, summary_as_cot):
        self.metadata, self.harness, self.first_id = metadata, harness, first_id
        self.provider = provider
        self.summary_as_cot = summary_as_cot
        self.segments, self.decisions = [], []
        self.index, self.tails, self.rewrites = {}, {}, {}
        self.response_models = {}

    def is_tail(self, predecessor):
        return predecessor is not None and self.tails[id(predecessor.segment)] == predecessor.call.context.request_id

    def can_resume(self, item):
        predecessor, _, _ = self.predecessor(item)
        return self.is_tail(predecessor)

    def model_matches(self, item, endpoint):
        # A response with no model may inherit the segment's identity. Keep that
        # identity across later omissions so they cannot join different models.
        observed = self.response_models.get(id(endpoint.segment))
        return observed is None or item.response_model is None or observed == item.response_model

    def predecessor(self, item):
        if not item.compacted and not item.auxiliary:
            for length, key in reversed(list(enumerate(_prefixes(item.history), 1))):
                candidates = [(endpoint, False) for endpoint in self.index.get((item.space, key), ())
                              if endpoint.length == length
                              and endpoint.call.response_seq < item.observed.request_seq
                              and self.model_matches(item, endpoint)
                              and _same_messages(endpoint.source, item.history[:length])]
                if item.complete and len(item.history) > length:
                    candidates.extend((endpoint, True) for endpoint in self.rewrites.get((item.space, key), ())
                        if endpoint.length == length + endpoint.output_length
                        and len(item.history) >= endpoint.length
                        and self.tails[id(endpoint.segment)] == endpoint.call.context.request_id
                        and endpoint.call.response_seq < item.observed.request_seq
                        and self.model_matches(item, endpoint)
                        and not any(message["role"] == "assistant" for message in item.history[endpoint.length:])
                        and _same_messages(endpoint.source[:length], item.history[:length])
                        and self.rewritten(endpoint, item.history[length:endpoint.length]))
                if candidates:
                    return (*candidates[0], False) if len(candidates) == 1 else (None, False, True)
        return None, False, False

    @staticmethod
    def rewritten(endpoint, incoming):
        try:
            original = endpoint.source[-endpoint.output_length:]
            for key in ("_phase", "_reasoning_state"):
                if [message.get(key) for message in original] != [message.get(key) for message in incoming]:
                    return False
            previous = generation_message(original)
            folded = generation_message(incoming)
            return bool(previous and folded and _arguments_rewritten(previous[0], folded[0]))
        except Unrepresentable:
            return False

    def rollback(self, item, endpoint):
        """Drop only the unconsumed tail target; keep its raw call available for audit."""
        removed = endpoint.segment["messages"].pop()
        endpoint.decision.update(supervised=False, exclusion_reason="tail_rewritten",
                                 rewritten_by=item.observed.context.request_id,
                                 excluded_tool_calls=len(removed["tool_calls"]))
        # Its old output is no longer a prefix of this segment. Earlier endpoints
        # remain valid; a later return to the discarded output must start a new branch.
        key = (item.space, endpoint.key)
        self.index[key] = [candidate for candidate in self.index[key] if candidate is not endpoint]

    def new_segment(self, item, history, predecessor, ambiguous):
        subagent = item.observed.context.request_headers.get(llmcall.AGENT_ROLE_HEADER) == "subagent"
        reason = ("compaction" if item.compacted else "auxiliary" if item.auxiliary else
                  "ambiguous_prefix" if ambiguous else "fork" if predecessor else
                  "subagent_spawn" if subagent else
                  "initial" if not self.segments and self.first_id == 0 else "prefix_mismatch")
        segment = {"messages": history + item.output, "tools": item.tools, "metadata": {
            "source_id": self.metadata["source_id"], "rollout_id": self.metadata["rollout_id"],
            "segment_id": self.first_id + len(self.segments), "segment_type": "sub" if subagent else "main",
            "parent_segment_id": predecessor.segment["metadata"]["segment_id"] if predecessor else
                                 None if reason == "initial" else -1,
            "segment_reason": {"compaction": "compaction", "subagent_spawn": "subagent_spawn",
                               "initial": "initial", "fork": "continuation"}.get(reason, "other"),
            "schema_version": SCHEMA_VERSION, "model": {"name": item.model}, "harness": {"name": self.harness}}}
        self.segments.append(segment)
        context = item.observed.context
        protocol = (context.protocol.value if context.attempt else {
            "chat_completions": LLMCallProtocol.OPENAI_CHAT_COMPLETIONS.value,
            "messages": LLMCallProtocol.ANTHROPIC_MESSAGES.value,
            "responses": LLMCallProtocol.OPENAI_RESPONSES.value,
        }.get(context.upstream_protocol, context.upstream_protocol))
        if protocol in {p.value for p in LLMCallProtocol}:
            segment["metadata"]["model"]["upstream_protocol"] = protocol
        return segment, reason

    def add(self, item):
        predecessor, rollback, ambiguous = self.predecessor(item)
        append = item.complete and self.is_tail(predecessor)
        if not item.output and not append:
            return False
        source = deepcopy(item.history + item.source_output)
        history, prefix = item.history, []
        if predecessor is not None:
            # Match on native item boundaries; export on proven generation boundaries.
            history = history[predecessor.length:]
            if rollback:
                replay, = generation_message(item.history[predecessor.length - predecessor.output_length:
                                                           predecessor.length])
                replay["finish_reason"] = FinishReason.UNKNOWN.value
                history = [replay, *history]
            elif not append:
                prefix = deepcopy(predecessor.segment["messages"][:predecessor.exported_length])
                for message in prefix:
                    message["mask"] = 0
        # The matching view includes opaque items that have no public message representation.
        history = prefix + public_messages(history, summary_as_cot=self.summary_as_cot)
        if append:
            segment, reason = predecessor.segment, "tail_rewrite" if rollback else "prefix_match"
            if rollback:
                self.rollback(item, predecessor)
            segment["messages"].extend(history + item.output)
        else:
            if not item.complete and self.is_tail(predecessor):
                # Historical endpoints remain available for forks.
                self.tails[id(predecessor.segment)] = None
            segment, reason = self.new_segment(item, history, predecessor, ambiguous)
        self.response_models[id(segment)] = item.response_model or self.response_models.get(id(segment))
        segment["metadata"]["model"]["name"] = self.response_models[id(segment)] or item.model
        self.tails[id(segment)] = item.observed.context.request_id
        headers = item.observed.context.request_headers
        self.decisions.append({"request_id": item.observed.context.request_id,
                               "attempt": item.observed.context.attempt,
                               "segment_id": segment["metadata"]["segment_id"], "reason": reason,
                               "message_range": [len(segment["messages"]) - len(item.output), len(segment["messages"])],
                               "supervised": bool(item.output and item.output[0]["mask"]),
                               "sampling_params": _sampling(item.observed.request_messages,
                                                            None if item.observed.context.attempt else self.provider,
                                                            item.observed.context.protocol),
                               "termination": item.termination,
                               "finish_evidence": item.finish_evidence,
                               "agent_id": headers.get(llmcall.AGENT_ID_HEADER),
                               **{name: headers[header] for name, header in (
                                   ("request_type", llmcall.REQUEST_TYPE_HEADER),
                                   ("agent_role", llmcall.AGENT_ROLE_HEADER),
                                   ("parent_agent_id", llmcall.PARENT_AGENT_ID_HEADER),
                                   ("agent_type", llmcall.AGENT_TYPE_HEADER),
                               ) if header in headers}})
        if item.observed.context.input_transform is not None:
            self.decisions[-1]["input_transform"] = deepcopy(dict(item.observed.context.input_transform))
        self.decisions[-1].update(item.audit)
        if item.complete:
            self._register_endpoint(item, segment, source)
        return True

    def _register_endpoint(self, item, segment, source):
        keys = list(_prefixes(source))
        endpoint = _Endpoint(item.observed, segment, len(source), keys[-1], self.decisions[-1],
                             source, len(segment["messages"]), len(item.source_output))
        self.index.setdefault((item.space, keys[-1]), []).append(endpoint)
        if (item.output and item.finish_evidence["finish_reason"] in _REWRITE_FINISH_REASONS
                and item.output[0].get("tool_calls")):
            self.rewrites.setdefault((item.space, keys[-len(item.source_output) - 1]), []).append(endpoint)

    def finish(self):
        sampling = {}
        for decision in self.decisions:
            if decision.get("supervised"):
                sampling.setdefault(decision["segment_id"], []).append(decision["sampling_params"])
        for segment in self.segments:
            configs = sampling.get(segment["metadata"]["segment_id"], [])
            common = {key: value for key, value in configs[0].items()
                      if all(key in config and config[key] == value for config in configs)} if configs else {}
            if common:
                segment["metadata"]["model"]["sampling_params"] = common
        return self.segments, self.decisions

    def consume_turn(self, calls, reports):
        projected, rejected = _project_attempts(calls, reports, summary_as_cot=self.summary_as_cot)
        recovered = _retry_recoveries(calls, projected)
        for index, call in enumerate(calls):
            item = projected.get(index)
            recovery = recovered.get(index)
            if recovery is not None and recovery.inferred and not self.can_resume(projected[recovery.index]):
                recovery = None
            if item is None:
                self.decisions.append(rejected[index])
            elif recovery is not None or item.termination.get("sse_interrupted"):
                self.decisions.append(_without_segment(item, calls[recovery.index].context if recovery else None,
                                                       inferred=bool(recovery and recovery.inferred)))
            else:
                try:
                    if not self.add(item):
                        self.decisions.append(_without_segment(item, None))
                except _EXPORT_ERRORS as exc:
                    self.decisions.append(_not_exported(
                        call, _attempt_report(call, reports.get(call.context.request_id)), str(exc)))


def build_segments(calls, reports, metadata, harness, *, first_id=0, provider=None, summary_as_cot=False):
    """Build sft_segment output and per-call decisions; no persistent merge index.

    Owned, complete visible generations can receive a supervision recommendation.
    Attempts without a visible generation can still supply observed input at a proven tail.
    Confirmed SSE interruptions
    and interrupted generations recovered by a proven retry are audit only.
    Only complete, causally earlier outputs can be predecessors. Equal longest
    candidates remain ambiguous. An internal endpoint forks instead of rewriting
    previously supervised messages. A tool-argument rewrite of an unconsumed tail
    replaces that target with observed, masked context. Retained generations
    have at most one supervision owner; excluded originals stay in the audit.
    Message policies are compared using the effective upstream history. Matching
    message prefixes does not establish token or provider cache equivalence.
    """
    state = _Builder(metadata, harness, first_id, provider, summary_as_cot=summary_as_cot)
    state.consume_turn(tuple(calls), reports)
    return state.finish()


async def write_turn(runtime, report):
    """Publish once capture is settled, even if finished resource cleanup failed."""
    store = runtime.model_proxy.artifacts
    turn_id = runtime.execution.turn_id
    if not store.config.trajectory_enabled:
        if report and report.drained:
            store.release_turn(turn_id)
        return
    path = store.root / "trajectories" / f"{turn_id}.jsonl"
    settled = report is not None and (report.drained or (
        getattr(report, "admission_open", True) is False and getattr(report, "inflight", None) == 0))
    if not settled:
        store.event("trajectory_pending", turn_id=turn_id, reason="scope_not_settled")
        return
    calls = await runtime.trajectory_storage.snapshot(turn_id=turn_id)

    def publish():
        with store.lock:
            if path.exists():
                return None
            segments, decisions = build_segments(calls, {r.request_id: r for r in report.requests},
                                                runtime.harness.context.metadata, runtime.harness.id,
                                                first_id=store.next_segment_id,
                                                provider=runtime.model_proxy.config.provider,
                                                summary_as_cot=store.config.summary_as_cot)
            harness_version = store.run["startup"].get("harness_version")
            if harness_version is not None:
                for segment in segments:
                    segment["metadata"]["harness"]["version"] = harness_version
            observed = {call.context.request_id for call in calls}
            decisions.extend({"request_id": item.request_id, "reason": "not_exported",
                              "detail": "request_not_observed", "termination": _termination(None, item)}
                             for item in report.requests if item.request_id not in observed)
            for decision in decisions:
                if decision.get("projection_omissions") or decision.get("reasoning_summary_sources"):
                    store.retain_call(decision["request_id"], reason="trajectory_reasoning_projection")
                if reference := decision.get("referenced_request_id"):
                    store.retain_call(reference, reason="trajectory_response_reference")
                    store.retain_call(decision["request_id"], reason="trajectory_response_reference")
                if decision["reason"] == "not_exported":
                    store.retain_call(decision["request_id"], reason="trajectory_not_exported")
                elif decision.get("exclusion_reason") == "tail_rewritten":
                    store.retain_call(decision["request_id"], reason="trajectory_rewrite")
                elif decision["finish_evidence"]["finish_reason"] == FinishReason.UNKNOWN:
                    store.retain_call(decision["request_id"], reason="trajectory_unknown_finish")
            lines = (json.dumps(item, ensure_ascii=False, allow_nan=False) + "\n" for item in segments)
            atomic_text(path, "".join(lines))
            try:
                entries = publish_index(store, path, turn_id, segments, decisions)
            except Exception:
                path.unlink()
                raise
            store.next_segment_id += len(segments)
            for decision in decisions:
                store.event("trajectory_call", turn_id=turn_id, **decision)
            store.event("trajectory_committed", turn_id=turn_id, segments=len(segments), calls=len(decisions),
                        path=str(path.relative_to(store.root)))
            return entries

    entries = await asyncio.to_thread(publish)
    if entries is None:
        return
    store.release_turn(turn_id)
    telemetry = getattr(getattr(runtime.model_proxy, "proxy", None), "telemetry", None)
    if telemetry is not None:
        telemetry.trajectory_summary(turn_id, entries)


def finalize_trajectories(root, destination, *, finish_status, usage=None):
    """Upper-controller export: copy raw segments, attach one final rollout verdict.

    The optional usage is the complete aggregate across every attempt for this
    source/rollout, including attempts outside the exported supervision targets.
    Capture files are immutable. Legacy call diagnostics are omitted from the
    training copy. Consumers must deduplicate rollout-level metrics.
    """
    allowed = {"completed", "max_tokens", "max_turns", "context_limit", "timeout", "cancelled", "model_error",
               "tool_error", "harness_error", "invalid_output", "failed", "unknown"}
    if finish_status not in allowed:
        raise ValueError("Invalid rollout finish_status")
    root, destination = Path(root), Path(destination)
    if destination.exists() or destination.resolve().is_relative_to((root / "trajectories").resolve()):
        raise ValueError("Export to a new file outside raw trajectories")
    final_usage = rollout_usage(usage) if usage is not None else None
    segments = []
    for path in (root / "trajectories").glob("*.jsonl"):
        with path.open(encoding="utf-8", newline="\n") as source:
            for line in source:
                segment = json.loads(line)
                segment["metadata"].pop("termination", None)
                segment["metadata"]["finish_status"] = finish_status
                if final_usage is not None:
                    segment["metadata"]["rollout_usage"] = final_usage
                segments.append(segment)
    segments.sort(key=lambda item: item["metadata"]["segment_id"])
    atomic_text(destination, "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in segments))
    return destination
