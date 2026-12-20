"""
Which Langfuse evaluators judge this mission (docs/plans/completed/mission-gates-purpose-and-runtime.md, "Which missions
get which evaluations").

Sutram resolves the mission's evaluators down the chain (tool-registry POST /evals/resolve: default, purpose, agent,
lineage, DNA) and passes them in the mission metadata as eval_config = {"evaluators": [{evaluator, sample, target}],
"why": [...]}. Here the sample rates are applied, per mission and evaluator, from a hash of the session (a rerun of the
same session gets the same answer; no randomness in the workflow), and each chosen evaluator becomes a metadata key on
the mission's debrief report generation (response model MissionDebriefReport; observability.REPORT_MODELS):

    eval_<evaluator>: "1"          e.g. eval_groundedness, eval_helpfulness

Each Langfuse evaluator filters on its key (Metadata, eval_<name> = 1) at 100% sampling, so we decide and Langfuse
only runs the judge. Metadata on the generation rather than trace tags: every phase span rewrites the trace's tags.
A mission without eval_config (started by an older Sutram, or straight at an agent) gets DEFAULT, the same as
tool-registry's specs/evals/routing.json default.

Pure functions: used by the workflow (deterministic) and in the debrief activity.
"""
from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, List, Optional

DEFAULT = [{"evaluator": "groundedness", "sample": 1.0}, {"evaluator": "Helpfulness", "sample": 0.2}]
PREFIX = "eval_"


def key(evaluator: str) -> str:
    """The metadata key a Langfuse evaluator filters on: eval_ + its name, lower case, [a-z0-9_]."""
    return PREFIX + re.sub(r"[^a-z0-9]+", "_", str(evaluator).strip().lower()).strip("_")


def _draw(session_id: str, evaluator: str) -> float:
    """A number in [0, 1) fixed by session and evaluator."""
    digest = hashlib.sha256(f"{session_id}|{evaluator}".encode()).hexdigest()
    return int(digest[:8], 16) / 0x100000000


def entries(metadata: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """The mission's evaluator entries: metadata.eval_config.evaluators, else DEFAULT."""
    cfg = (metadata or {}).get("eval_config")
    raw = cfg.get("evaluators") if isinstance(cfg, dict) else None
    out = []
    for e in raw if isinstance(raw, list) else DEFAULT:
        if not isinstance(e, dict) or not str(e.get("evaluator") or "").strip():
            continue
        try:
            sample = float(e.get("sample", 1.0))
        except (TypeError, ValueError):
            sample = 1.0
        out.append({"evaluator": str(e["evaluator"]).strip(), "sample": min(max(sample, 0.0), 1.0)})
    return out


def selected(metadata: Optional[Dict[str, Any]], session_id: Optional[str]) -> List[str]:
    """The evaluators that judge this mission, after sampling."""
    sid = str(session_id or "")
    return [e["evaluator"] for e in entries(metadata)
            if e["sample"] >= 1.0 or (e["sample"] > 0 and _draw(sid, e["evaluator"]) < e["sample"])]


def marks(metadata: Optional[Dict[str, Any]], session_id: Optional[str]) -> Dict[str, str]:
    """{eval_<name>: "1"} for each selected evaluator: the debrief generations' metadata."""
    return {key(name): "1" for name in selected(metadata, session_id)}
