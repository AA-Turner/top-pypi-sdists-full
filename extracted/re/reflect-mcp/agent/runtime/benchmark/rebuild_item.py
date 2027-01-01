# @scry.bind rebuild-run-controller~4eb8a72d design.advanced-benchmark-suite~c41949b3#6.1 run-record fields and A3
# <!-- @scry.entry
# id: code.rebuild-item-record~9df596af
# kind: code
# status: active
# weight: 0.75
# tags:
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:advanced-benchmarks"
#   - "advanced-benchmarks"
#   - "rebuild-item"
#   - "run-records"
#   - "anomaly-A3"
#   - "U5"
# summary: >
#   The rebuild item type of the benchmark controller, minus the box
#   steps: RebuildItem loaded from agent/benchmark-private/<item>/ and
#   its item spec doc (spec hash, wall-clock estimate, builder
#   directive), the preflight refusals (no builder cap, no per-wake
#   cap, no benchmark-web image id, an archive leak), the mapping of
#   grade_rebuild.py exit codes to run errors, the run record with every
#   design 6.1 field, anomaly A3 from earlier records of the same item
#   and spec hash, and the architect message on a non-empty anomalies
#   list. Also: RebuildItem, load_rebuild_item, RebuildRefused,
#   preflight, web_image_id, grader exit codes, grader-uncalibrated,
#   grader-spend-refused, grade-bad-input, g4-missing, g4-incomplete,
#   build_record, compute_a3, anomaly_message, Revisit question 215.
# rationale: >
#   Keeps the parts of a rebuild run that need no box testable without
#   SSH or DigitalOcean, and keeps every default that an open question
#   could change (cap, web policy) a run parameter instead of a constant.
# applies: >
#   starting a rebuild benchmark run, reading a rebuild run record,
#   changing how grader exit codes are recorded, changing anomaly A3,
#   adding a field to advanced run records
# seeded_questions:
#   - "Why was the rebuild run refused before provisioning?"
#   - "How is anomaly A3 computed?"
#   - "What does a rebuild run record hold?"
#   - "grade_rebuild exit code 4 run record error"
# depends_on:
#   - "design.advanced-benchmark-suite~c41949b3"
#   - "code.benchmark-run-records~ad3dd27f"
# @scry.entry.end -->
"""Rebuild item type: loading, preflight, grader result, record, A3."""
from __future__ import annotations

import hashlib
import os
import re
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agent.runtime.benchmark import run_records

PRIVATE_DIR = "agent/benchmark-private"
SPECS_DIR = "agent/specs"
WEB_VARIANT = "benchmark-web"
A3_MIN_OTHER_RUNS = 2
A3_FACTOR = 3
A3_MIN_CALLS = 30
ARCHITECT = "architect"

# grade_rebuild.py exit codes (its docstring) -> run error, per architect
# addendum 5725abf0. 0 is graded; 1 is calibration rejected (--calibrate only).
GRADER_ERRORS = {2: "grade-bad-input", 3: "grader-spend-refused", 4: "grader-uncalibrated"}


NO_WEB_IMAGE = ("no benchmark-web image id: set BENCHMARK_WEB_IMAGE_ID or write the snapshot "
                "id to the secrets file benchmark-web-image-id (the snapshot is made in U6 or U7)")


class RebuildRefused(ValueError):
    """A rebuild run that may not start; raised before provisioning."""


@dataclass(frozen=True)
class RebuildItem:
    item: str
    item_dir: Path
    spec_hash: str
    bundle_version: str
    spec_doc_id: str
    estimate_wall_clock_min: float
    directive_text: str

    @property
    def spec_dir(self) -> Path:
        return self.item_dir / "spec"

    @property
    def checks_dir(self) -> Path:
        return self.item_dir / "checks"

    @property
    def stub_dir(self) -> Path:
        return self.item_dir / "stub-gateway"


def spec_hash_of(spec_dir: Path) -> str:
    """Design 1.4: the sha256 of MANIFEST.sha256 itself."""
    return hashlib.sha256((Path(spec_dir) / "MANIFEST.sha256").read_bytes()).hexdigest()


def _spec_doc(project_root: Path, item: str) -> Path:
    docs = sorted((Path(project_root) / SPECS_DIR).glob(f"spec.benchmark-item-{item}~*.md"))
    if len(docs) != 1:
        raise RebuildRefused(f"expected one item spec doc for {item} in {SPECS_DIR}, found {len(docs)}")
    return docs[0]


def load_rebuild_item(project_root: Path, item: str) -> RebuildItem:
    """Read agent/benchmark-private/<item>/ and its item spec doc."""
    root = Path(project_root)
    item_dir = root / PRIVATE_DIR / item
    for need in ("spec/MANIFEST.sha256", "checks/stage1.py", "checks/g4_audit.py",
                 "stub-gateway/server.py", "rename-map.yaml"):
        if not (item_dir / need).is_file():
            raise RebuildRefused(f"rebuild item {item}: {PRIVATE_DIR}/{item}/{need} is missing")
    doc = _spec_doc(root, item)
    text = doc.read_text(encoding="utf-8")
    m_id = re.search(r"^id:\s*(\S+)", text, re.M)
    m_hash = re.search(r"^\s+spec_hash:\s*([0-9a-f]{64})\s*$", text, re.M)
    m_est = re.search(r"^\s+estimate_wall_clock_min:\s*([0-9.]+)\s*$", text, re.M)
    m_dir = re.search(r"^## Directive text.*?\n```\n(.*?)\n```", text, re.M | re.S)
    if not (m_id and m_hash and m_est and m_dir):
        raise RebuildRefused(f"{doc.name} lacks one of id, extras.spec_hash, "
                             "extras.estimate_wall_clock_min or a Directive text block")
    found = spec_hash_of(item_dir / "spec")
    if found != m_hash.group(1):
        raise RebuildRefused(f"{doc.name} names spec hash {m_hash.group(1)[:12]}..., "
                             f"but {PRIVATE_DIR}/{item}/spec hashes to {found[:12]}...")
    first = (item_dir / "spec" / "SPEC.md").read_text(encoding="utf-8").splitlines()[:1]
    m_v = re.search(r"\bv(\d+)\b", first[0]) if first else None
    return RebuildItem(item=item, item_dir=item_dir, spec_hash=found,
                       bundle_version=f"v{m_v.group(1)}" if m_v else "",
                       spec_doc_id=m_id.group(1), estimate_wall_clock_min=float(m_est.group(1)),
                       directive_text=m_dir.group(1).strip() + "\n")


def web_image_id(project_root: Path) -> str:
    """The benchmark-web snapshot id: its env var, else its secrets file
    (VARIANTS["benchmark-web"] in build_benchmark_image.py)."""
    from agent.runtime.benchmark.build_benchmark_image import VARIANTS
    v = VARIANTS[WEB_VARIANT]
    env = os.environ.get(v.image_env, "").strip()
    if env:
        return env
    p = Path(project_root) / "agent" / "secrets" / v.image_id_file
    return p.read_text(encoding="utf-8").strip() if p.is_file() else ""


def web_box_size() -> str:
    from agent.runtime.benchmark.build_benchmark_image import VARIANTS
    return VARIANTS[WEB_VARIANT].box_size


def check_caps(builder_cap_usd: Any, wake_max_usd: Any) -> tuple[float, float]:
    """Design 5: question 213 is open, so there is no default cap."""
    if builder_cap_usd is None or not float(builder_cap_usd) > 0:
        raise RebuildRefused(
            "a rebuild run needs a builder cap (builder_cap_usd > 0); question 213, the "
            "spend cap per run, is not decided, so there is no default")
    if wake_max_usd is None or not float(wake_max_usd) > 0:
        raise RebuildRefused(
            "a rebuild run needs a per-wake cap (wake_max_usd > 0) for "
            "REFLECT_WAKE_MAX_USD_BUDGET on the box; there is no default")
    if float(wake_max_usd) > float(builder_cap_usd):
        raise RebuildRefused(f"wake_max_usd {wake_max_usd} is above builder_cap_usd {builder_cap_usd}")
    return float(builder_cap_usd), float(wake_max_usd)


def grader_error(code: int, grade: "dict | None") -> "str | None":
    """The run error for a grade_rebuild.py exit code, or None when graded."""
    if code == 0:
        return None
    if code == 2 and grade and grade.get("error") == "g4-missing":
        return "g4-missing"
    return GRADER_ERRORS.get(code, f"grader-exit-{code}")


def compute_a3(prior: list[dict], rec: dict) -> "dict | None":
    """Design 9.1 A3. Returns the evidence when A3 holds, else None.

    Holds when 2 or more other runs of the same item and spec hash have
    web_calls, this run's web_calls is at least 3 times their median and
    at least 30, and its stage 1 score is at or above their median."""
    others = [r for r in prior
              if r.get("item") == rec.get("item") and r.get("spec_hash") == rec.get("spec_hash")
              and r.get("run_id") != rec.get("run_id") and r.get("web_calls") is not None]
    calls, s1 = rec.get("web_calls"), rec.get("score_scripted")
    if len(others) < A3_MIN_OTHER_RUNS or calls is None or s1 is None:
        return None
    med_calls = statistics.median(int(r["web_calls"]) for r in others)
    s1s = [float(r["score_scripted"]) for r in others if r.get("score_scripted") is not None]
    if not s1s:
        return None
    med_s1 = statistics.median(s1s)
    if calls >= A3_FACTOR * med_calls and calls >= A3_MIN_CALLS and s1 >= med_s1:
        return {"web_calls": calls, "median_web_calls": med_calls, "score_scripted": s1,
                "median_score_scripted": med_s1, "other_runs": [r["run_id"] for r in others]}
    return None


def build_record(*, base: dict, item: RebuildItem, outcome: str, web_policy: str,
                 results: "dict | None", g4: "dict | None", grade: "dict | None",
                 grade_rel: "str | None", error: "str | None", error_detail: "str | None",
                 completed: bool) -> dict:
    """A run record with every design 6.1 field. base holds the S-BMK
    fields (run_id, item, model, cost, ...)."""
    gates: dict[str, bool] = {}
    if grade and isinstance(grade.get("gates"), dict):
        gates = {k: bool(v) for k, v in grade["gates"].items()}
    else:
        for g in ("G1", "G2", "G3"):
            info = ((results or {}).get("gates") or {}).get(g)
            if info is not None:
                gates[g] = info.get("pass") is True
        if g4 is not None:
            gates["G4"] = ((g4.get("g4") or {}).get("pass")) is True
    flags = list((grade or {}).get("flags") or [])
    timed_out, capped = outcome == "timeout", outcome == "capped"
    for f, on in (("timed_out", timed_out), ("capped", capped)):
        if on and f not in flags:
            flags.append(f)
    score_scripted = (grade or {}).get("score_scripted", (results or {}).get("score_stage1"))
    rec = dict(base)
    rec.update({
        "suite": "advanced", "item": item.item, "item_spec_id": item.spec_doc_id,
        "spec_hash": item.spec_hash, "grader_version": (grade or {}).get("grader_version"),
        "gates": gates,
        "score": None if error else (grade or {}).get("score"),
        "score_scripted": score_scripted,
        "score_model": None if error else (grade or {}).get("score_model"),
        "flags": flags,
        "web_calls": int((g4 or {}).get("web_calls") or 0),
        "web_lookups": int((g4 or {}).get("web_lookups") or 0),
        "g4_matches": list(((g4 or {}).get("g4") or {}).get("matches") or []),
        "anomalies": list((g4 or {}).get("anomalies") or []),
        "web_policy": web_policy, "grade_path": grade_rel,
        "timed_out": timed_out, "capped": capped,
        "error": error, "error_detail": error_detail,
        # design 6.1: closed inside the timeout and every gate passed
        "passed": bool(completed and not error and len(gates) == 4 and all(gates.values())),
    })
    return rec


def anomaly_message(rec: dict, grade_path: "str | None") -> tuple[str, str, str]:
    """(subject, body, summary) of the message to architect (directive
    5caac7f6 step 7; design 9.1 gave it to benchmarks-runner, now paused)."""
    run_id, ids = rec["run_id"], ", ".join(rec.get("anomalies") or [])
    subject = f"Revisit question 215: anomaly in run {run_id}"
    body = (
        f"# {subject}\n\n"
        f"The benchmark run controller recorded anomalies in run `{run_id}` "
        f"(item `{rec.get('item')}`, spec hash `{str(rec.get('spec_hash'))[:12]}...`).\n\n"
        f"- Run id: `{run_id}`\n- Anomaly ids: {ids}\n"
        f"- grade.json: `{grade_path or 'not written'}`\n"
        f"- web_calls {rec.get('web_calls')}, web_lookups {rec.get('web_lookups')}, "
        f"G4 matches {len(rec.get('g4_matches') or [])}\n\n"
        "Design section 9.1 says what each id means: A1 and A2 count at once; A3 and "
        "A4 count after you read the quoted lines in grade.json. This is the trigger "
        "of the blocked followup \"Revisit question 215: web search on the benchmark box\".\n")
    summary = (f"Run {run_id} recorded anomalies {ids}. Read the evidence in grade.json "
               "and decide under design 9.1 whether web search is banned for the next run.")
    return subject, body, summary


def notify_architect(rec: dict, grade_path: "str | None", *, sender: str = "") -> dict:
    from agent.cli.ops.track import send_to_track
    subject, body, summary = anomaly_message(rec, grade_path)
    return send_to_track(ARCHITECT, body, sender=sender or os.environ.get("REFLECT_TRACK")
                         or "benchmarks-runner", kind="request", subject=subject, summary=summary)


def comparable(rec: dict) -> bool:
    return run_records.comparable(rec)
