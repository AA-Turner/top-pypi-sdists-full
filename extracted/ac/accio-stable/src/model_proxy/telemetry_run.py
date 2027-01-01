"""Flat Turn traces with durable, batched OTLP export for unified run artifacts."""

from __future__ import annotations

import asyncio
from dataclasses import asdict
import gzip
import hashlib
import json
import logging
from urllib.parse import quote
from secrets import token_hex
import time

import httpx2

from model_proxy.artifacts import atomic_json
from model_proxy.network import create_http_client
from model_proxy.telemetry import _attribute, _acknowledgement
from model_proxy.telemetry_payload import ResponseCapture, request_input
from model_proxy.telemetry_presentation import TurnPresentation, attribution
from model_proxy.types.endpoint import ModelEndpoint
from model_proxy.types.telemetry import ExportState, LangfuseExportError
from model_proxy.usage import langfuse_usage, normalize_usage


def _identity(value, length=32):
    return hashlib.sha256(value.encode()).hexdigest()[:length]


class RunExporter:
    """Run = Session; Turn = Trace; only attributed sub-agents add one grouping level.

    Span IDs are immutable. An ambiguous send is retained for inspection, not
    blindly retried: Langfuse v4 ingestion does not deduplicate repeated spans.
    """

    def __init__(self, config, artifacts):
        self.config = config
        self.client = create_http_client(
            auth=(config.langfuse.public_key, config.langfuse.secret_key),
            base_url=config.langfuse.base_url.rstrip("/") + "/",
            timeout=httpx2.Timeout(10, connect=2), follow_redirects=False)
        self.worker = None
        self.closed = False
        self.project_id = None
        self.last_error = None
        self.calls = 0
        self.artifacts = artifacts
        self.directory = artifacts.root / ".pending/exports"
        self.turns = {}
        self.settlements = set()
        self.media_worker = None
        self.turn_count = 0
        self.agents = {}
        self.session_id = config.metadata.get("observation_session_id") or artifacts.session_id

    @property
    def session_url(self):
        if self.project_id is None:
            return None
        base = str(self.client.base_url).rstrip("/")
        return f"{base}/project/{quote(self.project_id, safe='')}/sessions/{quote(self.session_id, safe='')}"

    async def start(self):
        if self.closed:
            return
        try:
            response = await self.client.get("api/public/projects", timeout=2)
            response.raise_for_status()
            project_id = response.json()["data"][0]["id"]
            if not isinstance(project_id, str) or not project_id:
                raise ValueError("Missing Langfuse project ID")
            self.project_id = project_id
        except Exception:
            self.last_error = LangfuseExportError.PROJECT_LOOKUP_FAILED
            logging.getLogger(__name__).warning(
                "Langfuse project lookup failed: session_id=%s", self.artifacts.session_id)
        # Shutdown may finish while project lookup is in flight.
        if self.closed:
            return
        self.worker = asyncio.create_task(self._run())
        self.media_worker = asyncio.create_task(self._media_loop())
        if self.project_id:
            self.artifacts.checkpoint(langfuse={"project_id": self.project_id,
                "session_id": self.session_id,
                "session_url": self.session_url})

    def begin_turn(self, turn_id, prompt=None, *, name=None):
        if turn_id in self.turns:
            return self.turns[turn_id]
        self.turn_count += 1
        label = self.config.metadata.get("display_name")
        display_name = name or ((label + " · ") if label else "") + f"turn {self.turn_count:03d}"
        turn = {"turn_id": turn_id, "trace_id": _identity(self.artifacts.session_id + "/" + turn_id),
                "turn_index": self.turn_count,
                "root_id": token_hex(8), "name": display_name,
                "display_purpose": name is None, "presentation": TurnPresentation(),
                "started": time.time_ns(), "prompt": prompt, "errors": [], "finished": False,
                "context_id": token_hex(8), "log_offsets": {
                    path.name: path.stat().st_size
                    for path in (self.artifacts.root / "logs").glob("*") if path.is_file()}}
        self.turns[turn_id] = turn
        self.emit(turn, "turn.started", "event",
                  metadata={"status": "started"})
        return turn

    def emit(self, turn, name, kind, *, started=None, span_id=None, metadata=None,
             input_value=None, output_value=None, extra=None, error=False, media=None, ended=None, parent_id=None):
        attributes = {"session.id": self.session_id, "langfuse.trace.name": turn["name"],
                      "langfuse.trace.tags": ["stable"], "langfuse.environment": self.config.langfuse.environment,
                      "langfuse.observation.type": kind, "langfuse.observation.level": "ERROR" if error else "DEFAULT"}
        attributes.update({f"langfuse.observation.metadata.{key}": json.dumps(value, ensure_ascii=False, default=str)
                           for key, value in {**dict(self.config.metadata),
                                              "session_id": self.artifacts.session_id,
                                              "turn_id": turn["turn_id"], "turn_index": turn["turn_index"],
                                              "harness": self.artifacts.run["startup"].get("harness_id"),
                                              **(metadata or {})}.items()
                           if value is not None})
        if input_value is not None:
            attributes["langfuse.observation.input"] = json.dumps(input_value, ensure_ascii=False)
        if output_value is not None:
            attributes["langfuse.observation.output"] = json.dumps(output_value, ensure_ascii=False)
        if extra:
            attributes.update(extra)
        self.enqueue({"traceId": turn["trace_id"], "spanId": span_id or token_hex(8), "name": name, "kind": 1,
                "startTimeUnixNano": str(started or time.time_ns()), "endTimeUnixNano": str(ended or time.time_ns()),
                "attributes": [_attribute(*item) for item in attributes.items() if item[1] is not None],
                "status": {"code": 2 if error else 0},
                **({"parentSpanId": parent_id or turn["root_id"]} if span_id != turn["root_id"] else {})}, media)

    def begin(self, record, request):
        if record.endpoint == ModelEndpoint.MODELS or self.closed:
            return
        self.calls += 1
        turn_id = record.scope.turn_id if record.scope else record.report.request_id
        turn = self.begin_turn(turn_id, name=None if record.scope else f"call {self.calls:03d}")
        record.captures.telemetry = _RunRequest(self, record, turn, self.calls)

    def trace_context(self, record):
        trace_id = record.captures.telemetry.turn["trace_id"]
        url = f"{str(self.client.base_url).rstrip('/')}/project/{self.project_id}/traces/{trace_id}"
        return trace_id, url if self.project_id else None

    def agent_label(self, identity, role):
        """Keep native IDs in metadata and short run-local names in the tree."""
        if role == "main":
            return "main"
        if role == "subagent" and identity:
            return self.agents.setdefault(identity, f"sub-{len(self.agents) + 1}")
        return role

    def error(self, turn, error, **context):
        error_id = token_hex(8)
        facts = {"error_id": error_id, "context_observation_id": turn["context_id"],
                 "error": asdict(error) if hasattr(error, "__dataclass_fields__") else error, **context}
        turn["errors"].append(facts)
        self.artifacts.event("stable.error", turn_id=turn["turn_id"], **facts)
        self.emit(turn, "stable.error", "event", metadata=facts, output_value=facts["error"], error=True,
                  extra={"langfuse.observation.status_message": str(facts["error"].get("message", "failed"))})
        return error_id

    def trajectory_summary(self, turn_id, segments):
        turn = self.turns[turn_id]
        url = self.config.metadata.get("inspector_url")
        self.emit(turn, "trajectory.segments", "event", metadata={
            "source_id": self.config.metadata.get("source_id"), "rollout_id": self.config.metadata.get("rollout_id"),
            "inspector_url": url, "mask_semantics": "1: generation owned by this segment; 0: context",
            "segments": segments}, output_value=(f"[Open trajectory in ARE Inspector]({url})\n\n" if url else "") +
            "\n".join(f"Segment {s['segment_id']} · {s['segment_reason']} · parent={s['parent_segment_id']} · "
                      f"mask=1: {s['generated_messages']}/{s['messages']} · "
                      f"reasoning: {s['reasoning_characters']} chars"
                      for s in segments))

    def generation_link(self, turn, request_id, attempt):
        observation_id = token_hex(8)
        if self.config.scoped and self.artifacts.config.trajectory_enabled:
            trace_id = turn["trace_id"]
            url = (f"{str(self.client.base_url).rstrip('/')}/project/{self.project_id}/traces/{trace_id}"
                   f"?observation={observation_id}") if self.project_id else None
            self.artifacts.call_links.setdefault(turn["turn_id"], {})[(request_id, attempt)] = {
                "trace_id": trace_id, "observation_id": observation_id, "langfuse_url": url}
        return observation_id

    async def finish_turn(self, turn_id, *, error=None, output=None):
        turn = self.turns.get(turn_id) or self.begin_turn(turn_id)
        if turn["finished"]:
            return
        if error is not None and not turn["errors"]:
            self.error(turn, error)
        turn["finished"] = True
        presentation = turn["presentation"]
        preview, source = presentation.preview()
        # v4 copies trace attributes onto immutable observations: keep the trace
        # name fixed; only the completed root can know the whole Turn's purpose.
        root_name = turn["name"] + (" · " + presentation.purpose if turn["display_purpose"] else "")
        for group in presentation.groups.values():
            self.emit(turn, group["name"], "agent", span_id=group["span_id"], started=group["started"],
                      ended=group["ended"], metadata={**group["metadata"], "attempts": group["attempts"],
                                                    "timing_scope": "observed_model_calls"})
        failure = asdict(error) if hasattr(error, "__dataclass_fields__") else error
        status = "failed" if error else "completed"
        self.emit(turn, root_name, "span", started=turn["started"], span_id=turn["root_id"],
                  input_value=turn["prompt"], output_value=output if output is not None else preview,
                  metadata={"error_count": len(turn["errors"]), "status": status, "error": failure,
                            "purpose": presentation.purpose, "request_types": sorted(presentation.request_types),
                            **(source if output is None else {})},
                  extra={"langfuse.observation.status_message": status})
        presentation.candidates.clear()
        if turn["errors"]:
            from model_proxy.telemetry_media import queue_error_context
            await asyncio.to_thread(queue_error_context, self, turn)

    def enqueue(self, span, media=None):
        if self.closed:
            return
        try:
            # Enqueue the complete immutable copy before successful HTTP is deleted.
            from model_proxy.telemetry_media import prepare_envelope
            envelope = prepare_envelope(self, span)
            envelope["media"].extend(media or [])
            atomic_json(self.directory / f"{span['spanId']}.pending.json", envelope)
        except (OSError, ValueError, TypeError) as exc:
            self.artifacts.fail(exc)
            self.last_error = LangfuseExportError.EXPORT_FAILED

    async def _run(self):
        while True:
            try:
                await self._send_batch()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                self.artifacts.event("langfuse_export_failed", exception_type=type(exc).__name__, message=str(exc))
                self.last_error = LangfuseExportError.EXPORT_FAILED
            await asyncio.sleep(1)

    async def _send_batch(self):
        paths, spans, size = [], [], 0
        for path in sorted(self.directory.glob("*.pending.json")):
            envelope = json.loads(path.read_text())
            if envelope.get("media") and not envelope.get("media_ready"):
                continue
            raw_size = path.stat().st_size
            if paths and (size + raw_size > 4 * 1024 * 1024 or len(paths) >= 32):
                break
            paths.append(path)
            spans.append(envelope["span"])
            size += raw_size
        if not paths:
            return
        await self._deliver(paths, spans, size)

    async def _media_loop(self):
        # Slow attachments must never delay live errors or ordinary generations.
        while True:
            for path in sorted(self.directory.glob("*.pending.json")):
                try:
                    envelope = json.loads(path.read_text())
                    if envelope.get("media") and not envelope.get("media_ready"):
                        await self._ready_envelope(path)
                except FileNotFoundError:
                    continue
                except Exception as exc:
                    self.artifacts.event("langfuse_media_pending", exception_type=type(exc).__name__, message=str(exc))
                    self.last_error = LangfuseExportError.EXPORT_FAILED
            await asyncio.sleep(1)

    async def _ready_envelope(self, path):
        from model_proxy.telemetry_media import resolve_media
        envelope = json.loads(path.read_text())
        if envelope.get("retry_at", 0) > time.time():
            return None
        try:
            if envelope.get("media"):
                await resolve_media(self, envelope)
            envelope["media_ready"] = True
            atomic_json(path, envelope)
            return envelope
        except (httpx2.HTTPError, OSError, ValueError) as exc:
            status = exc.response.status_code if isinstance(exc, httpx2.HTTPStatusError) else None
            self.artifacts.event("langfuse_media_pending", exception_type=type(exc).__name__, http_status=status)
            self.last_error = LangfuseExportError.EXPORT_FAILED
            envelope["retry_at"] = time.time() + 5
            atomic_json(path, envelope)
            if status is not None and 400 <= status < 500 and status != 429:
                path.replace(path.with_name(path.name.replace(".pending.json", ".rejected.json")))
            return None

    async def _deliver(self, paths, spans, size):
        paths = [path.replace(path.with_name(path.name.replace(".pending.json", ".sending.json")))
                 for path in paths]
        payload = {"resourceSpans": [{"resource": {"attributes": [_attribute("service.name", "stable")]},
                                     "scopeSpans": [{"scope": {"name": "stable"}, "spans": spans}]}]}
        state, facts = ExportState.UNKNOWN, {}
        try:
            content = gzip.compress(json.dumps(payload, ensure_ascii=False).encode(), compresslevel=3)
            response = await self.client.post("api/public/otel/v1/traces", content=content, headers={
                "Content-Type": "application/json", "Content-Encoding": "gzip", "x-langfuse-ingestion-version": "4"})
            state, facts = _acknowledgement(response)
        except (httpx2.ConnectError, httpx2.ConnectTimeout, httpx2.PoolTimeout) as exc:
            state, facts = ExportState.RETRY_WAIT, {"exception_type": type(exc).__name__, "message": str(exc)}
        except asyncio.CancelledError:
            raise
        except (httpx2.HTTPError, ValueError) as exc:
            facts = {"exception_type": type(exc).__name__, "message": str(exc)}
        finally:
            for path in paths:
                if state == ExportState.ACKNOWLEDGED:
                    envelope = json.loads(path.read_text())
                    path.unlink()
                    for item in envelope.get("media", []):
                        (self.artifacts.root / item["path"]).unlink(missing_ok=True)
                else:
                    suffix = "pending" if state == ExportState.RETRY_WAIT else state.value
                    path.replace(path.with_name(path.name.replace(".sending.json", f".{suffix}.json")))
            self.artifacts.event("langfuse_export", state=state.value, observations=len(paths),
                                 uncompressed_bytes=size, **facts)
            self.last_error = None if state == ExportState.ACKNOWLEDGED else LangfuseExportError.EXPORT_FAILED

    async def flush(self, timeout):
        """Allow an upstream owner to await pending exports before packaging a run."""
        try:
            async with asyncio.timeout(max(0, timeout)):
                while list(self.directory.glob("*.pending.json")) or list(self.directory.glob("*.sending.json")):
                    await asyncio.sleep(0.05)
            return True
        except TimeoutError:
            return False

    async def close(self, timeout):
        if self.closed:
            return
        if self.settlements:
            await asyncio.gather(*tuple(self.settlements), return_exceptions=True)
        for turn_id, turn in list(self.turns.items()):
            if not turn["finished"]:
                await self.finish_turn(turn_id)
        self.closed = True
        try:
            if not await self.flush(timeout):
                self.artifacts.event("langfuse_flush_incomplete", pending_directory=str(self.directory))
        finally:
            workers = [worker for worker in (self.worker, self.media_worker) if worker is not None]
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
            await self.client.aclose()
            self.artifacts.run.setdefault("langfuse", {})["remaining_exports"] = {
                state: len(list(self.directory.glob(f"*.{state}.json")))
                for state in ("pending", "unknown", "rejected", "sending")}
            self.artifacts.checkpoint()


class _RunRequest:
    def __init__(self, exporter, record, turn, call_index):
        self.exporter, self.record, self.turn = exporter, record, turn
        self.call_index, self.attempt, self.errors = call_index, None, []

    def start_attempt(self, body, _headers):
        self.attempt = {"started": time.time_ns(), "body": body, "capture": ResponseCapture()}
        facts = attribution(self.record.hook_headers)
        self.attempt["group"] = self.turn["presentation"].group(
            facts, self.exporter.agent_label(facts["agent_id"], facts["agent_role"]), self.attempt["started"])

    def response(self, payload, streaming):
        if self.attempt is not None:
            self.attempt["capture"].observe(payload, streaming)
            self.attempt["ended"] = time.time_ns()

    def finish_attempt(self, error=None, final=None):
        attempt, self.attempt = self.attempt, None
        if attempt is None:
            return
        report = self.record.report
        usage = self.record.captures.usage
        counts = normalize_usage(usage.raw, self.exporter.config.provider.protocol) if usage else {}
        facts = attribution(self.record.hook_headers)
        metadata = {"request_id": report.request_id, "call_index": self.call_index, "attempt": report.upstream_attempts,
                    **facts, "agent_label": self.exporter.agent_label(facts["agent_id"], facts["agent_role"]),
                    "upstream_status": report.upstream_status, "streaming": report.streaming,
                    "upstream_request_id": report.upstream_request_id,
                    "outcome": "succeeded" if report.upstream_complete else "failed" if error else report.outcome,
                    "tools": attempt["body"].get("tools", []), "raw_usage": usage.raw if usage else {},
                    "usage_complete": bool(report.upstream_complete and
                                           all(key in counts for key in ("input_tokens", "output_tokens"))),
                    **(final or {})}
        if error is not None:
            self.errors.append(error)
            metadata["error_id"] = self.exporter.error(self.turn, error, request_id=report.request_id,
                                                       attempt=report.upstream_attempts, agent_id=facts["agent_id"])
        parameters = {key: value for key, value in attempt["body"].items()
                      if key not in {"messages", "input", "system", "instructions", "tools", "model"}}
        name = f"call {self.call_index:03d}.{report.upstream_attempts}"
        if metadata["agent_label"] != "unknown":
            name += " · " + metadata["agent_label"]
        if metadata["request_type"] in {"compaction", "auxiliary"}:
            name += " · " + metadata["request_type"]
        ended = attempt.get("ended", time.time_ns()) if report.upstream_complete else time.time_ns()
        group = attempt["group"]
        if group is not None:
            group["ended"] = max(group["ended"], ended)
            group["attempts"] += 1
        observation_id = self.exporter.generation_link(self.turn, report.request_id, report.upstream_attempts)
        self.exporter.emit(self.turn, name, "generation", span_id=observation_id,
                           started=attempt["started"], metadata=metadata,
                           ended=ended, parent_id=group["span_id"] if group else None,
                           input_value=request_input(attempt["body"]), output_value=attempt["capture"].result(),
                           extra={"langfuse.observation.model.name": (
                               attempt["capture"].model or attempt["body"].get("model")),
                                  "langfuse.observation.model.parameters": json.dumps(parameters),
                                  "langfuse.observation.usage_details": json.dumps(langfuse_usage(counts)),
                                  "langfuse.observation.status_message": metadata["outcome"]})

    def finish(self):
        report = self.record.report
        self.turn["presentation"].observe(
            self.record, self.call_index, self.attempt["capture"].result() if self.attempt else None)
        final = {"request_id": report.request_id, "call_index": self.call_index, "request_final": True,
                 "request_outcome": report.outcome, "attempts": report.upstream_attempts, "cleanup": report.cleanup,
                 "request_latency_ms": round((time.monotonic() - self.record.captures.started_at) * 1000)}
        if self.attempt is None:
            self.exporter.emit(self.turn, "request.finished", "event", metadata=final)
        else:
            self.finish_attempt(report.errors[0] if report.errors and not self.errors else None, final)
        if report.outcome in {"cancelled", "disconnected"} and not report.errors:
            self.exporter.error(self.turn, {"message": "Model request " + report.outcome, "outcome": report.outcome},
                                request_id=report.request_id, attempt=report.upstream_attempts)
        for error in (*report.errors, *report.cleanup_errors):
            if not any(previous.code == error.code and previous.phase == error.phase for previous in self.errors):
                self.errors.append(error)
                self.exporter.error(self.turn, error, request_id=report.request_id, attempt=report.upstream_attempts)
