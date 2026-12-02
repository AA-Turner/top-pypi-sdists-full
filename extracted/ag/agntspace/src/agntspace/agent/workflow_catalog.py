"""The workflow catalog — workflows are DATA (bots B4, 2026-09-06).

Until B4 the nine supervisor-driven workflows were ~300 lines of
``WorkflowDef(...)`` literals inside ``main.py``'s lifespan, with a second,
hand-maintained TypeScript copy on the Agents page that had already drifted
(different step lists for the same id). Changing a step meant editing Python
on both sides and restarting the server. Rule 12: a workflow is strategy —
which agent does what, in which order, reviewed by whom — so it lives in
YAML and the code is the engine that loads it.

Two sources, one shape:

* **shipped** — ``defaults/skills/_meta/workflow-catalog/workflows/*.yaml``
  (re-copied to the vault's skills on every boot like every ``_meta/``
  config; resolved vault-first exactly as ``BlueprintCatalog`` does);
* **user** — ``agntspace/system/workflows/*.yaml`` in the vault (never
  synced, never overwritten) — the user-authored team workflows B5's group
  threads build on. A user file whose id collides with a shipped one is
  refused with a warning: shipped ids are the product's, and silently
  shadowing one would make a support conversation impossible.

Validation is by error LIST (a bad file is skipped and named, never a boot
failure). References are checked against the loaded agents but only
WARNED: a step naming an agent that is not installed is a legitimate state
(the agent may arrive later), so the workflow loads and its ``warnings`` say
what would fail — Rule 26, not a silent degrade.
"""

from __future__ import annotations

import logging
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

from agntspace.agent.supervisor import CritiqueSpec, WorkflowDef, WorkflowStep

log = logging.getLogger(__name__)

__all__ = ["WorkflowCatalog", "WorkflowValidationError", "workflow_to_yaml", "validate_workflow_doc"]

SKILL_DIRNAME = "workflow-catalog"
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")
_MAX_STEPS = 24
# The three sets below are the FILE SCHEMA — the ASCII field names of a
# workflow YAML, mirroring the WorkflowDef/WorkflowStep/CritiqueSpec
# dataclass fields. Rule 12 keeps structural identifiers in code; the
# strategy (which agents, which order, which critic) is the YAML's content.
_STEP_KEYS = {"id", "agent_key", "label", "description", "skills", "tools", "critique", "model"}  # arch:deterministic — schema field names
_CRITIQUE_KEYS = {"agent", "skill", "threshold", "max_revisions", "rubric"}  # arch:deterministic — schema field names
_DOC_KEYS = {"id", "name", "description", "icon", "supervisor", "steps"}  # arch:deterministic — schema field names


class WorkflowValidationError(ValueError):
    def __init__(self, errors: list[str]) -> None:
        super().__init__("; ".join(errors))
        self.errors = errors


def _load_yaml(path: Path) -> dict | None:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 — a corrupt file is a skip-with-warning, never a boot failure
        log.warning("workflow file %s unreadable", path, exc_info=True)
        return None
    return data if isinstance(data, dict) else None


def validate_workflow_doc(data: Any) -> list[str]:
    """Every problem in one pass (Rule 26 — a user editing a file gets the
    whole list, not the first error)."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["the file must be a mapping"]
    unknown = sorted(set(data) - _DOC_KEYS)
    if unknown:
        errors.append(f"unknown keys: {', '.join(unknown)}")
    wid = str(data.get("id") or "").strip()
    if not _ID_RE.match(wid):
        errors.append("id must be 1-61 chars of lowercase letters, digits and hyphens")
    if not str(data.get("name") or "").strip():
        errors.append("name is required")
    if not str(data.get("supervisor") or "").strip():
        errors.append("supervisor (an agent key) is required")
    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        errors.append("steps must be a non-empty list")
        return errors
    if len(steps) > _MAX_STEPS:
        errors.append(f"at most {_MAX_STEPS} steps")
    seen: set[str] = set()
    for i, raw in enumerate(steps, 1):
        if not isinstance(raw, dict):
            errors.append(f"step {i}: must be a mapping")
            continue
        extra = sorted(set(raw) - _STEP_KEYS)
        if extra:
            errors.append(f"step {i}: unknown keys: {', '.join(extra)}")
        sid = str(raw.get("id") or "").strip()
        if not _ID_RE.match(sid):
            errors.append(f"step {i}: id must be lowercase letters, digits and hyphens")
        elif sid in seen:
            errors.append(f"step {i}: duplicate id {sid!r}")
        seen.add(sid)
        if not str(raw.get("agent_key") or "").strip():
            errors.append(f"step {i}: agent_key is required")
        if not str(raw.get("label") or "").strip():
            errors.append(f"step {i}: label is required")
        for key in ("skills", "tools"):
            val = raw.get(key)
            if val is not None and (not isinstance(val, list) or not all(isinstance(v, str) for v in val)):
                errors.append(f"step {i}: {key} must be a list of strings")
        crit = raw.get("critique")
        if crit is not None:
            if not isinstance(crit, dict):
                errors.append(f"step {i}: critique must be a mapping")
            else:
                cx = sorted(set(crit) - _CRITIQUE_KEYS)
                if cx:
                    errors.append(f"step {i}: critique has unknown keys: {', '.join(cx)}")
                if not str(crit.get("agent") or "").strip():
                    errors.append(f"step {i}: critique.agent is required")
                thr = crit.get("threshold")
                if thr is not None and not (isinstance(thr, int | float) and 0 <= float(thr) <= 1):
                    errors.append(f"step {i}: critique.threshold must be between 0 and 1")
                mr = crit.get("max_revisions")
                if mr is not None and (not isinstance(mr, int) or mr < 0):
                    errors.append(f"step {i}: critique.max_revisions must be a non-negative integer")
    return errors


def _to_def(data: dict, *, origin: str) -> WorkflowDef:
    steps: list[WorkflowStep] = []
    for raw in data["steps"]:
        crit = raw.get("critique")
        spec = None
        if isinstance(crit, dict):
            spec = CritiqueSpec(
                agent=str(crit["agent"]).strip(), skill=str(crit.get("skill") or "critique-protocol"),
                threshold=(float(crit["threshold"]) if crit.get("threshold") is not None else None),
                max_revisions=(int(crit["max_revisions"]) if crit.get("max_revisions") is not None else None),
                rubric=[str(r) for r in (crit.get("rubric") or [])],
            )
        steps.append(WorkflowStep(
            id=str(raw["id"]).strip(), agent_key=str(raw["agent_key"]).strip(), label=str(raw["label"]).strip(),
            description=str(raw.get("description") or "").strip(),
            skills=[str(s) for s in (raw.get("skills") or [])], tools=[str(t) for t in (raw.get("tools") or [])],
            critique=spec, model=(str(raw["model"]).strip() or None) if raw.get("model") else None,
        ))
    return WorkflowDef(
        id=str(data["id"]).strip(), name=str(data["name"]).strip(), description=str(data.get("description") or "").strip(),
        supervisor=str(data["supervisor"]).strip(), steps=steps, origin=origin, icon=str(data.get("icon") or ""),
    )


def workflow_to_yaml(doc: dict) -> str:
    """The canonical file text for a user workflow (what POST writes)."""
    body = yaml.safe_dump({k: doc[k] for k in ("id", "name", "description", "icon", "supervisor", "steps") if k in doc},
                          sort_keys=False, allow_unicode=True, width=100)
    return "# User-authored workflow (agntspace/system/workflows). Same shape as the shipped\n# catalog; edit here or through the Agents page. Shipped ids cannot be shadowed.\n\n" + body


@dataclass
class _Loaded:
    defs: dict[str, WorkflowDef] = field(default_factory=dict)
    warnings: dict[str, list[str]] = field(default_factory=dict)
    skipped: list[dict[str, Any]] = field(default_factory=list)


class WorkflowCatalog:
    """Shipped + user workflows, loaded once and re-loadable (a user file
    written through the route reloads the catalog it came from)."""

    def __init__(self, skills_dirs: list[Path], user_dir: Path | None, *, known_agents: set[str] | None = None) -> None:
        self._skills_dirs = [Path(d) for d in skills_dirs if d]
        self._user_dir = Path(user_dir) if user_dir else None
        self._known_agents: set[str] | None = set(known_agents) if known_agents is not None else None
        self._loaded = _Loaded()

    # ── loading ───────────────────────────────────────────────────────
    def set_known_agents(self, keys: set[str] | None) -> None:
        self._known_agents = set(keys) if keys is not None else None

    def load(self) -> dict[str, WorkflowDef]:
        loaded = _Loaded()
        for base in self._skills_dirs:  # vault-first: the first dir wins on id
            wf_dir = base / "_meta" / SKILL_DIRNAME / "workflows"
            if not wf_dir.is_dir():
                continue
            for path in sorted(wf_dir.glob("*.yaml")):
                self._take(loaded, path, origin="shipped")
        if self._user_dir is not None and self._user_dir.is_dir():
            for path in sorted(self._user_dir.glob("*.yaml")):
                self._take(loaded, path, origin="user")
        self._loaded = loaded
        return dict(loaded.defs)

    def _take(self, loaded: _Loaded, path: Path, *, origin: str) -> None:
        data = _load_yaml(path)
        if data is None:
            loaded.skipped.append({"path": str(path), "origin": origin, "errors": ["unreadable or not a mapping"]})
            return
        errors = validate_workflow_doc(data)
        if errors:
            log.warning("workflow %s (%s) skipped: %s", path.name, origin, "; ".join(errors))
            loaded.skipped.append({"path": str(path), "origin": origin, "errors": errors})
            return
        wid = str(data["id"]).strip()
        if wid in loaded.defs:
            prior = loaded.defs[wid]
            if origin == "user" and prior.origin == "shipped":
                log.warning("user workflow %s shadows the shipped %r — refused; pick another id", path.name, wid)
                loaded.skipped.append({"path": str(path), "origin": origin, "errors": [f"id {wid!r} belongs to a shipped workflow"]})
            return  # shipped duplicates: the first (vault-first) wins, silently, like blueprints
        wf = _to_def(data, origin=origin)
        loaded.defs[wid] = wf
        warns = self._reference_warnings(wf)
        if warns:
            loaded.warnings[wid] = warns

    def _reference_warnings(self, wf: WorkflowDef) -> list[str]:
        if self._known_agents is None:
            return []
        out: list[str] = []
        if wf.supervisor not in self._known_agents:
            out.append(f"supervisor {wf.supervisor!r} is not an installed agent — the run would use a generic coordinator")
        for s in wf.steps:
            if s.agent_key not in self._known_agents:
                out.append(f"step {s.id!r}: agent {s.agent_key!r} is not installed")
            if s.critique is not None and s.critique.agent not in self._known_agents:
                out.append(f"step {s.id!r}: critic {s.critique.agent!r} is not installed")
        return out

    # ── reads ─────────────────────────────────────────────────────────
    @property
    def defs(self) -> dict[str, WorkflowDef]:
        return self._loaded.defs

    def get(self, wid: str) -> WorkflowDef | None:
        return self._loaded.defs.get((wid or "").strip())

    def warnings_for(self, wid: str) -> list[str]:
        return list(self._loaded.warnings.get(wid, []))

    @property
    def skipped(self) -> list[dict[str, Any]]:
        return list(self._loaded.skipped)

    def supervisor_drift(self, agents: dict[str, Any]) -> list[str]:
        """Both directions between the catalog and supervisors' ``workflows:``
        frontmatter — a workflow no supervisor lists, and a listed id that is
        not in the catalog. Warnings, because the frontmatter is descriptive
        (the run reads ``workflow.supervisor``); measured drift on 2026-09-06
        was two shipped workflows that no supervisor claimed."""
        out: list[str] = []
        listed: dict[str, str] = {}
        for key, a in agents.items():
            for wid in getattr(a, "workflows", None) or []:
                listed.setdefault(str(wid), key)
                if str(wid) not in self._loaded.defs:
                    out.append(f"{key} lists workflow {wid!r}, which is not in the catalog")
        for wid, wf in self._loaded.defs.items():
            if wid not in listed:
                out.append(f"workflow {wid!r} (supervisor {wf.supervisor}) is listed by no supervisor's `workflows:`")
        return out

    def public(self, wf: WorkflowDef) -> dict[str, Any]:
        """The full shape the page, the CLI and the tool description read."""
        d = asdict(wf)
        for s in d["steps"]:
            if s.get("critique") is None:
                s.pop("critique", None)
            if s.get("model") is None:
                s.pop("model", None)
        d["warnings"] = self.warnings_for(wf.id)
        return d

    def list_public(self) -> dict[str, Any]:
        items = [self.public(w) for w in self._loaded.defs.values()]
        # bounded by domain — the catalog on disk; never paginated
        return {"items": items, "total": len(items), "has_more": False, "skipped": self.skipped}

    def describe_for_tool(self) -> str:
        """The ``run_workflow`` tool description, GENERATED from the catalog so
        it can never omit an id (the literal one had dropped receipt-processing)."""
        parts = []
        for w in self._loaded.defs.values():
            parts.append(f"{w.id} — {w.description or w.name}")
        listing = "; ".join(parts) if parts else "none loaded"
        return (
            "Execute a multi-agent workflow through its supervisor, who adaptively decides step order, "
            "feedback loops, parallelism and skips. Available workflows: " + listing + ". "
            "Pass the target as context (autoresearch: 'goal:<slug>' / 'task:<slug>' or a question). "
            "NEVER claim a workflow ran unless this tool returned a status."
        )

    # ── user workflows ────────────────────────────────────────────────
    def user_path(self, wid: str) -> Path | None:
        if self._user_dir is None:
            return None
        return self._user_dir / f"{wid}.yaml"

    def validate_user_doc(self, data: dict) -> list[str]:
        """Schema errors AND the shipped-id collision in ONE list (Rule 26):
        withholding the collision until the schema is clean makes the user
        fix the file twice."""
        errors = validate_workflow_doc(data)
        wid = str((data.get("id") if isinstance(data, dict) else "") or "").strip()
        prior = self._loaded.defs.get(wid) if wid else None
        if prior is not None and prior.origin == "shipped":
            errors.append(f"id {wid!r} belongs to a shipped workflow — choose another id")
        return errors
