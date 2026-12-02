"""Automation Blueprints — parameterized automation templates (Hermes borrow #5).

One YAML definition renders on every surface: a form in the dashboard,
an ``agntspace blueprints`` CLI listing, and a conversational setup
("Daily news briefing at 8am" becomes a thing you configure by answering
questions, not by memorizing cron syntax). Instantiating a blueprint
produces a REAL cron job on the existing scheduler — blueprints are a
discoverability layer over cron + the agent, not a new execution engine.

Rule 12: blueprint definitions are YAML under
``defaults/skills/_meta/automation-blueprints/blueprints/*.yaml``
(vault copies override — the skills tree is vault-first). The engine
only parses, validates, renders, and registers.

Execution: instantiate() registers a cron job with
``action="blueprint_task"`` whose handler (main.py) runs the rendered
prompt through ``Agent.process_task`` — output delivers via the cron
engine's existing ``deliver_to`` plumbing (observations by default).
"""

from __future__ import annotations

import logging
import re
import string
import uuid
from pathlib import Path
from typing import Any

import yaml

log = logging.getLogger(__name__)

_JOB_PREFIX = "bp"

# Param types the form/CLI/conversation surfaces know how to render.
_PARAM_TYPES = ("string", "number", "boolean")  # arch:deterministic — schema vocabulary, extended in code + all surfaces together

_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9\-]{1,63}$")


class BlueprintError(ValueError):
    """Validation failure — message is user-facing."""


def _load_yaml(path: Path) -> dict | None:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        log.warning("blueprint YAML unreadable: %s", path, exc_info=True)
        return None


class BlueprintCatalog:
    """Parses + validates blueprint YAMLs; instantiates them as cron jobs."""

    def __init__(self, skills_dirs: list[Path]) -> None:
        # Vault-first resolution: first dir wins on name collision (same
        # convention as the SkillLoader's vault-over-defaults ordering).
        self._skills_dirs = [Path(d) for d in skills_dirs if d]

    # ── catalog reads ─────────────────────────────────────────────────

    def list_blueprints(self) -> dict:
        """All valid blueprints. Rule-20 shape; bounded by files on disk."""
        seen: dict[str, dict] = {}
        for base in self._skills_dirs:
            bp_dir = base / "_meta" / "automation-blueprints" / "blueprints"
            if not bp_dir.is_dir():
                continue
            for path in sorted(bp_dir.glob("*.yaml")):
                data = _load_yaml(path)
                if not data:
                    continue
                name = str(data.get("name", "")).strip()
                if not name or name in seen:
                    continue
                errors = self._schema_errors(data)
                if errors:
                    log.warning("blueprint %s skipped: %s", path.name, "; ".join(errors))
                    continue
                seen[name] = self._public_view(data)
        items = list(seen.values())
        return {"items": items, "total": len(items), "has_more": False}

    def get(self, name: str) -> dict | None:
        for item in self.list_blueprints()["items"]:
            if item["name"] == name:
                return item
        return None

    def _raw(self, name: str) -> dict | None:
        for base in self._skills_dirs:
            bp_dir = base / "_meta" / "automation-blueprints" / "blueprints"
            if not bp_dir.is_dir():
                continue
            for path in sorted(bp_dir.glob("*.yaml")):
                data = _load_yaml(path)
                if data and str(data.get("name", "")).strip() == name:
                    if not self._schema_errors(data):
                        return data
        return None

    @staticmethod
    def _public_view(data: dict) -> dict:
        return {
            "name": data["name"],
            "title": str(data.get("title", data["name"])),
            "description": str(data.get("description", "")),
            "params": data.get("params", []),
            "schedule_param": data.get("schedule_param", ""),
            "default_schedule": str(data.get("default_schedule", "0 8 * * *")),
        }

    @staticmethod
    def _schema_errors(data: dict) -> list[str]:
        errors: list[str] = []
        name = str(data.get("name", "")).strip()
        if not _NAME_RE.match(name or ""):
            errors.append("name must be kebab-case (a-z, 0-9, -)")
        if not isinstance(data.get("prompt"), str) or not data["prompt"].strip():
            errors.append("prompt is required")
        params = data.get("params", [])
        if not isinstance(params, list):
            errors.append("params must be a list")
            params = []
        keys: set[str] = set()
        for p in params:
            if not isinstance(p, dict) or not p.get("key"):
                errors.append("every param needs a key")
                continue
            keys.add(str(p["key"]))
            if str(p.get("type", "string")) not in _PARAM_TYPES:
                errors.append(f"param {p['key']}: unknown type {p.get('type')}")
        # Every prompt placeholder must be a declared param — an undeclared
        # placeholder would KeyError at render time, in the void.
        if isinstance(data.get("prompt"), str):
            for _, field, _, _ in string.Formatter().parse(data["prompt"]):
                if field and field not in keys:
                    errors.append(f"prompt placeholder {{{field}}} is not a declared param")
        # A3 (2026-09-02): a blueprint may target another cron action with
        # templated extra args (bot-routine → routine_run) and pick its job
        # prefix / the param that names the job. Same placeholder rule.
        action = data.get("action", "blueprint_task")
        if not isinstance(action, str) or not action.strip():
            errors.append("action must be a non-empty string")
        extra = data.get("action_args", {}) or {}
        if not isinstance(extra, dict):
            errors.append("action_args must be a mapping")
            extra = {}
        for k, v in extra.items():
            if not isinstance(v, str):
                errors.append(f"action_args.{k} must be a string template")
                continue
            for _, field, _, _ in string.Formatter().parse(v):
                if field and field not in keys:
                    errors.append(f"action_args.{k} placeholder {{{field}}} is not a declared param")
        prefix = data.get("job_prefix", _JOB_PREFIX)
        if not isinstance(prefix, str) or not re.match(r"^[a-z0-9]{1,8}$", prefix):
            errors.append("job_prefix must be 1-8 lowercase alphanumerics")
        name_param = data.get("job_name_param", "")
        if name_param and name_param not in keys:
            errors.append(f"job_name_param {name_param} is not a declared param")
        return errors

    # ── instantiate ───────────────────────────────────────────────────

    def validate_values(self, name: str, values: dict) -> list[str]:
        """User-facing validation errors for one instantiation."""
        data = self._raw(name)
        if data is None:
            return [f"Unknown blueprint: {name}"]
        errors: list[str] = []
        for p in data.get("params", []):
            key = str(p["key"])
            required = bool(p.get("required", False))
            val = values.get(key, p.get("default"))
            if required and (val is None or str(val).strip() == ""):
                errors.append(f"'{p.get('label', key)}' is required")
        return errors

    async def instantiate(self, name: str, values: dict, *, cron: Any) -> dict:
        """Render the blueprint and register it as a cron job.

        Raises BlueprintError on validation failure. Returns the created
        job descriptor (job name, schedule, deliver_to).
        """
        data = self._raw(name)
        if data is None:
            raise BlueprintError(f"Unknown blueprint: {name}")
        errors = self.validate_values(name, values)
        if errors:
            raise BlueprintError("; ".join(errors))

        rendered: dict[str, Any] = {}
        for p in data.get("params", []):
            key = str(p["key"])
            rendered[key] = values.get(key, p.get("default", ""))

        try:
            prompt = str(data["prompt"]).format(**rendered)
        except (KeyError, IndexError) as e:  # schema guard makes this rare
            raise BlueprintError(f"prompt render failed: {e}") from e

        schedule_param = str(data.get("schedule_param", "") or "")
        schedule = str(
            rendered.get(schedule_param)
            or values.get("schedule")
            or data.get("default_schedule", "0 8 * * *")
        ).strip()
        deliver_to = str(values.get("deliver_to") or "observations").strip()

        prefix = str(data.get("job_prefix") or _JOB_PREFIX)
        name_param = str(data.get("job_name_param") or "")
        stem = name
        if name_param and rendered.get(name_param):
            from agntspace.text.slug import ascii_slug

            stem = ascii_slug(str(rendered[name_param]), max_len=32, empty_fallback=name)
        job_name = f"{prefix}-{stem}-{uuid.uuid4().hex[:6]}"
        action = str(data.get("action") or "blueprint_task")
        extra_args: dict[str, Any] = {}
        for k, v in (data.get("action_args") or {}).items():
            try:
                extra_args[str(k)] = str(v).format(**rendered)
            except (KeyError, IndexError) as e:
                raise BlueprintError(f"action_args.{k} render failed: {e}") from e
        # job_name rides in the args so a handler can find its own history
        # and thread (routine_run); blueprint_task ignores it via **_kw.
        await cron.add_job(
            name=job_name,
            schedule=schedule,
            action=action,
            action_args={"prompt": prompt, "blueprint": name, "job_name": job_name, **extra_args},
            deliver_to=deliver_to,
        )
        log.info("Blueprint '%s' instantiated as cron job %s (%s)", name, job_name, schedule)
        return {
            "job_name": job_name,
            "blueprint": name,
            "schedule": schedule,
            "deliver_to": deliver_to,
        }
