"""The 30-turn RLM trace whose prompts the SDK's resolver rebuilds.

``docs/schemas/span-references/rlm-30-turns.json.gz`` is what the SDK emits for a
real ``dspy.RLM`` run of 30 turns, with DummyLM and a fake interpreter, made
deterministic: span and trace ids, timestamps and the per-call usage evidence
are replaced by fixed values in order of appearance. The trace carries the facts
a producer sends, with fixed ids and times: a started fact, a completion fact and
one metadata fact that labels the root module's class. Beside the trace it records,
for every LM call, the role and a SHA-256 of each message the LM received, so
a test can check that each stored prompt resolves to the full one, and serve
reads it back as stored.

``tests/test_span_references.py`` regenerates it and fails when the committed
file is stale. Refresh it with::

    uv run python -m tests.span_reference_fixture
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import tomllib
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

FIXTURE_PATH = Path(__file__).resolve().parents[2] / "docs" / "schemas" / "span-references" / "rlm-30-turns.json.gz"

TURNS = 30
# Past the 64 KiB field budget by the last turn (30 steps of about 2.5 KB), so the
# fixture exercises the case the extension envelope exists for.
OUTPUT_SIZE = 2_500

_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_BASE_TIME = datetime(2026, 9, 23, 12, 0, 0, tzinfo=timezone.utc)
_NAMESPACE = uuid.UUID("6f1c2a52-4a8e-4c1e-9d62-5b0d6e1f2a30")


def _digest(content: Any) -> str:
    text = content if isinstance(content, str) else json.dumps(content, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build() -> dict[str, Any]:
    """Run the program and return the fixture document."""
    from cmpnd.configuration import configure
    from tests import _traced_run

    configure(api_key="fixture", endpoint="http://localhost:8000")
    _, exp = _traced_run.run_rlm(turns=TURNS, output_size=OUTPUT_SIZE)
    (trace,) = exp.traces
    spans = exp.wire()

    lm_spans = [s for s in spans if s["span_type"] == "lm_call"]
    prompts = [entry["messages"] for entry in exp.lm.history]
    assert len(lm_spans) == len(prompts)
    expected = [
        {
            "span_id": lm["span_id"],
            "messages": [{"role": m["role"], "content_sha256": _digest(m["content"])} for m in msgs],
        }
        for lm, msgs in zip(lm_spans, prompts)
    ]

    doc: dict[str, Any] = {
        "description": (
            "A 30-turn dspy.RLM trace as the SDK emits it, made deterministic "
            "(python-sdk/tests/span_reference_fixture.py). The SDK's resolver checks "
            "each lm_call's messages resolve to the digests below "
            "(python-sdk/tests/test_span_references.py)."
        ),
        "trace": {
            "trace_id": str(trace.trace_id),
            "spans": spans,
        },
        "lm_calls": expected,
    }
    return _canonical(doc)


def _canonical(doc: dict[str, Any]) -> dict[str, Any]:
    """Replace what differs run to run with values fixed by order of appearance."""
    text = json.dumps(doc)
    ids: dict[str, str] = {}
    for found in _UUID.findall(text):
        ids.setdefault(found, str(uuid.uuid5(_NAMESPACE, str(len(ids)))))
    text = _UUID.sub(lambda m: ids[m.group(0)], text)
    doc = json.loads(text)

    trace = doc["trace"]
    # The facts join after the id pass, so their fixed ids take no place in the
    # order of appearance and leave the span ids as they were.
    duration = timedelta(seconds=len(trace["spans"]))
    trace["schema_version"] = 1
    trace["started_fact"] = {
        "fact_id": str(uuid.uuid5(_NAMESPACE, "started-fact")),
        "start_time": _BASE_TIME.isoformat(),
        "root_span_type": "rlm",
    }
    trace["completion_fact"] = {
        "fact_id": str(uuid.uuid5(_NAMESPACE, "completion-fact")),
        "producer_sequence": 1,
        "end_time": (_BASE_TIME + duration).isoformat(),
        "status": "ok",
        "duration_ns": duration // timedelta(microseconds=1) * 1000,
    }
    trace["metadata_facts"] = [
        {
            "fact_id": str(uuid.uuid5(_NAMESPACE, "metadata-fact")),
            "labels": {"set": {"dspy.module_class": "RLM"}},
        }
    ]
    # Spans are emitted in end order; give each a start and end that keep that order.
    for i, span in enumerate(trace["spans"]):
        span["start_time"] = (_BASE_TIME + timedelta(milliseconds=10 * i)).isoformat()
        span["end_time"] = (_BASE_TIME + timedelta(milliseconds=10 * i + 5)).isoformat()
        # This file is ingested by serve. Retain inline evidence and normalize
        # only its clock and identity, then recompute the digest those fields cover.
        if usage := span.get("lm_usage"):
            usage["observed_at"] = span["end_time"]
            if usage.get("sdk_call_id") is not None:
                usage["sdk_call_id"] = uuid.uuid5(_NAMESPACE, f"sdk-call-{i}").hex
            usage.pop("source_payload_digest", None)
            canonical = json.dumps(usage, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            usage["source_payload_digest"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        span["attributes"] = {k: v for k, v in span["attributes"].items() if not k.endswith("_ms")}
    return doc


def render(doc: dict[str, Any]) -> str:
    return json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"


def default_dspy_version() -> str:
    """The DSPy version a plain ``uv sync`` installs, which rendered the fixture's prompts.

    That is the version pyproject.toml's default dependency group pins.
    """
    pyproject = tomllib.loads((Path(__file__).resolve().parents[1] / "pyproject.toml").read_text())
    (group,) = pyproject["tool"]["uv"]["default-groups"]
    (requirement,) = pyproject["dependency-groups"][group]
    name, _, version = requirement.partition("==")
    if name != "dspy" or not version:
        raise RuntimeError(f"default group {group} pins no dspy version: {requirement!r}")
    return version


def read_committed() -> str:
    """The committed fixture's JSON text. Gzipped because the trace, deliberately
    past the field budget, is several hundred kilobytes of repetitive JSON."""
    return gzip.decompress(FIXTURE_PATH.read_bytes()).decode("utf-8")


def assert_current(committed: str, fresh: str) -> None:
    """Fail when the committed fixture text differs from the fresh render.

    The texts are hundreds of kilobytes, and pytest's string diff on them runs
    for minutes. This reports the first differing span and its keys instead.
    The comparison stays exact: equal strings pass and any other pair fails.
    """
    if committed == fresh:
        return
    refresh = f"{FIXTURE_PATH.name} is stale; refresh it with `uv run python -m tests.span_reference_fixture`"
    found = json.loads(committed)["trace"]["spans"]
    wanted = json.loads(fresh)["trace"]["spans"]
    for i, (old, new) in enumerate(zip(found, wanted)):
        if old != new:
            # A sentinel, so a key added or removed with a null value still differs.
            missing = object()
            keys = sorted(k for k in old.keys() | new.keys() if old.get(k, missing) != new.get(k, missing))
            raise AssertionError(f"{refresh}. First differing span {i}, differing keys: {keys}")
    if len(found) != len(wanted):
        raise AssertionError(f"{refresh}. It holds {len(found)} spans and the SDK emits {len(wanted)}")
    offset = next((i for i, (a, b) in enumerate(zip(committed, fresh)) if a != b), min(len(committed), len(fresh)))
    raise AssertionError(f"{refresh}. The spans match; the texts differ outside the spans at character {offset}")


def write(doc: dict[str, Any]) -> None:
    # mtime=0 so the same document always compresses to the same bytes.
    FIXTURE_PATH.write_bytes(gzip.compress(render(doc).encode("utf-8"), mtime=0))


if __name__ == "__main__":
    write(build())
    print(f"wrote {FIXTURE_PATH}")
