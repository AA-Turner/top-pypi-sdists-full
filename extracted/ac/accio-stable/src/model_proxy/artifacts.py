"""One run directory: small audit facts and one JSON per model call.

Files are buffered during calls, closed before publication, and archived by the
caller once the run is over. Capture failures never change model delivery.
"""

from __future__ import annotations

import asyncio
import base64
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import logging
import os
from pathlib import Path
import shutil
import sys
import tarfile
import threading
import traceback
from uuid import uuid4

from model_proxy.usage import TOKEN_FIELDS
from model_proxy import diagnostics


def now():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path, value):
    atomic_text(path, json.dumps(value, ensure_ascii=False, default=str, allow_nan=False) + "\n")


def atomic_text(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        with temporary.open("w", encoding="utf-8") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


class _AppLogHandler(logging.Handler):
    def __init__(self, store):
        super().__init__()
        self.store = store

    def filter(self, record):
        # Uvicorn logs access before sending headers. Skip successful health probes
        # before acquiring the handler lock or writing to the run directory.
        args = record.args
        if record.name == "uvicorn.access" and isinstance(args, tuple) and len(args) == 5:
            _, method, target, _, status = args
            if method == "GET" and status == 200 and isinstance(target, str) and target.partition("?")[0] == "/health":
                return False
        return super().filter(record)

    def emit(self, record):
        # Named application/Uvicorn loggers may disable propagation. Attach at
        # their boundaries as well as root, but write each LogRecord only once.
        seen = record.__dict__.setdefault("_stable_artifact_handlers", set())
        if id(self) in seen:
            return
        seen.add(id(self))
        facts = {"logger": record.name, "level": record.levelname, "message": record.getMessage()}
        if record.exc_info:
            facts["traceback"] = "".join(traceback.format_exception(*record.exc_info))
        self.store.event("application_log", **facts)


def artifact_session_id(record):
    """Read the identity of an existing artifact without rewriting its schema."""
    fields = {"1.0.0": "run_id", "2.0.0": "session_id"}
    if record.get("schema_version") not in fields:
        raise ValueError("Unsupported Stable artifact schema")
    return record[fields[record["schema_version"]]]


class ArtifactStore:
    """Run-scoped owner shared by the server and proxy, with bounded in-memory facts."""

    def __init__(self, config, session_id, metadata, *, startup=None, resume=False):
        config.validate()
        self.config, self.root, self.session_id = config, config.root, session_id
        self.lock = threading.RLock()
        self.failed = False
        self.closed = False
        self.next_segment_id = 0
        self.call_links = {}
        self.pending_success = {}
        self.usage = {"attempts": 0, "complete_attempts": 0, "reported_attempts": {}}
        self.root.mkdir(parents=True, exist_ok=True)
        existing = None
        if any(self.root.iterdir()):
            if not resume:
                raise ValueError("artifacts.root must be a new or empty run directory")
            existing = json.loads((self.root / "run.json").read_text())
            if artifact_session_id(existing) != session_id or existing["metadata"] != dict(metadata):
                raise ValueError("Existing artifacts belong to another run")
        self.run = {"schema_version": "2.0.0", "session_id": session_id, "metadata": dict(metadata),
                    "started_at": now(), "status": "starting", "capture_complete": True,
                    "startup": startup or {"argv": sys.argv, "cwd": os.getcwd(), "python": sys.version.split()[0]},
                    "summary": {"usage": self.usage}}
        if existing is not None:
            self.run = existing
            self.usage = self.run["summary"]["usage"]
            self.failed = not self.run.get("capture_complete", True)
        self.checkpoint()
        (self.root / "logs").mkdir(exist_ok=True)
        self.log = (self.root / "logs/app.jsonl").open("a", encoding="utf-8")
        self.handler = _AppLogHandler(self)
        self.loggers = [logging.getLogger(name) for name in
                        (None, "agent_server", "model_proxy", "uvicorn", "uvicorn.access")]
        for logger in self.loggers:
            logger.addHandler(self.handler)

    def fail(self, error):
        self.failed = True
        self.run["capture_complete"] = False
        print(f"Stable artifact capture failed: {type(error).__name__}: {error}", file=sys.stderr)

    def event(self, event, **facts):
        if self.closed:
            return
        try:
            with self.lock:
                if event in {"request_complete", "turn_finished", "stable.error"}:
                    counter = {"request_complete": "requests", "turn_finished": "turns",
                               "stable.error": "errors"}[event]
                    self.run["summary"][counter] = self.run["summary"].get(counter, 0) + 1
                if event == "turn_finished" and facts.get("error"):
                    self.run["summary"]["failed_turns"] = self.run["summary"].get("failed_turns", 0) + 1
                identity_field = "run_id" if self.run["schema_version"] == "1.0.0" else "session_id"
                self.log.write(json.dumps({"timestamp": now(), "event": event, identity_field: self.session_id,
                                           **facts}, ensure_ascii=False, default=str, allow_nan=False) + "\n")
                self.log.flush()
        except (OSError, ValueError, TypeError) as exc:
            self.fail(exc)

    def checkpoint(self, **facts):
        try:
            with self.lock:
                self.run.update(facts)
                if "status" in facts:
                    self.run["updated_at"] = now()
                atomic_json(self.root / "run.json", self.run)
        except (OSError, ValueError, TypeError) as exc:
            self.fail(exc)

    def attempt_finished(self, record, attempt, counts, raw, complete, error):
        with self.lock:
            self.usage["attempts"] += 1
            self.usage["complete_attempts"] += int(complete)
            for key in TOKEN_FIELDS:
                if key in counts:
                    self.usage[key] = self.usage.get(key, 0) + counts[key]
                    coverage = self.usage["reported_attempts"]
                    coverage[key] = coverage.get(key, 0) + 1
        self.event("model_attempt_finished", request_id=record.report.request_id,
                   turn_id=getattr(record.scope, "turn_id", None), attempt=attempt,
                   usage=counts, raw_usage=raw, usage_complete=complete,
                   error=asdict(error) if error is not None else None)
        archive = getattr(getattr(record, "captures", None), "log", None)
        if archive is not None:
            archive.finish_attempt(attempt, counts, complete, error)

    def retain_call(self, request_id, *, reason):
        """Promote required audit evidence before successful-call cleanup."""
        target = self.root / "calls" / f"{request_id}.json"
        try:
            if request_id in self.pending_success:
                _, source = self.pending_success[request_id]
                target.parent.mkdir(exist_ok=True)
                source.replace(target)
                self.pending_success.pop(request_id)
            if not target.is_file():
                raise FileNotFoundError(f"Required model-call evidence is missing: {request_id}")
        except OSError as exc:
            self.fail(exc)
            raise
        self.event("model_call_retained", request_id=request_id, reason=reason)

    def release_turn(self, turn_id):
        """Delete successful HTTP only after the Turn's consumers have durable copies."""
        self.call_links.pop(turn_id, None)
        for request_id, (owner_turn, path) in list(self.pending_success.items()):
            if owner_turn == turn_id:
                try:
                    path.unlink()
                    self.pending_success.pop(request_id)
                except OSError as exc:
                    self.fail(exc)
        self.checkpoint()

    def close(self, status="closed", *, lifecycle=True):
        if self.closed:
            return
        if lifecycle:
            self.checkpoint(status=status, finished_at=now())
        else:
            self.checkpoint()
        for logger in self.loggers:
            logger.removeHandler(self.handler)
        self.log.close()
        self.closed = True
        for path in sorted((self.root / ".pending").rglob("*"), reverse=True):
            if path.is_dir():
                try:
                    path.rmdir()
                except OSError:
                    pass
        try:
            (self.root / ".pending").rmdir()
        except OSError:
            pass


class BodyCapture:
    def __init__(self, owner, direction, relative):
        self.owner, self.direction, self.relative = owner, direction, relative
        self.stream = None
        self.finished = False
        self.received = 0
        self.preview = bytearray()
        self.complete = False
        self.failed = False

    def append(self, raw):
        if self.finished:
            return
        self.received += len(raw)
        self.preview.extend(raw[:max(0, 4096 - len(self.preview))])
        if self.failed:
            return
        try:
            if self.stream is None:
                path = self.owner.directory / self.relative
                path.parent.mkdir(parents=True, exist_ok=True)
                self.stream = path.open("wb")
            self.stream.write(raw)
        except OSError as exc:
            self.failed = True
            self.owner.failure(exc)

    def finish(self, complete=False):
        if self.finished:
            return
        self.finished = True
        self.complete = complete
        try:
            if self.stream is not None:
                self.stream.close()
        except OSError as exc:
            self.owner.failure(exc)
        self.owner.data.setdefault("bodies", {})[self.relative] = {
            "bytes": self.received, "complete": complete}


class CallArchive:
    """Spool incoming bytes, then atomically publish a self-contained call JSON."""

    def __init__(self, store, request, record):
        self.store, self.record = store, record
        self.request_id = record.report.request_id
        self.directory = store.root / ".pending/calls" / self.request_id
        self.directory.mkdir(parents=True, exist_ok=False)
        self.path = self.directory.parent / f"{self.request_id}.json"
        self.saved, self.finished, self.attempt = True, False, 0
        self.responses = []
        self.last_response = None
        self.data = {"schema_version": "3.0.0", "request_id": self.request_id, "session_id": store.session_id,
                     "client_protocol": record.report.protocol,
                     "turn_id": getattr(record.scope, "turn_id", None), "started_at": now(), "attempts": []}
        self.emit("http_request", direction="client_request", method=request.method, url=str(request.url),
                  http_version=request.scope.get("http_version"),
                  headers=[(key.decode("latin-1"), value.decode("latin-1")) for key, value in request.headers.raw])

    def failure(self, error):
        self.saved = False
        self.data.setdefault("capture_errors", []).append({
            "type": type(error).__name__, "message": str(error),
            "traceback": "".join(traceback.format_exception(error))})
        self.store.fail(error)

    def emit(self, event, **facts):
        if event == "request_context":
            self.data.update(facts)
        elif event in {"http_request", "http_response"}:
            direction = facts.pop("direction")
            target = self.data["attempts"][-1] if direction.startswith("upstream") else self.data
            target[direction] = facts
        else:
            self.store.event(event, request_id=self.request_id, **facts)

    async def capture_request(self, request):
        body = BodyCapture(self, "client_request", "client-request.body")
        self.responses.append(body)
        receive = request.receive

        async def capture():
            message = await receive()
            if message["type"] == "http.request":
                body.append(message.get("body", b""))
                if not message.get("more_body", False):
                    body.finish(True)
            return message
        request._receive = capture  # The ASGI receive tee preserves partial bodies on disconnect.
        await request.body()

    def record_request_body(self, raw):
        body = BodyCapture(self, "client_request", "client-request.body")
        body.append(raw)
        body.finish(True)

    def prepared(self, payload):
        self.data["prepared_headers"] = dict(self.record.prepared_headers)
        try:
            original = _body_value((self.directory / "client-request.body").read_bytes())
            if _body_digest(original) == _body_digest({"body": payload}):
                self.data["prepared_inbound"] = {"body_file": "client-request.body"}
            else:
                atomic_json(self.directory / "prepared-inbound.json", payload)
                self.data["prepared_inbound"] = {"body_file": "prepared-inbound.json"}
        except (OSError, ValueError) as exc:
            self.failure(exc)

    def start_attempt(self, request):
        self.attempt += 1
        self.data["attempts"].append({"attempt": self.attempt, "started_at": now()})
        self.emit("http_request", direction="upstream_request", method=request.method, url=str(request.url),
                  headers=[(key.decode("latin-1"), value.decode("latin-1")) for key, value in request.headers.raw])
        body = BodyCapture(self, "upstream_request", f"attempts/{self.attempt}/request.body")
        body.append(request.content)
        body.finish(True)

    def record_response(self, response):
        self.emit("http_response", direction="upstream_response", status=response.status_code,
                  http_version=response.http_version,
                  headers=[(key.decode("latin-1"), value.decode("latin-1")) for key, value in response.headers.raw])
        body = BodyCapture(self, "upstream_response", f"attempts/{self.attempt}/response.body")
        self.last_response = body
        self.responses.append(body)
        if response.is_stream_consumed:
            body.append(response.content)
            body.finish(True)
        return body

    def response_evidence(self):
        return {"preview": self.last_response.preview.decode("utf-8", errors="replace"),
                "received_bytes": self.last_response.received} if self.last_response else {}

    def wrap_send(self, send):
        body = BodyCapture(self, "client_response", "client-response.body")
        self.responses.append(body)

        async def capture(message):
            if message["type"] == "http.response.start":
                self.emit("http_response", direction="client_response", status=message["status"],
                          headers=[(k.decode("latin-1"), v.decode("latin-1")) for k, v in message.get("headers", [])])
            if message["type"] == "http.response.body":
                body.append(message.get("body", b""))
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                body.finish(True)
        return capture

    def attempt_failed(self, error):
        for body in self.responses:
            if body.direction == "upstream_response":
                body.finish()
        if self.data["attempts"]:
            self.data["attempts"][-1]["error"] = {"type": type(error).__name__, "message": str(error),
                                                    "traceback": "".join(traceback.format_exception(error))}

    def finish_attempt(self, attempt, counts, complete, error):
        if not 0 < attempt <= len(self.data["attempts"]):
            return
        self.data["attempts"][attempt - 1].update(
            finished_at=now(), usage=dict(counts), usage_complete=complete,
            diagnostics=diagnostics.snapshot(self.record))
        if error is not None:
            self.data["attempts"][attempt - 1]["error_report"] = asdict(error)

    def _document(self):
        document = deepcopy(self.data)
        bodies, seen = document.pop("bodies", {}), {}

        def embed(target, pointer, relative):
            path = self.directory / relative
            raw = path.read_bytes() if path.is_file() else b""
            value = _body_value(raw)
            # Only deduplicate within this call. Every reference points directly
            # to an inline body, never to another reference or another file.
            digest = _body_digest(value)
            if digest in seen:
                target["body_ref"] = seen[digest]
            else:
                target.update(value)
                seen[digest] = pointer
            if relative in bodies:
                target.update(body_bytes=bodies[relative]["bytes"], body_complete=bodies[relative]["complete"])
                if len(raw) != target["body_bytes"]:
                    target["body_captured_bytes"] = len(raw)

        if "client-request.body" in bodies:
            embed(document["client_request"], "#/client_request", "client-request.body")
        if "prepared_inbound" in document:
            prepared = document["prepared_inbound"]
            embed(prepared, "#/prepared_inbound", prepared.pop("body_file"))
        for index, attempt in enumerate(document["attempts"]):
            for side in ("request", "response"):
                key = f"upstream_{side}"
                if key in attempt:
                    embed(attempt[key], f"#/attempts/{index}/{key}", f"attempts/{attempt['attempt']}/{side}.body")
        if "client_response" in document:
            embed(document["client_response"], "#/client_response", "client-response.body")
        return document

    def finish(self, report):
        """Synchronously save an exit snapshot when the process loop is unavailable."""
        if self._seal(report):
            try:
                self._publish(self._write(report))
            except (OSError, ValueError, TypeError) as exc:
                self.failure(exc)

    async def finish_async(self, report):
        if self._seal(report):
            try:
                self._publish(await asyncio.to_thread(self._write, report))
            except (OSError, ValueError, TypeError) as exc:
                self.failure(exc)

    def _seal(self, report):
        if self.finished:
            return False
        self.finished = True
        for body in self.responses:
            body.finish()
        self.data.update(report=asdict(report), finished_at=now(), capture_complete=self.saved)
        return True

    def _write(self, report):
        """Publish files owned by this call without accessing run bookkeeping."""
        failed = (report.outcome != "succeeded" or report.cleanup != "complete" or not report.upstream_complete
                  or bool(report.upstream_attempt_errors) or not self.saved)
        atomic_text(self.path, json.dumps(self._document(), ensure_ascii=False, default=str,
                                         allow_nan=False, indent=2) + "\n")
        retained = failed or self.data.get("input_transform") or self.store.config.model_calls_retain == "all"
        if retained and not self.data.get("exit_snapshot"):
            target = self.store.root / "calls" / f"{self.request_id}.json"
            target.parent.mkdir(exist_ok=True)
            self.path.replace(target)
            self.path = target
        shutil.rmtree(self.directory)
        return not retained

    def _publish(self, pending):
        if self.data.get("exit_snapshot"):
            self.store.checkpoint(status="interrupted", capture_complete=False)
        elif pending:
            self.store.pending_success[self.request_id] = (self.data.get("turn_id"), self.path)


def archive_run(root, destination):
    """Optional upper-layer packaging, once after run close. Uses only the stdlib."""
    root, destination = Path(root).resolve(), Path(destination).resolve()
    if destination.is_relative_to(root):
        raise ValueError("Archive destination must be outside the run directory")
    if destination.exists():
        raise FileExistsError(destination)
    with tarfile.open(destination, "w:gz", compresslevel=3) as archive:
        archive.add(root, arcname=root.name, recursive=True)
    return destination


def _unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON keys require the original text")
    return result


def _exact_float(text):
    value = float(text)
    if Decimal(str(value)) != Decimal(text):
        raise ValueError("JSON number loses precision when serialized")
    return value


def _body_value(raw):
    """Keep JSON structured; keep non-JSON text and binary evidence lossless."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return {"body_base64": base64.b64encode(raw).decode("ascii")}
    try:
        value = json.loads(text, object_pairs_hook=_unique_object, parse_float=_exact_float)
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (ValueError, ArithmeticError, RecursionError):
        return {"body_text": text}
    return {"body": value}


def _body_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False).encode()).digest()


def read_calls(root):
    """Expand call-local body references for offline inspection and replay."""
    root = Path(root)
    paths = sorted([*(root / "calls").glob("*.json"), *(root / ".pending/calls").glob("*.json")])
    return _decode_calls(path.read_text() for path in paths)


def _decode_calls(documents):
    def body(document, metadata):
        result = dict(metadata)
        if "status" in result:
            result["status_code"] = result.pop("status")
        if "body_ref" in result:
            source = document
            for key in result.pop("body_ref").removeprefix("#/").split("/"):
                source = source[int(key)] if isinstance(source, list) else source[key]
            result.update({key: source[key] for key in ("body", "body_text", "body_base64") if key in source})
        if "body" in result:
            result["body_text"] = json.dumps(result["body"], ensure_ascii=False, allow_nan=False)
        return result

    calls = []
    for raw in documents:
        call = json.loads(raw)
        if call["schema_version"] != "3.0.0":
            raise ValueError("Unsupported model-call schema")
        document = deepcopy(call)
        call["outcome"] = call["report"]["outcome"]
        for source, target in (("client_request", "incoming_request"), ("client_response", "outgoing_response"),
                               ("prepared_inbound", "prepared_inbound")):
            if source in call:
                call[target] = body(document, call.pop(source))
        for attempt in call["attempts"]:
            for source, target in (("upstream_request", "request"), ("upstream_response", "response")):
                if source in attempt:
                    attempt[target] = body(document, attempt.pop(source))
        calls.append(call)
    return sorted(calls, key=lambda call: call["started_at"])
