#!/usr/bin/env python
"""Replay a captured real optimization run into a review app each deploy.

A live GEPA against a review app (real third-party inference) is the stress suite's
job (tests/real_models/test_optimize_client_committee.py). For per-deploy review data we
instead replay a **captured real run** (real emails, token counts, span trees,
datasets) from `fixtures/review_run.json.gz` — the exact SDK export payloads of one
real run — so every review app is born with a realistic optimization + its traces
near the top of the timeline, for frontend debugging, with no third-party inference.

Alongside that completed run we also plant a `running` and a `failed` run on the
same program (CMP-414), so the program view and the all-optimizations list show
the full optimization lifecycle. Each seeded run keeps the `seed-data` tag plus a
`lifecycle-{complete,running,failed}` role tag.

The `running` run is the completed run's **interrupted twin** (CMP-442): the same
captured job frozen right after iteration 2 — real iterations, candidates, scores
and its own linked traces — sharing the completed run's GEPA `log_dir`. The two
therefore read as one optimization split by a laptop sleep / power cut into a
stuck `running` row plus a separate `completed` row (the duplication the CMP-442
umbrella fixes), with the verisimilitude of real run data rather than a shell.

Each run is made fresh: every trace/span UUID is remapped to a new one, a fresh
`op_` id is reserved from the server and the record PUT to it (the ingest's
reserve-then-PUT shape), the traces are linked to it, and all timestamps are
shifted so the run lands at "now".

Every seeded program is named. The seeder resolves each name to its `p_` id
through `PUT /api/v1/programs/by-name/{name}` and declares that id on the
program's traces, runs and deployments. The replayed run and spans keep the
`program_signature_hash` an older SDK captured. Serve still accepts one, and a
program is never found by it.

Every trace goes out in the fact-only shape the SDK sends: a started fact, a
completion fact once it ended, and its labels as a metadata fact
(serve/scripts/seed_fixtures/submission.py builds them). The captured traces
in the fixture already hold that shape.

Non-gating: any failure logs and exits 0 (the review pipeline must not break on it).

Env: CMPND_E2E_ENDPOINT, CMPND_E2E_API_KEY (the review app URL + key; no LM keys).
"""

from __future__ import annotations

import datetime
import gzip
import json
import logging
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

# The captured fixtures already depend on this repository's serve scripts.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "serve" / "scripts" / "seed_fixtures"))

import several_rlm_calls  # noqa: E402 - found through the path above
from submission import (  # noqa: E402 - found through the path above
    MODULE_CLASS_LABEL,
    complete_spans,
    completion_fact,
    spans_body,
    started_fact,
    trace_body,
    trace_labels,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("seed_review_run")

_FIXTURE = pathlib.Path(__file__).resolve().parent / "fixtures" / "review_run.json.gz"
# Origin tag on ALL seeded rows so seeded data is identifiable as such (never
# confused with real customer runs). Overrides whatever the captured fixture
# carried. Each seeded run also carries a `lifecycle-*` role tag (CMP-414) so its
# place in the lifecycle demo is explicit — and so the failed run reads as
# intentional, not an incident.
_SEED_TAGS = ["seed-data"]
# `golden-path` marks ONLY the data that IS a DSPy-Meetup golden-path demo beat
# (CMP-634) — the completed committee run + its Predict traces, the ReAct
# committee trace, and the RLM notebook (completed + in-progress). It does NOT
# go on the lifecycle running/failed twins or the CMP-187 tool-demo traces, so
# `?tags=golden-path` surfaces exactly the demo tenant, nothing incidental.
_GOLDEN_PATH = "golden-path"
_TAGS_COMPLETE = _SEED_TAGS + [_GOLDEN_PATH, "lifecycle-complete"]
_TAGS_RUNNING = _SEED_TAGS + ["lifecycle-running"]
_TAGS_FAILED = _SEED_TAGS + ["lifecycle-failed"]
_UUID_RE = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_IS_UUID = re.compile(r"^" + _UUID_RE.pattern + r"$")
_TS_KEYS = {"start_time", "end_time", "timestamp"}


def _collect_uuids(obj, acc: set[str]) -> None:
    if isinstance(obj, str):
        if _IS_UUID.match(obj):
            acc.add(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            _collect_uuids(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            _collect_uuids(v, acc)


def _as_dt(v) -> datetime.datetime | None:
    if isinstance(v, (int, float)):
        return datetime.datetime.fromtimestamp(v, tz=datetime.timezone.utc)
    if isinstance(v, str):
        try:
            dt = datetime.datetime.fromisoformat(v)
        except ValueError:
            return None
        # Normalize to UTC-aware so comparison/shift never mixes naive + aware.
        return dt if dt.tzinfo else dt.replace(tzinfo=datetime.timezone.utc)
    return None


def _collect_max_ts(obj, best: datetime.datetime | None) -> datetime.datetime | None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in _TS_KEYS:
                dt = _as_dt(v)
                if dt is not None and (best is None or dt > best):
                    best = dt
            else:
                best = _collect_max_ts(v, best)
    elif isinstance(obj, list):
        for v in obj:
            best = _collect_max_ts(v, best)
    return best


def _shift(v, delta: datetime.timedelta):
    if isinstance(v, (int, float)):
        return v + delta.total_seconds()
    dt = _as_dt(v)
    return (dt + delta).isoformat() if dt is not None else v


def _transform(obj, uuid_map: dict[str, str], delta: datetime.timedelta, opt_run: str, tags: list[str]):
    """Recursively remap UUIDs, shift timestamps, relink to opt_run, drop eval links.

    `tags` (the lifecycle role tags) replaces every project list: a run's
    `project_tags` and a trace's `project` label. A run's singular `project`
    string becomes the shared `seed-data` grouping. Spans carry no labels, so the
    captured fixture has none to rewrite.
    """
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k in _TS_KEYS:
                out[k] = _shift(v, delta)
            elif k == "optimization_run_id":
                out[k] = opt_run
            elif k == "eval_run_id":
                out[k] = None  # evals aren't replayed; don't dangle a reference
            elif k == "project_tags" or (k == "project" and isinstance(v, list)):
                out[k] = list(tags)
            elif k == "project":
                out[k] = _SEED_TAGS[0]
            else:
                out[k] = _transform(v, uuid_map, delta, opt_run, tags)
        return out
    if isinstance(obj, list):
        return [_transform(v, uuid_map, delta, opt_run, tags) for v in obj]
    if isinstance(obj, str) and obj in uuid_map:
        return uuid_map[obj]
    return obj


# A realistic GEPA `log_dir` (== gepa `run_dir`) the resume pair shares. The
# completed run and its interrupted twin are the SAME job (CMP-442): a laptop
# sleep / power cut split one optimization into a stuck `running` row plus a
# separate `completed` row, keyed on this directory. Both declare the committee
# program's `p_` id; the shared `log_dir` is what makes them read as one
# interrupted-then-resumed job.
_LOG_DIR = "/home/researcher/gepa_runs/committee-3b"

# Freeze the captured run right after iteration 2 — the point where GEPA has
# already discovered its best candidate (idx 1, val 0.9 at metric-call 40) but
# has not yet run iteration 3. `_INTERRUPT_METRIC_CALLS` doubles as how many
# traces (the earliest by start_time) the interrupted run keeps, so its linked
# trace count reads like a real run stopped partway, not a fresh shell.
_INTERRUPT_ITERATIONS = 2
_INTERRUPT_METRIC_CALLS = 60


def _with_log_dir(opt: dict) -> dict:
    """Return a copy of the optimization payload with `_LOG_DIR` in its config."""
    cfg = dict(opt.get("config") or {})
    cfg["log_dir"] = _LOG_DIR
    out = dict(opt)
    out["config"] = cfg
    return out


def _interrupted_variant(opt: dict) -> dict:
    """Freeze the captured completed run as it would look mid-flight, interrupted
    right after iteration 2 — a rich `running` row (real iterations, candidates,
    scores, and — seeded separately — linked traces), not a zeroed shell. Shares
    the completed run's `log_dir` so the two rows read as one job split by a
    crash. Pure (no network); returns a new dict, input not mutated.
    """
    v = _with_log_dir(opt)
    iterations = list(v.get("iterations") or [])[:_INTERRUPT_ITERATIONS]
    candidates = [
        c for c in (v.get("candidates") or []) if int(c.get("discovery_iteration") or 0) <= _INTERRUPT_METRIC_CALLS
    ]
    kept_idx = {int(c["candidate_idx"]) for c in candidates}

    v["status"] = "running"
    v["end_time"] = None
    v["duration_ms"] = None
    v["error_message"] = ""
    v["iterations"] = iterations
    v["candidates"] = candidates
    v["total_iterations"] = len(iterations)
    v["total_candidates"] = len(candidates)
    v["current_metric_calls"] = _INTERRUPT_METRIC_CALLS
    v["total_metric_calls"] = _INTERRUPT_METRIC_CALLS
    v["pareto_frontier"] = [i for i in (v.get("pareto_frontier") or []) if i in kept_idx]
    # The best candidate (idx 1) is discovered by the interrupt, so its score is
    # already known — keep it. If a future interrupt point predated the best,
    # fall back to the seed rather than showing a not-yet-found score.
    if v.get("best_candidate_idx") not in kept_idx:
        v["best_candidate_idx"] = 0
        v["best_score"] = None
    return v


def _lifecycle_variant(opt: dict, status: str) -> dict:
    """Derive an errored (`failed`) header from a captured completed optimization
    payload — the SAME shape the live SDK posts on failure. Pure (no network);
    the caller has already run the payload through `_transform`. Returns a new
    dict; the input is not mutated. (The `running` lifecycle row is built richly
    by `_interrupted_variant` instead — a real mid-flight freeze, not a shell.)
    """
    v = dict(opt)
    v["status"] = status
    if status == "failed":
        # Terminal but errored: keep the timing, surface an explicit,
        # obviously-intentional error so a seeded failure never reads as an
        # incident someone should chase.
        v["best_candidate_idx"] = None
        v["best_score"] = None
        v["error_message"] = "Seeded lifecycle-failed demo run (project tag lifecycle-failed) — not a real failure."
    return v


def _first_n_trace_ids(parts: list, n: int) -> set[str]:
    """The earliest `n` trace_ids by start_time across the captured traces — the
    subset an interrupted run would have produced before it was killed."""
    traces: list[dict] = []
    for p in parts:
        if p["kind"] == "traces_batch":
            traces.extend(p["payload"])
    traces.sort(key=lambda t: t["started_fact"]["start_time"])
    return {t["trace_id"] for t in traces[:n] if t.get("trace_id")}


# The captured "DistrictCounter" RLM run, shared with the local seeder:
# serve/scripts/seed_fixtures/rlm_district_counter.json (repo root is two
# levels up from this script). Loaded lazily inside _notebook_trace so a
# missing file degrades to skipping the notebook seed, not an import error.
_RLM_FIXTURE = (
    pathlib.Path(__file__).resolve().parents[2] / "serve" / "scripts" / "seed_fixtures" / "rlm_district_counter.json"
)

# Two flat-replay fixtures (CMP-187), shared with the local seeder
# (serve/scripts/seed_fixtures/traces.py make_source_categorizer_trace /
# make_tool_kind_demo_trace). Unlike _RLM_FIXTURE (pre-digested turns), these
# are a flat list of spans carrying lid/parent/start_ns + ingest fields, so
# _replay_flat_fixture just remaps ids + offsets timings. Loaded lazily so a
# missing file degrades to skipping that seed.
_SOURCE_CATEGORIZER_FIXTURE = (
    pathlib.Path(__file__).resolve().parents[2] / "serve" / "scripts" / "seed_fixtures" / "rlm_source_categorizer.json"
)
_TOOL_KIND_DEMO_FIXTURE = (
    pathlib.Path(__file__).resolve().parents[2] / "serve" / "scripts" / "seed_fixtures" / "tool_kind_demo.json"
)
# A dspy.ReAct(ExtractCommittee) run (email_body->committee) that reasons, calls
# a `lookup_disclaimer` tool to pull the "Paid for by" line, then extracts the
# committee (CMP-634 golden-path). Flat-replay format like the two fixtures
# above; module_class "ReAct" so the sidebar/Type badge reads ReAct. Loaded
# lazily so a missing file degrades to skipping that seed.
_REACT_COMMITTEE_FIXTURE = (
    pathlib.Path(__file__).resolve().parents[2] / "serve" / "scripts" / "seed_fixtures" / "react_committee.json"
)


def _notebook_trace(now: datetime.datetime) -> dict:
    """The captured "DistrictCounter" dspy.RLM run as a review-app seed trace
    so every review app can exercise the notebook view (CMP-372) — the
    captured optimization run in review_run.json.gz has no REPL trajectory.
    Loads the same fixture the local seeder uses
    (serve/scripts/seed_fixtures/traces.py make_rlm_trace) and builds the
    same 33-span shape: an RLM.forward root carrying outputs.trajectory, with
    a Predict.forward wrapping ChatAdapter.format → LM.__call__ →
    ChatAdapter.parse per REPL turn (real durations + LM tokens, no
    code-fired rlm.subcalls, so the notebook subcall count is 0).
    """
    fx = json.loads(_RLM_FIXTURE.read_text())
    trajectory = fx["trajectory"]
    turns = fx["turns"]
    model = fx["model_name"]
    trace_id = str(uuid.uuid4())
    total_ns = fx["total_duration_ns"]

    def at(ns: int) -> str:
        return (now + datetime.timedelta(microseconds=ns / 1000)).isoformat()

    ctx = fx["inputs"].get("context")
    context_str = ctx.get("_preview", "") if isinstance(ctx, dict) else (ctx or "")

    root_id = str(uuid.uuid4())
    # Root RLM span: carries the trajectory + answer fields. span_type "rlm",
    # name/module_type/module_name all "RLM" (the DSPy class) so the
    # /ui/programs Type column and sidebar badge both read "RLM".
    spans: list[dict] = [
        {
            "span_id": root_id,
            "trace_id": trace_id,
            "parent_span_id": None,
            "name": "RLM.forward",
            "span_type": "rlm",
            "start_time": at(0),
            "end_time": at(total_ns),
            "duration_ns": total_ns,
            "status": "ok",
            "module_type": "RLM",
            "module_name": "RLM",
            "signature_name": fx["signature_name"],
            "program_signature_hash": fx["program_signature_hash"],
            "signature_instructions": fx["instructions"],
            "signature_input_fields": fx["input_fields"],
            "signature_output_fields": fx["output_fields"],
            "inputs": json.dumps({"context": context_str}),
            "outputs": {"trajectory": trajectory, **fx["answer_fields"]},
        },
    ]

    def adapter_span(parent: str, name: str, span_type: str, start: int, dur: int) -> dict:
        return {
            "span_id": str(uuid.uuid4()),
            "trace_id": trace_id,
            "parent_span_id": parent,
            "name": name,
            "span_type": span_type,
            "start_time": at(start),
            "end_time": at(start + dur),
            "duration_ns": dur,
            "status": "ok",
        }

    gap_ns = 50_000_000
    cursor = 0
    for turn, step in enumerate(trajectory):
        t = turns[turn]
        p_start = cursor
        p_end = p_start + t["predict_ns"]
        predict_id = str(uuid.uuid4())
        spans.append(
            {
                "span_id": predict_id,
                "trace_id": trace_id,
                "parent_span_id": root_id,
                "name": "Predict.forward",
                "span_type": "predict",
                "module_type": "Predict",
                "module_name": "Predict",
                "start_time": at(p_start),
                "end_time": at(p_end),
                "duration_ns": t["predict_ns"],
                "status": "ok",
                "outputs": {"reasoning": step["reasoning"], "code": step["code"]},
            }
        )
        spans.append(adapter_span(predict_id, "ChatAdapter.format", "adapter_format", p_start, t["format_ns"]))
        lm_start = p_start + t["format_ns"]
        lm_tokens = t["lm_tokens"]
        completion = lm_tokens // 10
        prompt = lm_tokens - completion
        spans.append(
            {
                "span_id": str(uuid.uuid4()),
                "trace_id": trace_id,
                "parent_span_id": predict_id,
                "name": "LM.__call__",
                "span_type": "lm_call",
                "start_time": at(lm_start),
                "end_time": at(lm_start + t["lm_ns"]),
                "duration_ns": t["lm_ns"],
                "status": "ok",
                "model_name": model,
                "model_provider": "bedrock",
                "prompt_tokens": prompt,
                "completion_tokens": completion,
                "total_tokens": lm_tokens,
            }
        )
        spans.append(
            adapter_span(predict_id, "ChatAdapter.parse", "adapter_parse", p_end - t["parse_ns"], t["parse_ns"])
        )
        cursor = p_end + gap_ns

    return trace_body(
        trace_id,
        started_fact(
            at(0),
            signature_name=fx["signature_name"],
            signature_input_fields=fx["input_fields"],
            signature_output_fields=fx["output_fields"],
            root_span_type="rlm",
        ),
        completion=completion_fact(at(total_ns), status="ok", duration_ns=total_ns),
        # The DSPy module class drives the programs Type column and sidebar badge.
        labels=trace_labels(projects=_SEED_TAGS + [_GOLDEN_PATH, "notebook-demo"], module_class="RLM"),
        spans=spans,
    )


def _notebook_trace_in_progress(now: datetime.datetime) -> dict:
    """A SECOND DistrictCounter RLM trace, frozen mid-flight as an `in_progress`
    live-notebook (CMP-634) so the review app demonstrates the live-streaming
    autofill alongside the completed run from _notebook_trace.

    Built from the same fixture but keeping only the first half of the REPL
    turns, with no authoritative trajectory on the root and no answer fields —
    so serve's ParseNotebook reconstructs a *partial* notebook from the Predict
    turn children, and a trace with no completion fact (+ root span_type "rlm")
    renders as the "running" notebook with the live spinner (serve traces.templ
    notebookPanel: Partial && Live). The root span carries no end_time either,
    the shape a real live trace has.

    start_time is `now` so it reads as freshly in-flight. A background sweep in
    serve settles stale in_progress traces after ~15m; review apps are seeded
    fresh per PR, so this trace is comfortably inside that window when a reviewer
    opens it — no sweep change needed.
    """
    fx = json.loads(_RLM_FIXTURE.read_text())
    trajectory = fx["trajectory"]
    turns = fx["turns"]
    model = fx["model_name"]
    trace_id = str(uuid.uuid4())
    # Keep the first half of the turns; the run is "still going".
    kept = max(1, len(trajectory) // 2)

    def at(ns: int) -> str:
        return (now + datetime.timedelta(microseconds=ns / 1000)).isoformat()

    ctx = fx["inputs"].get("context")
    context_str = ctx.get("_preview", "") if isinstance(ctx, dict) else (ctx or "")

    root_id = str(uuid.uuid4())
    # Root RLM span: in_progress, NO end_time, and NO outputs.trajectory — an
    # authoritative trajectory would make serve build a *complete* notebook; its
    # absence routes ParseNotebook to the partial (running) reconstruction.
    spans: list[dict] = [
        {
            "span_id": root_id,
            "trace_id": trace_id,
            "parent_span_id": None,
            "name": "RLM.forward",
            "span_type": "rlm",
            "start_time": at(0),
            # The span status CHECK allows only unset/ok/error (in_progress is a
            # trace-level status). A still-running root span is "unset" — the
            # trace-level "in_progress" below is what drives the live notebook.
            "status": "unset",
            "module_type": "RLM",
            "module_name": "RLM",
            "signature_name": fx["signature_name"],
            "program_signature_hash": fx["program_signature_hash"],
            "signature_instructions": fx["instructions"],
            "signature_input_fields": fx["input_fields"],
            "signature_output_fields": fx["output_fields"],
            "inputs": json.dumps({"context": context_str}),
        },
    ]

    def adapter_span(parent: str, name: str, span_type: str, start: int, dur: int) -> dict:
        return {
            "span_id": str(uuid.uuid4()),
            "trace_id": trace_id,
            "parent_span_id": parent,
            "name": name,
            "span_type": span_type,
            "start_time": at(start),
            "end_time": at(start + dur),
            "duration_ns": dur,
            "status": "ok",
        }

    gap_ns = 50_000_000
    cursor = 0
    for turn in range(kept):
        step = trajectory[turn]
        t = turns[turn]
        p_start = cursor
        p_end = p_start + t["predict_ns"]
        predict_id = str(uuid.uuid4())
        spans.append(
            {
                "span_id": predict_id,
                "trace_id": trace_id,
                "parent_span_id": root_id,
                "name": "Predict.forward",
                "span_type": "predict",
                "module_type": "Predict",
                "module_name": "Predict",
                "start_time": at(p_start),
                "end_time": at(p_end),
                "duration_ns": t["predict_ns"],
                "status": "ok",
                "outputs": {"reasoning": step["reasoning"], "code": step["code"]},
            }
        )
        spans.append(adapter_span(predict_id, "ChatAdapter.format", "adapter_format", p_start, t["format_ns"]))
        lm_start = p_start + t["format_ns"]
        lm_tokens = t["lm_tokens"]
        completion = lm_tokens // 10
        prompt = lm_tokens - completion
        spans.append(
            {
                "span_id": str(uuid.uuid4()),
                "trace_id": trace_id,
                "parent_span_id": predict_id,
                "name": "LM.__call__",
                "span_type": "lm_call",
                "start_time": at(lm_start),
                "end_time": at(lm_start + t["lm_ns"]),
                "duration_ns": t["lm_ns"],
                "status": "ok",
                "model_name": model,
                "model_provider": "bedrock",
                "prompt_tokens": prompt,
                "completion_tokens": completion,
                "total_tokens": lm_tokens,
            }
        )
        spans.append(
            adapter_span(predict_id, "ChatAdapter.parse", "adapter_parse", p_end - t["parse_ns"], t["parse_ns"])
        )
        cursor = p_end + gap_ns

    # No completion fact: a live trace has not closed, so serve renders the
    # running notebook.
    return trace_body(
        trace_id,
        started_fact(
            at(0),
            signature_name=fx["signature_name"],
            signature_input_fields=fx["input_fields"],
            signature_output_fields=fx["output_fields"],
            root_span_type="rlm",
        ),
        labels=trace_labels(projects=_SEED_TAGS + [_GOLDEN_PATH, "notebook-demo", "in-progress"], module_class="RLM"),
        spans=spans,
    )


def _replay_flat_fixture(
    fixture_path: pathlib.Path,
    now: datetime.datetime,
    module_class: str,
    project_tags: list[str],
) -> dict:
    """Replay a flat-format fixture (list of spans with lid/parent/start_ns/
    duration_ns + ingest fields) as a review-app seed trace. Mirrors
    make_source_categorizer_trace / make_tool_kind_demo_trace in the local
    seeder, parameterized so both CMP-187 fixtures share one path. Mints a
    fresh trace_id, maps every local id to a fresh uuid (parent_span_id via
    that map, null for the root), offsets each span's start_ns by `now` with
    the same at() helper the other seeds use, and copies the remaining fields
    verbatim into the ingest span shape. Returns the same trace-payload dict
    shape as _notebook_trace.
    """
    fx = json.loads(fixture_path.read_text())
    root = fx[0]
    trace_id = str(uuid.uuid4())
    total_ns = root["duration_ns"]

    def at(ns: int) -> str:
        return (now + datetime.timedelta(microseconds=ns / 1000)).isoformat()

    id_map = {s["lid"]: str(uuid.uuid4()) for s in fx}
    skip_keys = {"lid", "parent", "start_ns", "signature_summary"}

    spans: list[dict] = []
    for s in fx:
        parent_lid = s["parent"]
        span: dict = {
            "span_id": id_map[s["lid"]],
            "trace_id": trace_id,
            "parent_span_id": id_map[parent_lid] if parent_lid is not None else None,
            "start_time": at(s["start_ns"]),
            "end_time": at(s["start_ns"] + s["duration_ns"]),
        }
        for k, v in s.items():
            if k not in skip_keys:
                span[k] = v
        spans.append(span)

    return trace_body(
        trace_id,
        started_fact(
            at(0),
            signature_name=root["signature_name"],
            signature_input_fields=root["signature_input_fields"],
            signature_output_fields=root["signature_output_fields"],
        ),
        completion=completion_fact(at(total_ns), status="ok", duration_ns=total_ns),
        # The DSPy module class drives the programs Type column and sidebar badge.
        labels=trace_labels(projects=project_tags, module_class=module_class),
        spans=spans,
    )


# The name of each program the seed plants. The seeder resolves each to its p_ id
# and declares that id; a review app makes each program on its first seed.
_PROGRAM_COMMITTEE = "committee-extractor"
_PROGRAM_DISTRICT_COUNTER = "district-counter"
_PROGRAM_SOURCE_CATEGORIZER = "source-categorizer"
_PROGRAM_TOOL_KIND_DEMO = "tool-kind-demo"
_PROGRAM_REACT_COMMITTEE = "react-committee"


def _declare_program(payload: dict, program_id: str | None) -> dict:
    """A copy of an optimization run payload that declares ``program_id``.
    With no id, the copy declares no program."""
    out = dict(payload)
    if program_id is not None:
        out["program_id"] = program_id
    return out


def _declare_trace(trace: dict, key: str, value: str | None) -> dict:
    """Declare one run reference, such as ``program_id``, on a trace's started fact
    and on each of its spans, which carry their own. With no value, the trace
    declares nothing. Returns the trace, changed in place."""
    if value is not None:
        trace["started_fact"][key] = value
        for span in trace.get("spans", []):
            span[key] = value
    return trace


def _module_class(trace: dict) -> str | None:
    """The root module class a trace's metadata facts set last."""
    found = None
    for fact in trace.get("metadata_facts") or []:
        found = ((fact.get("labels") or {}).get("set") or {}).get(MODULE_CLASS_LABEL, found)
    return found


def _declare_program_traces(traces: list, module_class: str, program_id: str | None) -> list:
    """Copies of the captured traces that declare ``program_id`` on the run's program
    traces: those whose root module is the run's program class. The optimizer's own
    traces (GEPA) belong to no program and stay undeclared."""
    copies = [json.loads(json.dumps(t)) for t in traces]
    for trace in copies:
        if _module_class(trace) == module_class:
            _declare_trace(trace, "program_id", program_id)
    return copies


def _ensure_program(endpoint: str, api_key: str, name: str) -> str | None:
    """The p_ id of the program named ``name``, made on first use. Non-gating:
    None on any failure, and the seed goes on without the program."""
    try:
        _status, resp = _post(
            endpoint, "/api/v1/programs/by-name/" + urllib.parse.quote(name, safe=""), {}, api_key, method="PUT"
        )
    except Exception as exc:  # noqa: BLE001 - non-gating, matches the seeder's philosophy
        log.warning("resolve program %s failed (non-gating): %s", name, exc)
        return None
    program_id = resp.get("program_id") if isinstance(resp, dict) else None
    if not program_id:
        log.warning("resolve program %s returned no id", name)
    return program_id


def _post(endpoint: str, path: str, payload, api_key: str, method: str = "POST"):
    # Each span carries its own context; a captured span lacks what later
    # releases send, such as its tags and usage evidence.
    if path == "/api/v1/traces":
        for trace in payload:
            complete_spans(trace["spans"], trace["trace_id"])
    elif path.startswith("/api/v1/traces/") and path.endswith("/spans"):
        payload = spans_body(path.split("/")[-2], payload["spans"])
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint + path,
        data=body,
        method=method,
        headers={"Content-Type": "application/json", "X-API-Key": api_key},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 - fixed https endpoint from env
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise RuntimeError(f"{method} {path} returned HTTP {exc.code}: {detail!r}") from exc


def _reserve_optimization(endpoint: str, api_key: str) -> str | None:
    """Reserve an `op_` id. The seeder needs the id BEFORE it builds a payload —
    every trace it plants is stamped with it — which is exactly the shape
    reserve-then-PUT gives it, rather than posting a record to learn its own id."""
    status, resp = _post(endpoint, "/api/v1/optimizations/reserve", {"optimizer_type": "gepa"}, api_key)
    run_id = resp.get("optimization_run_id")
    if not run_id:
        log.warning("optimization reserve returned no id (status %s)", status)
        return None
    return run_id


def _create_deployment(endpoint: str, api_key: str, program_id: str) -> str | None:
    """Create a real deployment row (no ZIP upload) and return its `d_…` id.

    The traces-index Deployment filter (CMP-277) reads distinct deployment_id
    off traces, and the ingest sanitizer strips any deployment_id that isn't a
    real deployment for the org — so seeded traces need real rows to point at.
    A create-only POST suffices; the row exists (pending upload) and the
    sanitizer accepts its id. The program id, which the route requires, lets the
    filter menu + Deployments page resolve a human program-name label.
    Non-gating: returns None on any failure so the seed proceeds without the
    deployment dimension.
    """
    payload = {
        "program_id": program_id,
        "lm": {"model": "openai/gpt-4o"},
        "metadata": {"seed": "true"},
    }
    try:
        _status, resp = _post(endpoint, "/api/v1/deployments", payload, api_key)
        return resp.get("deployment_id") if isinstance(resp, dict) else None
    except Exception as exc:  # noqa: BLE001 - non-gating, matches the seeder's philosophy
        log.warning("deployment create failed (non-gating): %s", exc)
        return None


def _stamp_deployments(traces: list[dict], dep_for) -> None:
    """Stamp ~2/3 of the traces with the deployment for their own program (every
    third trace left unstamped for a visible deployed/undeployed mix), keying on
    each trace's declared program_id so a deployment's traces coherently share
    its program. `dep_for(program_id) -> id | None` lazily creates + caches one
    deployment per program. No-op for traces that declare no program."""
    for i, trace in enumerate(traces):
        if i % 3 == 0:
            continue
        program_id = trace["started_fact"].get("program_id")
        if not program_id:
            continue
        _declare_trace(trace, "deployment_id", dep_for(program_id))


def main() -> int:
    endpoint = (os.getenv("CMPND_E2E_ENDPOINT") or "").rstrip("/")
    api_key = os.getenv("CMPND_E2E_API_KEY") or ""
    if not endpoint or not api_key:
        log.warning("CMPND_E2E_ENDPOINT / CMPND_E2E_API_KEY unset; nothing to seed")
        return 0

    try:
        # Lazily create one real deployment row per program the first time a
        # trace of that program is stamped, tied to the program so the filter
        # menu + Deployments page resolve a human program-name label. The ingest
        # sanitizer strips any id without a backing row, so real rows are
        # required for the traces-index Deployment filter (CMP-277). Review apps
        # run CMPND_DEPLOY_BACKEND=lambda, so the create forwards through the
        # per-PR deploy stack; non-gating (cached None) if that's down.
        dep_cache: dict[str, str | None] = {}

        def dep_for(program_id: str) -> str | None:
            if program_id not in dep_cache:
                dep_cache[program_id] = _create_deployment(endpoint, api_key, program_id)
            return dep_cache[program_id]

        parts = json.loads(gzip.decompress(_FIXTURE.read_bytes()))

        acc: set[str] = set()
        max_ts: datetime.datetime | None = None
        for p in parts:
            _collect_uuids(p["payload"], acc)
            max_ts = _collect_max_ts(p["payload"], max_ts)
        uuid_map = {u: str(uuid.uuid4()) for u in acc}
        now = datetime.datetime.now(datetime.timezone.utc)
        delta = (now - max_ts) if max_ts else datetime.timedelta(0)

        # 1) Create the completed optimization run: reserve the id, then PUT the
        # record to it. It carries the shared `log_dir` so its interrupted twin
        # (step 3) reads as the same job.
        opt = next(p for p in parts if p["kind"] == "optimization")
        # The captured run optimizes one program, whose root module class the run
        # records as its program_name. Its runs and program traces declare it.
        committee_class = opt["payload"].get("program_name") or "Predict"
        committee_id = _ensure_program(endpoint, api_key, _PROGRAM_COMMITTEE)
        new_op = _reserve_optimization(endpoint, api_key)
        if not new_op:
            log.warning("could not reserve an optimization run id; aborting seed")
            return 0
        opt_payload = _transform(
            _declare_program(_with_log_dir(opt["payload"]), committee_id),
            uuid_map,
            delta,
            opt_run=new_op,
            tags=_TAGS_COMPLETE,
        )
        _post(endpoint, f"/api/v1/optimizations/{new_op}", opt_payload, api_key, method="PUT")
        log.info("seeded optimization run %s", new_op)

        # 2) Replay its traces / spans, linked to the new run.
        n_traces = n_spans = 0
        for p in parts:
            if p["kind"] == "traces_batch":
                payload = [
                    _transform(item, uuid_map, delta, new_op, _TAGS_COMPLETE)
                    for item in _declare_program_traces(p["payload"], committee_class, committee_id)
                ]
                _stamp_deployments(payload, dep_for)
                _post(endpoint, "/api/v1/traces", payload, api_key)
                n_traces += len(payload)
            elif p["kind"] == "spans":
                old = _UUID_RE.search(p["path"])
                trace_uuid = uuid_map.get(old.group(0), old.group(0)) if old else ""
                payload = _transform(p["payload"], uuid_map, delta, new_op, _TAGS_COMPLETE)
                _post(endpoint, f"/api/v1/traces/{trace_uuid}/spans", payload, api_key)
                n_spans += 1
        log.info("seeded %d traces, %d span-batches -> %s", n_traces, n_spans, new_op)

        # 3) Plant the interrupted twin of the completed run — a rich `running`
        # row frozen right after iteration 2 (real iterations/candidates/scores
        # + its own linked traces), sharing the completed run's `log_dir` so the
        # two read as one job split by a crash (the CMP-442 bug the umbrella
        # fixes). Fresh UUIDs so its children can't collide with the completed
        # run's.
        umap = {u: str(uuid.uuid4()) for u in acc}
        running_op = _reserve_optimization(endpoint, api_key)
        if running_op:
            interrupted = _transform(
                _declare_program(_interrupted_variant(opt["payload"]), committee_id),
                umap,
                delta,
                opt_run=running_op,
                tags=_TAGS_RUNNING,
            )
            code, _ = _post(endpoint, f"/api/v1/optimizations/{running_op}", interrupted, api_key, method="PUT")
            log.info("seeded running (interrupted) optimization run %s", running_op)
            keep = _first_n_trace_ids(parts, _INTERRUPT_METRIC_CALLS)
            n_it = 0
            for p in parts:
                if p["kind"] == "traces_batch":
                    kept = [
                        t
                        for t in _declare_program_traces(p["payload"], committee_class, committee_id)
                        if t.get("trace_id") in keep
                    ]
                    if kept:
                        payload = [_transform(item, umap, delta, running_op, _TAGS_RUNNING) for item in kept]
                        _post(endpoint, "/api/v1/traces", payload, api_key)
                        n_it += len(payload)
                elif p["kind"] == "spans":
                    old = _UUID_RE.search(p["path"])
                    if old and old.group(0) in keep:
                        trace_uuid = umap.get(old.group(0), old.group(0))
                        payload = _transform(p["payload"], umap, delta, running_op, _TAGS_RUNNING)
                        _post(endpoint, f"/api/v1/traces/{trace_uuid}/spans", payload, api_key)
            log.info("seeded %d traces for the interrupted run %s", n_it, running_op)

            # Live-progress scalars (CMP-556) so the review app demonstrates the
            # in-flight card — mini-batch line, "N accepted · M rejected"
            # proposals line, ETA, and the metric-call budget bar — plus the
            # running-run search-effort cell that now reads these scalars. The
            # twin already carries real iterations, so the score chart grows
            # from those; this only adds the run-row scalars the PATCH path
            # owns. Additive and non-gating, like the rest of the seed.
            live_progress = {
                "minibatch_index": _INTERRUPT_ITERATIONS,
                "candidates_accepted": 1,
                "candidates_rejected": 1,
                "eta_seconds": 90,
            }
            pcode, _ = _post(
                endpoint, f"/api/v1/optimizations/{running_op}/progress", live_progress, api_key, method="PATCH"
            )
            log.info("patched live progress onto running run %s (status %s)", running_op, pcode)
        else:
            log.warning("running (interrupted) seed could not reserve an id")

        # A failed run on the SAME program so every review app shows the full
        # lifecycle (CMP-414). Header-only (no traces); the lifecycle-* tag marks
        # it intentional, never an incident.
        umap = {u: str(uuid.uuid4()) for u in acc}
        rid = _reserve_optimization(endpoint, api_key)
        if rid:
            failed = _lifecycle_variant(
                _transform(_declare_program(opt["payload"], committee_id), umap, delta, rid, _TAGS_FAILED), "failed"
            )
            code, _ = _post(endpoint, f"/api/v1/optimizations/{rid}", failed, api_key, method="PUT")
            log.info("seeded failed optimization run %s (status %s)", rid, code)
        else:
            log.warning("failed seed could not reserve an id")

        # 4) Plant a synthetic RLM (predict-with-REPL) trace so the notebook
        # view (CMP-372) has trajectory data to render — the captured
        # optimization run has none. Unlinked to any optimization run.
        district_counter_id = _ensure_program(endpoint, api_key, _PROGRAM_DISTRICT_COUNTER)
        notebook_batch = [_declare_trace(_notebook_trace(now), "program_id", district_counter_id)]
        _stamp_deployments(notebook_batch, dep_for)
        code, _ = _post(endpoint, "/api/v1/traces", notebook_batch, api_key)
        log.info("seeded RLM notebook trace (status %s)", code)

        # 4a) Plant a SECOND DistrictCounter RLM trace, frozen mid-flight as an
        # in_progress live notebook (CMP-634) so the demo shows the live-streaming
        # autofill next to the completed run above. No end_time, partial trajectory,
        # status in_progress → serve renders the "running" notebook. Left unstamped
        # (a live run predates any deployment link).
        code, _ = _post(
            endpoint,
            "/api/v1/traces",
            [_declare_trace(_notebook_trace_in_progress(now), "program_id", district_counter_id)],
            api_key,
        )
        log.info("seeded in-progress RLM notebook trace (status %s)", code)

        # 4a') Plant the run with four RLM calls twice: finished, and
        # open with two of its inner calls ended. The open one reads "Stale" 15
        # minutes after the seed; several_rlm_calls.py --live replays it on demand.
        learner_id = _ensure_program(endpoint, api_key, several_rlm_calls.PROGRAM_NAME)
        learner_tags = _SEED_TAGS + ["several-rlm-calls"]
        several = []
        for moment in (4, 3):
            start = now - datetime.timedelta(seconds=several_rlm_calls.MOMENTS[moment])
            several.append(several_rlm_calls.trace_at(moment, start, program_id=learner_id, tags=learner_tags))
        code, _ = _post(endpoint, "/api/v1/traces", several, api_key)
        log.info("seeded the several-RLM-calls traces (status %s)", code)

        # 4b) Plant the two CMP-187 tool-span demo traces so every review app
        # shows RLM tool spans (SourceCategorizer, with a vision sub-LLM nested
        # under Tool.inspect_page) and the function-tool vs module-tool
        # differentiation (ToolKindDemo). Each degrades to a skip if its shared
        # fixture is absent, rather than taking the seed down.
        tool_demos: list[dict] = []
        if _SOURCE_CATEGORIZER_FIXTURE.exists():
            tool_demos.append(
                _declare_trace(
                    _replay_flat_fixture(
                        _SOURCE_CATEGORIZER_FIXTURE,
                        now,
                        "RLM",
                        _SEED_TAGS + ["tool-demo"],
                    ),
                    "program_id",
                    _ensure_program(endpoint, api_key, _PROGRAM_SOURCE_CATEGORIZER),
                )
            )
        else:
            log.warning("skipping SourceCategorizer seed: fixture missing at %s", _SOURCE_CATEGORIZER_FIXTURE)
        if _TOOL_KIND_DEMO_FIXTURE.exists():
            tool_demos.append(
                _declare_trace(
                    _replay_flat_fixture(
                        _TOOL_KIND_DEMO_FIXTURE,
                        now,
                        "ToolKindDemo",
                        _SEED_TAGS + ["tool-demo"],
                    ),
                    "program_id",
                    _ensure_program(endpoint, api_key, _PROGRAM_TOOL_KIND_DEMO),
                )
            )
        else:
            log.warning("skipping ToolKindDemo seed: fixture missing at %s", _TOOL_KIND_DEMO_FIXTURE)
        # A dspy.ReAct(ExtractCommittee) trace (CMP-634): reasons, calls a
        # `lookup_disclaimer` tool to pull the "Paid for by" line, then extracts
        # the committee — the tool-span ReAct exemplar the golden-path demo lacked.
        if _REACT_COMMITTEE_FIXTURE.exists():
            tool_demos.append(
                _declare_trace(
                    _replay_flat_fixture(
                        _REACT_COMMITTEE_FIXTURE,
                        now,
                        "ReAct",
                        _SEED_TAGS + [_GOLDEN_PATH, "react-demo"],
                    ),
                    "program_id",
                    _ensure_program(endpoint, api_key, _PROGRAM_REACT_COMMITTEE),
                )
            )
        else:
            log.warning("skipping ReAct committee seed: fixture missing at %s", _REACT_COMMITTEE_FIXTURE)
        if tool_demos:
            _stamp_deployments(tool_demos, dep_for)
            code, _ = _post(endpoint, "/api/v1/traces", tool_demos, api_key)
            log.info("seeded %d CMP-187 tool-demo trace(s) (status %s)", len(tool_demos), code)
    except Exception as exc:  # noqa: BLE001 - non-gating; review apps are ephemeral
        log.warning("review seed failed (non-gating): %s", exc)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
