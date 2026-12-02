"""The ingest protocol's conformance harness — spec, recorder, validator.

Validates a producer's **real emitted bytes** against `docs/ingest-api.yaml`, the
authoritative binding of the ingest protocol (`docs/ingest-protocol.md`). It is the
producer-direction sibling of `worker-sandbox/cmd/worker-sandbox/conformance_test.go`,
which does the same for the worker protocol, and it is deliberately built
the same way: one spec file, one set of assertions, two ways of supplying the bytes.

  - **In-process.** `CapturingTransport` is installed in the real `BatchExporter` in
    place of the network, so everything above the socket is the production code path —
    the batching, the start/finalize coalescing, the gzip. What is recorded is what
    would have gone out.
  - **From a recorded log.** `load_request_log` reads an NDJSON file another producer
    emitted, one `{"method", "path", "body"}` per line, and the identical checks run
    against it. A producer in another language proves conformance by emitting that log;
    it does not get a second harness.

This module holds no assertions of its own. It loads the spec, records requests, and
raises on a violation; `test_ingest_conformance.py` decides what must be exercised.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import jsonschema
import yaml
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from tests._exporter_helpers import decode_body

REPO_ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = REPO_ROOT / "docs" / "ingest-api.yaml"

# The URI the spec document is registered under. Absolute and synthetic — it addresses
# the in-memory resource, never the network, and it exists so `$ref` resolution has a
# base to work from (see IngestSpec.__init__).
SPEC_URI = "https://cmpnd.ai/schemas/ingest-api.yaml"

# Points the checks at bytes some other producer emitted, instead of driving the SDK.
# Mirrors CMPND_EXECUTION_API_BASE_URL on the execution-API suite: the mode is a
# runtime fact ("is there a log to read"), not a property of the build.
REQUEST_LOG_ENV = "CMPND_INGEST_REQUEST_LOG"


class ConformanceError(AssertionError):
    """A recorded request does not conform to the spec."""


@dataclass(frozen=True)
class RecordedRequest:
    """One request as it left the producer.

    `body` is the decoded JSON — after gunzip, so a gzipped producer and a plain one
    are validated identically and the encoding itself is checked separately via
    `headers`.
    """

    method: str
    path: str
    body: Any = None
    headers: dict[str, str] = field(default_factory=dict)

    def __str__(self) -> str:
        return f"{self.method} {self.path}"


class IngestSpec:
    """`docs/ingest-api.yaml`, compiled and queryable by (method, concrete path)."""

    def __init__(self, doc: dict[str, Any]) -> None:
        self._doc = doc
        # The whole document is registered as ONE resource under an absolute URI, and
        # every check is run against `{"$ref": SPEC_URI#<pointer>}` rather than against
        # a schema object lifted out of the document. That indirection is load-bearing:
        # a lifted subschema has no base URI, so the `#/components/schemas/...`
        # references inside it would resolve against itself and find nothing.
        self._registry = Registry().with_resource(SPEC_URI, Resource(contents=doc, specification=DRAFT202012))

    @classmethod
    def load(cls, path: Path = SPEC_PATH) -> IngestSpec:
        with open(path) as handle:
            return cls(yaml.safe_load(handle))

    # --- operation lookup ---------------------------------------------------

    def operations(self) -> list[tuple[str, str]]:
        """Every (METHOD, path-template) the spec declares."""
        out: list[tuple[str, str]] = []
        for template, item in self._doc["paths"].items():
            for method in item:
                if method.lower() in {"get", "put", "post", "delete", "patch"}:
                    out.append((method.upper(), template))
        return sorted(out)

    def match(self, method: str, path: str) -> tuple[str, dict[str, Any]]:
        """Resolve a concrete request onto its declared operation.

        A path the spec does not declare is a conformance failure in its own right: a
        producer calling an undeclared route is exactly the drift this gate exists to
        catch, and answering "no schema, so nothing to check" would let it through.
        """
        path = path.split("?", 1)[0]
        for template, item in self._doc["paths"].items():
            if _path_matches(template, path):
                operation = item.get(method.lower())
                if operation is None:
                    raise ConformanceError(
                        f"{method} {path}: the spec declares {template} but not the {method} verb on it"
                    )
                return template, operation
        raise ConformanceError(f"{method} {path}: no operation in {SPEC_PATH.name} declares this path")

    # --- validation ---------------------------------------------------------

    def validate(self, request: RecordedRequest) -> None:
        """Raise unless the request conforms: path params, then request body."""
        template, operation = self.match(request.method, request.path)
        self._validate_path_params(template, operation, request)
        self._validate_body(template, operation, request)

    def component(self, name: str) -> dict[str, Any]:
        """The `#/components/schemas/<name>` node itself.

        For a check *about* the schema rather than against it — the one this suite
        needs is "does the spec name every key the producer emits", which cannot be
        asked of a validator because these components are `additionalProperties: true`
        by design.
        """
        try:
            return self._doc["components"]["schemas"][name]
        except KeyError as err:
            raise ConformanceError(f"{SPEC_PATH.name} declares no component schema named {name!r}") from err

    def validate_component(self, name: str, instance: Any, what: str) -> None:
        """Raise unless `instance` conforms to `#/components/schemas/<name>`.

        The seam for a producer-side object that is validated before it reaches a
        request — a builder's payload dict, say. `validate` is the wire-level entry
        point and resolves the component from the operation; this one is told which.
        """
        self.component(name)
        self._check(instance, _pointer("components", "schemas", name), what)

    def _validate_path_params(self, template: str, operation: dict[str, Any], request: RecordedRequest) -> None:
        values = _path_params(template, request.path.split("?", 1)[0])
        base = _pointer("paths", template, request.method.lower(), "parameters")
        for index, node in enumerate(operation.get("parameters", [])):
            node, node_pointer = self._follow(node, f"{base}/{index}")
            if node.get("in") != "path":
                continue
            name = node["name"]
            if name not in values or node.get("schema") is None:
                continue
            self._check(values[name], f"{node_pointer}/schema", f"{request}: path parameter {name!r}")

    def _validate_body(self, template: str, operation: dict[str, Any], request: RecordedRequest) -> None:
        node = operation.get("requestBody")
        if node is None:
            if request.body not in (None, "", {}):
                raise ConformanceError(f"{request}: {template} declares no request body, but one was sent")
            return
        node, node_pointer = self._follow(node, _pointer("paths", template, request.method.lower(), "requestBody"))
        content = node.get("content", {}).get("application/json", {})
        if content.get("schema") is None:
            return
        if request.body is None:
            if node.get("required", False):
                raise ConformanceError(f"{request}: {template} requires a request body, and none was sent")
            return
        pointer = f"{node_pointer}/content/{_escape('application/json')}/schema"
        self._check(request.body, pointer, f"{request}: request body")

    def _check(self, instance: Any, pointer: str, what: str) -> None:
        # `format` is off by default in JSON Schema — an annotation, not an assertion —
        # so the spec's `format: uuid` on `trace_id` / `span_id` / `parent_span_id` was
        # documentation pretending to be a constraint until this checker was installed.
        # A shape nobody validates is a shape that drifts. Draft 2020-12 checks `uuid`
        # from the standard library, which covers every `format` the spec uses; anything
        # this checker has no implementation for stays silently unchecked, so a `format`
        # added here later (`date-time` needs `rfc3339-validator`) buys nothing on its own.
        validator = jsonschema.Draft202012Validator(
            {"$ref": f"{SPEC_URI}#{pointer}"},
            registry=self._registry,
            format_checker=jsonschema.Draft202012Validator.FORMAT_CHECKER,
        )
        errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.path))
        if errors:
            detail = "\n".join(f"  at {list(e.absolute_path)}: {e.message}" for e in errors[:8])
            raise ConformanceError(f"{what} violates {SPEC_PATH.name}:\n{detail}")

    def _follow(self, node: dict[str, Any], pointer: str) -> tuple[dict[str, Any], str]:
        """A node and the pointer naming where its content lives, chasing one `$ref`."""
        ref = node.get("$ref")
        if ref is None:
            return node, pointer
        if not ref.startswith("#/"):
            raise ConformanceError(f"unsupported external $ref in the spec: {ref}")
        target: Any = self._doc
        for part in ref[2:].split("/"):
            target = target[part.replace("~1", "/").replace("~0", "~")]
        return target, ref[1:]


def _escape(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


def _pointer(*tokens: str) -> str:
    return "".join("/" + _escape(t) for t in tokens)


def _path_matches(template: str, path: str) -> bool:
    tparts = template.strip("/").split("/")
    pparts = path.strip("/").split("/")
    if len(tparts) != len(pparts):
        return False
    return all(t.startswith("{") and t.endswith("}") or t == p for t, p in zip(tparts, pparts))


def _path_params(template: str, path: str) -> dict[str, str]:
    tparts = template.strip("/").split("/")
    pparts = path.strip("/").split("/")
    return {t[1:-1]: p for t, p in zip(tparts, pparts) if t.startswith("{") and t.endswith("}")}


# ---------------------------------------------------------------------------
# In-process mode: capture what the real exporter would have sent
# ---------------------------------------------------------------------------

# The ids serve would mint. Fixed rather than random so a failure names the same
# request twice, and shaped to the spec's patterns so the PUT/PATCH that follows a
# create exercises the real path-parameter contract rather than a placeholder.
MINTED_OPTIMIZATION_RUN_ID = "op_conformance01"
MINTED_EVAL_RUN_ID = "ev_conformance01"


class CapturingTransport(httpx.BaseTransport):
    """An `httpx` transport that records instead of sending.

    Installed into `BatchExporter(transport=...)`, which is the seam the SDK already
    exposes for tests — so nothing above the socket is replaced, and the recorded bytes
    are the ones the process would have written to a connection.

    The canned answers are the minimum that keeps the producer running: a reserve (or an
    eval start) returns the id the producer needs to address the record afterwards,
    everything else returns an empty 2xx. Nothing here is asserted against; the responses
    exist so the producer reaches its later requests.
    """

    def __init__(self) -> None:
        self.requests: list[RecordedRequest] = []

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        # Decoded through the same helper every other exporter test uses, so the gzip
        # rule has one definition rather than a second copy that can drift from it.
        raw = request.read()
        body = decode_body(request) if raw else None
        self.requests.append(
            RecordedRequest(
                method=request.method.upper(),
                path=request.url.path,
                body=body,
                headers={k.lower(): v for k, v in request.headers.items()},
            )
        )
        status, body = _canned_answer(request.method.upper(), request.url.path)
        return httpx.Response(status, json=body)


def _canned_answer(method: str, path: str) -> tuple[int, dict[str, Any]]:
    if method == "POST" and path == "/api/v1/optimizations/reserve":
        return 201, {"optimization_run_id": MINTED_OPTIMIZATION_RUN_ID}
    if method == "POST" and path == "/api/v1/evals":
        return 202, {"eval_run_id": MINTED_EVAL_RUN_ID}
    if method == "POST" and path.endswith("/record-attempts"):
        return 200, {"attempt": 1, "next_sequence": 0}
    if method == "POST" and path.endswith("/iterations"):
        return 200, {"next_sequence": 1}
    if path.endswith("/spans"):
        return 200, {"status": "ok", "spans_added": 0}
    if method in {"PUT", "PATCH"}:
        return 200, {}
    return 202, {}


# ---------------------------------------------------------------------------
# Recorded-log mode: bytes from a producer this process cannot drive
# ---------------------------------------------------------------------------


def request_log_path() -> Path | None:
    """The NDJSON log another producer emitted, when one was pointed at us."""
    raw = os.environ.get(REQUEST_LOG_ENV, "").strip()
    return Path(raw) if raw else None


def load_request_log(path: Path) -> list[RecordedRequest]:
    """Read a producer's NDJSON request log.

    One JSON object per line: `{"method": "...", "path": "...", "body": {...}}`, with an
    optional `"headers"` map. Blank lines are skipped. A malformed line FAILS rather than
    being skipped — a log this harness silently drops half of is a gate that passes
    because it stopped checking.
    """
    out: list[RecordedRequest] = []
    with open(path) as handle:
        for lineno, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError as err:
                raise ConformanceError(f"{path}:{lineno}: not JSON: {err}") from err
            try:
                out.append(
                    RecordedRequest(
                        method=str(entry["method"]).upper(),
                        path=str(entry["path"]),
                        body=entry.get("body"),
                        headers={k.lower(): str(v) for k, v in (entry.get("headers") or {}).items()},
                    )
                )
            except KeyError as err:
                raise ConformanceError(f"{path}:{lineno}: entry is missing {err}") from err
    if not out:
        raise ConformanceError(f"{path} is empty; {REQUEST_LOG_ENV} was set but there is nothing to validate")
    return out
