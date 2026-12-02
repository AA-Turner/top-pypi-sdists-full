#!/usr/bin/env python
"""Capture a real committee GEPA run into scripts/fixtures/review_run.json.gz.

This regenerates the fixture that `scripts/seed_review_run.py` replays into every
review app. The fixture is a list of `{"kind", "payload"}` items — one per SDK
exporter HTTP call — captured by hooking `cmpnd.exporter_http._encode_text` (the single
chokepoint every JSON export body goes through, from the sender thread and from the
caller's thread alike) while running the exact committee
GEPA optimization the stress suite runs
(`tests/real_models/test_optimize_client_committee.py` → `tests/e2e/committee_task`):
a weak Bedrock student + a Bedrock reflection LM over the vendored committee
subset. Capturing a *real* run (rather than fabricating payloads) keeps the seed
faithful — real prompts, token counts, span trees, and now the GEPA optimizer
traces (`dspy.module_class` label "GEPA", `gepa.phase` reflection/metric).

Only the four kinds `seed_review_run.py` replays are kept — `optimization` (the
completed run header), `traces_batch`, `spans`, `stats`; the optimization *start*
POST, progress, start/finalize, and eval calls are dropped. Timestamps, UUIDs,
and the run linkage are all remapped by the seeder at replay time, so the
absolute values captured here don't matter.

Usage (from python-sdk/, real third-party inference — no mocks):
    PLATFORM_API_KEY=... PLATFORM_BEDROCK_KEY=... \
    PLATFORM_ENDPOINT=http://host.orb.internal:8081 \
    .venv-linux/bin/python scripts/capture_review_run.py

Env (mirrors the stress test, with CMPND_E2E_* accepted as aliases):
  - PLATFORM_API_KEY / CMPND_E2E_API_KEY:   cmpnd server API key
  - PLATFORM_ENDPOINT / CMPND_E2E_ENDPOINT: server URL (default http://localhost:8081)
  - PLATFORM_BEDROCK_KEY (or AWS_BEARER_TOKEN_BEDROCK): student + reflection LM (Bedrock)
"""

from __future__ import annotations

import gzip
import json
import os
import pathlib
import re
import sys

# Import the shared committee task + the SDK from the python-sdk root (this
# script lives one level down in scripts/).
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import dspy  # noqa: E402

import cmpnd  # noqa: E402
from cmpnd import exporter_http as exporter_mod  # noqa: E402
from tests.e2e import committee_task  # noqa: E402

_FIXTURE = pathlib.Path(__file__).resolve().parent / "fixtures" / "review_run.json.gz"
_SPANS_PATH = re.compile(r"^/api/v1/traces/[^/]+/spans$")
_OPT_COMPLETE_PATH = re.compile(r"^/api/v1/optimizations/[^/]+$")


def _module_class(trace: dict) -> str | None:
    """The `dspy.module_class` label a trace payload's metadata facts set last."""
    found = None
    for fact in trace.get("metadata_facts") or []:
        found = ((fact.get("labels") or {}).get("set") or {}).get("dspy.module_class", found)
    return found


def _kind_for(method: str, path: str, payload) -> tuple[str, object] | None:
    """Map an exporter HTTP call to a fixture item, or None to drop it.

    Keeps the four kinds `seed_review_run.py` replays. The exporter posts one
    whole trace alone to `/api/v1/traces` and several as a list to
    `/api/v1/traces/batch`; both become one `traces_batch`, which the seeder
    replays as a list.

    Both the start and the completed run header arrive as a PUT to the same
    reserved id (CMP-731), so the method alone no longer separates them — only
    the terminal one is a fixture, and `status` is what says which it is. The
    seeder derives its `running` and `failed` variants from that one record, and
    takes the first `optimization` item it finds, so keeping the start as well
    would silently make a half-written run the thing every review app is seeded
    with. The reserve POST carries no record at all and falls through.
    """
    if method == "POST":
        if path == "/api/v1/traces/batch":
            return ("traces_batch", payload)
        if path == "/api/v1/traces":
            return ("traces_batch", payload if isinstance(payload, list) else [payload])
        if _SPANS_PATH.match(path):
            return ("spans", payload)
    elif method == "PUT" and _OPT_COMPLETE_PATH.match(path):
        if isinstance(payload, dict) and payload.get("status") == "running":
            return None
        return ("optimization", payload)
    return None


def main() -> int:
    endpoint = (os.getenv("PLATFORM_ENDPOINT") or os.getenv("CMPND_E2E_ENDPOINT") or "http://localhost:8081").rstrip(
        "/"
    )
    api_key = os.getenv("PLATFORM_API_KEY") or os.getenv("CMPND_E2E_API_KEY")
    if not api_key:
        print("Set PLATFORM_API_KEY (or CMPND_E2E_API_KEY)", file=sys.stderr)
        return 2
    if not committee_task.bedrock_key():
        print("Set PLATFORM_BEDROCK_KEY (or AWS_BEARER_TOKEN_BEDROCK)", file=sys.stderr)
        return 2

    captured: list[dict] = []

    # Hook the single body chokepoint: record every write, then encode it for real
    # so the run also lands in the target server (a normal optimization).
    orig_encode_text = exporter_mod._encode_text

    def _capturing_encode_text(method, path, text):
        item = _kind_for(method, path, json.loads(text))
        if item is not None:
            # Deep-copy via round-trip so a later in-place mutation (the
            # exporter reuses builders) can't rewrite what we captured. `path`
            # is what the seeder reads to route "spans" items to their trace
            # (`/api/v1/traces/{id}/spans`); harmless on the other kinds.
            captured.append({"kind": item[0], "path": path, "payload": json.loads(json.dumps(item[1], default=str))})
        return orig_encode_text(method, path, text)

    exporter_mod._encode_text = _capturing_encode_text  # type: ignore[assignment]
    try:
        cmpnd.configure(
            api_key=api_key, endpoint=endpoint, project_tags=["capture-review-run"], flush_interval_seconds=1
        )
        cmpnd.auto_instrument()

        # In-process GEPA, so the student LM carries the key litellm spends here.
        program = committee_task.build_program(
            committee_task.STUDENT_3B, lm_kwargs={"api_key": committee_task.bedrock_key()}
        )
        trainset, valset = committee_task.load_examples()
        reflection_lm = dspy.LM(
            committee_task.REFLECTION_MODEL,
            api_key=committee_task.bedrock_key(),
            temperature=1.0,
            max_tokens=8192,
            cache=False,
        )
        gepa = dspy.GEPA(
            metric=committee_task.committee_feedback_metric,
            reflection_lm=reflection_lm,
            max_metric_calls=120,
            reflection_minibatch_size=5,
            num_threads=8,
            track_stats=True,
        )
        gepa.compile(program, trainset=trainset, valset=valset)
    finally:
        cmpnd.shutdown_exporter()
        exporter_mod._encode_text = orig_encode_text  # type: ignore[assignment]

    # Sanity: refuse to overwrite the fixture with a broken capture.
    kinds = [it["kind"] for it in captured]
    n_opt = kinds.count("optimization")
    trace_payloads = [t for it in captured if it["kind"] == "traces_batch" for t in it["payload"]]
    classes = {_module_class(t) for t in trace_payloads}
    if n_opt != 1:
        print(f"expected exactly 1 completed optimization, captured {n_opt}; not writing", file=sys.stderr)
        return 1
    if "GEPA" not in classes:
        print(f"no GEPA optimizer traces captured (module classes={classes}); not writing", file=sys.stderr)
        return 1

    _FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    _FIXTURE.write_bytes(gzip.compress(json.dumps(captured).encode("utf-8")))

    from collections import Counter

    print(f"wrote {_FIXTURE} — {len(captured)} items {dict(Counter(kinds))}")
    print(f"  trace module classes: {dict(Counter(_module_class(t) for t in trace_payloads))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
