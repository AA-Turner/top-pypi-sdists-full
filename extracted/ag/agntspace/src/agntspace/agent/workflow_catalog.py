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
from collections.abc import Iterator, Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import yaml

from agntspace.agent.supervisor import (
    STEP_KINDS,
    CritiqueSpec,
    WayBack,
    WorkflowDef,
    WorkflowInput,
    WorkflowPhase,
    WorkflowStep,
)

log = logging.getLogger(__name__)

__all__ = [
    "WorkflowCatalog", "WorkflowValidationError", "definition_from_dict", "definition_to_dict",
    "validate_workflow_doc", "workflow_to_yaml",
]

SKILL_DIRNAME = "workflow-catalog"
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,60}$")
_MAX_STEPS = 24
# The sets below are the FILE SCHEMA — the ASCII field names of a
# workflow YAML, mirroring the WorkflowDef/WorkflowStep/CritiqueSpec
# dataclass fields. Rule 12 keeps structural identifiers in code; the
# strategy (which agents, which order, which critic) is the YAML's content.
_STEP_KEYS = {  # arch:deterministic — schema field names
    "id", "agent_key", "label", "description", "skills", "tools", "critique", "model",
    "phase", "kind", "produces", "needs", "optional",
}
_CRITIQUE_KEYS = {"agent", "skill", "threshold", "max_revisions", "rubric"}  # arch:deterministic — schema field names
_DOC_KEYS = {  # arch:deterministic — schema field names
    "id", "name", "description", "icon", "supervisor", "steps", "phases", "inputs", "ways_back",
}
_PHASE_KEYS = {"id", "label"}  # arch:deterministic — schema field names
_INPUT_KEYS = {"id", "label", "type", "required", "options", "default", "description"}  # arch:deterministic — schema field names
_WAY_BACK_KEYS = {"from", "to", "label", "when"}  # arch:deterministic — schema field names
# arch:deterministic — the input types a run's start form can render and check.
INPUT_TYPES = ("text", "long_text", "choice", "list", "project", "knowledge_base")
# The keys written to a user's file, in this order (what POST writes).
_FILE_KEYS = ("id", "name", "description", "icon", "supervisor", "phases", "inputs", "steps", "ways_back")  # arch:deterministic — schema field names, in file order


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
    phase_ids = _validate_phases(data.get("phases"), errors)
    _validate_inputs(data.get("inputs"), errors)
    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        errors.append("steps must be a non-empty list")
        return errors
    if len(steps) > _MAX_STEPS:
        errors.append(f"at most {_MAX_STEPS} steps")
    seen: set[str] = set()
    produced: dict[str, int] = {}  # output name → step number that produces it
    phase_reached = -1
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
        kind = str(raw.get("kind") or "agent").strip()
        if kind not in STEP_KINDS:
            errors.append(f"step {i}: kind must be one of {', '.join(STEP_KINDS)}")
        elif kind == "agent" and not str(raw.get("agent_key") or "").strip():
            errors.append(f"step {i}: agent_key is required")
        if not str(raw.get("label") or "").strip():
            errors.append(f"step {i}: label is required")
        phase_reached = _check_step_phase(i, raw, phase_ids, phase_reached, errors)
        needs = raw.get("needs")
        if needs is not None:
            if not isinstance(needs, list) or not all(isinstance(n, str) for n in needs):
                errors.append(f"step {i}: needs must be a list of names")
            else:
                for name in needs:
                    if name.strip() not in produced:
                        errors.append(f"step {i}: needs {name!r}, which no earlier step produces")
        if raw.get("optional") is not None and not isinstance(raw.get("optional"), bool):
            errors.append(f"step {i}: optional must be true or false")
        output = sid
        if raw.get("produces") is not None:
            output = str(raw.get("produces") or "").strip()
            if not _ID_RE.match(output):
                errors.append(f"step {i}: produces must be lowercase letters, digits and hyphens")
                output = ""
        if output:
            if output in produced:
                errors.append(f"step {i}: produces {output!r}, which step {produced[output]} already produces")
            else:
                produced[output] = i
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
    _validate_ways_back(data.get("ways_back"), steps, errors)
    return errors


def _validate_phases(raw: Any, errors: list[str]) -> list[str]:
    """The declared phase ids, in order; problems go to ``errors``."""
    if raw is None or raw == []:
        return []
    if not isinstance(raw, list):
        errors.append("phases must be a list")
        return []
    ids: list[str] = []
    for i, item in enumerate(raw, 1):
        if not isinstance(item, dict):
            errors.append(f"phase {i}: must be a mapping")
            continue
        extra = sorted(set(item) - _PHASE_KEYS)
        if extra:
            errors.append(f"phase {i}: unknown keys: {', '.join(extra)}")
        pid = str(item.get("id") or "").strip()
        if not _ID_RE.match(pid):
            errors.append(f"phase {i}: id must be lowercase letters, digits and hyphens")
        elif pid in ids:
            errors.append(f"phase {i}: duplicate id {pid!r}")
        if not str(item.get("label") or "").strip():
            errors.append(f"phase {i}: label is required")
        ids.append(pid)
    return ids


def _check_step_phase(i: int, raw: dict, phase_ids: list[str], reached: int, errors: list[str]) -> int:
    """Check one step's phase; returns the furthest phase index seen so far.

    The steps of a phase stand together and the phases come in their declared
    order, so a step may never name a phase before one an earlier step named.
    """
    phase = str(raw.get("phase") or "").strip()
    if not phase:
        if phase_ids:
            errors.append(f"step {i}: names no phase, and this workflow declares phases")
        return reached
    if phase not in phase_ids:
        errors.append(f"step {i}: phase {phase!r} is not declared")
        return reached
    index = phase_ids.index(phase)
    if index < reached:
        errors.append(f"step {i}: phase {phase!r} comes before the phase of an earlier step")
        return reached
    return index


def _validate_inputs(raw: Any, errors: list[str]) -> None:
    if raw is None or raw == []:
        return
    if not isinstance(raw, list):
        errors.append("inputs must be a list")
        return
    seen: set[str] = set()
    for i, item in enumerate(raw, 1):
        if not isinstance(item, dict):
            errors.append(f"input {i}: must be a mapping")
            continue
        extra = sorted(set(item) - _INPUT_KEYS)
        if extra:
            errors.append(f"input {i}: unknown keys: {', '.join(extra)}")
        iid = str(item.get("id") or "").strip()
        if not _ID_RE.match(iid):
            errors.append(f"input {i}: id must be lowercase letters, digits and hyphens")
        elif iid in seen:
            errors.append(f"input {i}: duplicate id {iid!r}")
        seen.add(iid)
        if not str(item.get("label") or "").strip():
            errors.append(f"input {i}: label is required")
        kind = str(item.get("type") or "").strip()
        if kind not in INPUT_TYPES:
            errors.append(f"input {i}: type must be one of {', '.join(INPUT_TYPES)}")
        if item.get("required") is not None and not isinstance(item.get("required"), bool):
            errors.append(f"input {i}: required must be true or false")
        options = item.get("options")
        if options is not None and (not isinstance(options, list) or not all(isinstance(o, str) for o in options)):
            errors.append(f"input {i}: options must be a list of strings")
            options = None
        if kind == "choice":
            if not options:
                errors.append(f"input {i}: a choice needs a non-empty list of options")
            elif item.get("default") is not None and item.get("default") not in options:
                errors.append(f"input {i}: default {item.get('default')!r} is not one of its options")
        default = item.get("default")
        if kind == "list" and default is not None and (
            not isinstance(default, list) or not all(isinstance(d, str) for d in default)
        ):
            errors.append(f"input {i}: the default of a list must be a list of strings")


def _validate_ways_back(raw: Any, steps: list, errors: list[str]) -> None:
    if raw is None or raw == []:
        return
    if not isinstance(raw, list):
        errors.append("ways_back must be a list")
        return
    order = [str(s.get("id") or "").strip() for s in steps if isinstance(s, dict)]
    for i, item in enumerate(raw, 1):
        if not isinstance(item, dict):
            errors.append(f"way back {i}: must be a mapping")
            continue
        extra = sorted(set(item) - _WAY_BACK_KEYS)
        if extra:
            errors.append(f"way back {i}: unknown keys: {', '.join(extra)}")
        src, dst = str(item.get("from") or "").strip(), str(item.get("to") or "").strip()
        known = True
        for end in (src, dst):
            if end not in order:
                errors.append(f"way back {i}: no step {end!r}")
                known = False
        if known and order.index(dst) >= order.index(src):
            errors.append(f"way back {i}: to must come before from")
        if not str(item.get("label") or "").strip():
            errors.append(f"way back {i}: label is required")
        if not isinstance(item.get("when"), str) or not item.get("when", "").strip():
            errors.append(f"way back {i}: when is required")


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
            id=str(raw["id"]).strip(), agent_key=str(raw.get("agent_key") or "").strip(),
            label=str(raw["label"]).strip(),
            description=str(raw.get("description") or "").strip(),
            skills=[str(s) for s in (raw.get("skills") or [])], tools=[str(t) for t in (raw.get("tools") or [])],
            critique=spec, model=(str(raw["model"]).strip() or None) if raw.get("model") else None,
            phase=str(raw.get("phase") or "").strip(), kind=str(raw.get("kind") or "agent").strip(),
            produces=str(raw.get("produces") or "").strip(),
            needs=[str(n).strip() for n in raw["needs"]] if isinstance(raw.get("needs"), list) else None,
            optional=raw.get("optional") if isinstance(raw.get("optional"), bool) else None,
        ))
    return WorkflowDef(
        id=str(data["id"]).strip(), name=str(data["name"]).strip(), description=str(data.get("description") or "").strip(),
        supervisor=str(data["supervisor"]).strip(), steps=steps, origin=origin, icon=str(data.get("icon") or ""),
        phases=[WorkflowPhase(id=str(p["id"]).strip(), label=str(p["label"]).strip()) for p in data.get("phases") or []],
        inputs=[
            WorkflowInput(
                id=str(x["id"]).strip(), label=str(x["label"]).strip(), type=str(x["type"]).strip(),
                required=bool(x.get("required", False)), options=[str(o) for o in (x.get("options") or [])],
                default=x.get("default"), description=str(x.get("description") or "").strip(),
            )
            for x in data.get("inputs") or []
        ],
        ways_back=[
            WayBack(from_step=str(w["from"]).strip(), to_step=str(w["to"]).strip(),
                    label=str(w["label"]).strip(), when=str(w["when"]).strip())
            for w in data.get("ways_back") or []
        ],
    )


def definition_to_dict(workflow: WorkflowDef) -> dict[str, Any]:
    """The definition as a stored run keeps it (WFL1-02): editing or deleting
    the workflow later does not change a run that already started."""
    return asdict(workflow)


def definition_from_dict(data: Mapping[str, Any]) -> WorkflowDef:
    """A stored run's kept definition, back as the dataclasses."""
    steps = []
    for raw in data.get("steps") or []:
        raw = dict(raw)
        crit = raw.pop("critique", None)
        steps.append(WorkflowStep(**raw, critique=CritiqueSpec(**crit) if isinstance(crit, Mapping) else None))
    return WorkflowDef(
        id=str(data["id"]), name=str(data.get("name") or data["id"]), description=str(data.get("description") or ""),
        supervisor=str(data.get("supervisor") or ""), steps=steps, origin=str(data.get("origin") or "shipped"),
        icon=str(data.get("icon") or ""),
        phases=[WorkflowPhase(**p) for p in data.get("phases") or []],
        inputs=[WorkflowInput(**i) for i in data.get("inputs") or []],
        ways_back=[WayBack(**w) for w in data.get("ways_back") or []],
    )


def workflow_to_yaml(doc: dict) -> str:
    """The canonical file text for a user workflow (what POST writes).

    An empty ``phases`` / ``inputs`` / ``ways_back`` list is left out, so a
    file without those keys stays a file without them (and keeps its freedom).
    """
    body = yaml.safe_dump({k: doc[k] for k in _FILE_KEYS if k in doc and doc[k] != []},
                          sort_keys=False, allow_unicode=True, width=100)
    return "# User-authored workflow (agntspace/system/workflows). Same shape as the shipped\n# catalog; edit here or through the Agents page. Shipped ids cannot be shadowed.\n\n" + body


class _LiveDefs(Mapping[str, WorkflowDef]):
    """The catalog's workflows as they are NOW, not when somebody asked first.

    ``load()`` builds a new dict, so whoever kept the old one (the run route,
    the ``run_workflow`` tool, the team job) answered "Unknown workflow" for a
    workflow the page already listed, until a restart. This view is what they
    hold instead: every read goes to the catalog.
    """

    def __init__(self, catalog: WorkflowCatalog) -> None:
        self._catalog = catalog

    def __getitem__(self, wid: str) -> WorkflowDef:
        return self._catalog._current()[wid]

    def __iter__(self) -> Iterator[str]:
        return iter(self._catalog._current())

    def __len__(self) -> int:
        return len(self._catalog._current())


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
        self._seen: tuple[tuple[str, int, int], ...] | None = None  # None = never loaded
        self._defs = _LiveDefs(self)

    # ── loading ───────────────────────────────────────────────────────
    def set_known_agents(self, keys: set[str] | None) -> None:
        self._known_agents = set(keys) if keys is not None else None

    def _files(self) -> tuple[tuple[str, int, int], ...]:
        """Name, size and time of every definition file. A few dozen stats."""
        folders = [base / "_meta" / SKILL_DIRNAME / "workflows" for base in self._skills_dirs]
        if self._user_dir is not None:
            folders.append(self._user_dir)
        found: list[tuple[str, int, int]] = []
        for folder in folders:
            for path in sorted(folder.glob("*.yaml")) if folder.is_dir() else ():
                try:
                    st = path.stat()
                except OSError:
                    continue  # removed between the listing and the look
                found.append((str(path), st.st_size, st.st_mtime_ns))
        return tuple(found)

    def _current(self) -> dict[str, WorkflowDef]:
        """The loaded workflows, read again first when a file changed.

        The page writes a workflow in one process while the scheduler and the
        worker hold catalogs of their own, and the file is also the person's to
        edit by hand. Neither can tell this object, so it looks.
        """
        if self._seen is not None and self._files() != self._seen:
            self.load()
        return self._loaded.defs

    def load(self) -> dict[str, WorkflowDef]:
        self._seen = self._files()  # before reading: a change made meanwhile is noticed next time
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
    def defs(self) -> Mapping[str, WorkflowDef]:
        """A live view. Safe to keep: it always answers for the current files."""
        return self._defs

    def get(self, wid: str) -> WorkflowDef | None:
        return self._current().get((wid or "").strip())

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
        for s, step in zip(d["steps"], wf.steps, strict=True):
            if s.get("critique") is None:
                s.pop("critique", None)
            if s.get("model") is None:
                s.pop("model", None)
            s["produces"] = step.output_name
        # The file's own words for a way back (``from`` / ``to``), not the
        # dataclass's, so the page and the file read the same.
        d["ways_back"] = [
            {"from": w.from_step, "to": w.to_step, "label": w.label, "when": w.when} for w in wf.ways_back
        ]
        d["keeps_freedom"] = wf.keeps_freedom
        d["warnings"] = self.warnings_for(wf.id)
        return d

    def list_public(self) -> dict[str, Any]:
        items = [self.public(w) for w in self._current().values()]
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
