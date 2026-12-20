"""
Declared DNA: a sentinel spec says what kind of mission each of its signals is (local_ai_guardian
docs/plans/completed/declared-dna-from-sentinel-specs.md).

A pipeline may carry a "dna" block. Its fields are mission DNA fields (guardianhub.models.mission_blueprint
.MissionBlueprintDNA) plus a "key":

    "dna": {
      "key": "telegram-signal",
      "title": "Telegram {{input.topic_title}} signal: {{record.side}}",
      "brief_summary": "...", "success_criteria": [...], "required_gates": [...], "safety_constraints": [...],
      "required_context_domains": [...], "ui_config": {"result_node": "telegram-lead"},
      "metadata": {"agent": "lead-generation-service", "plan": "telegram_signal",
                   "expected_context": ["side", "item", ...], "codes": ["gpu_purchase", ...],
                   "variant_by": "{{record.topic_id}}"}
    }

Rendered in two stages:
- build_pipeline renders it with the run's context ({{input.X}}, {{vars.X}}, {{env.X}}, {{tenant}}) and leaves
  {{record.X}} as written. The result is the mission's metadata.declared_dna and "{{dna}}" in step inputs (the way
  "{{privacy}}" reaches the steps that need it).
- for_record(dna, record) renders {{record.X}} from one record (its content_payload over its top level), checks
  metadata.expected_context, and names the DNA: key, or key.<variant> when metadata.variant_by gives a value.

Dhruv resolves a declared DNA by that name inside the record's purpose lineage instead of guessing a variant.
"""
import re
from typing import Any, Dict, List

# Fields a dna block may set: the DNA model's descriptive fields, plus key and metadata
LIST_FIELDS = ("success_criteria", "required_gates", "safety_constraints", "required_context_domains")
TEXT_FIELDS = ("title", "mission_category", "archetype", "brief_summary", "mission_rationale", "target_persona",
               "escalation_policy", "briefing_template")
DICT_FIELDS = ("ui_config", "metadata")
FIELDS = frozenset(("key",) + LIST_FIELDS + TEXT_FIELDS + DICT_FIELDS)
META_LISTS = ("expected_context", "codes")
_KEY = re.compile(r"[a-z0-9][a-z0-9_-]*(\.[a-z0-9][a-z0-9_-]*)*")
_RECORD_TOKEN = re.compile(r"\{\{\s*record\.([^}|]+?)\s*\}\}")


def validate_dna(block: Any, where: str = "dna") -> List[str]:
    """Problems with a spec's dna block ([] when fine). Unknown fields are refused: a typo would otherwise be lost."""
    if not isinstance(block, dict):
        return [f"{where} must be an object"]
    errors: List[str] = []
    key = block.get("key")
    if not isinstance(key, str) or not _KEY.fullmatch(key):
        errors.append(f"{where}.key must be a lowercase name (letters, digits, '-', '_', dots between parts)")
    unknown = sorted(set(block) - FIELDS)
    if unknown:
        errors.append(f"{where}: unknown field(s) {', '.join(unknown)} (allowed: {', '.join(sorted(FIELDS))})")
    for f in LIST_FIELDS:
        if f == "success_criteria" and f in block:      # sentences, step checks and evaluator checks
            from guardianhub.agents import success_criteria
            errors += success_criteria.validate(block[f], f"{where}.{f}")
        elif f in block and not (isinstance(block[f], list) and all(isinstance(x, str) for x in block[f])):
            errors.append(f"{where}.{f} must be a list of strings")
    for f in TEXT_FIELDS:
        if f in block and not isinstance(block[f], str):
            errors.append(f"{where}.{f} must be a string")
    for f in DICT_FIELDS:
        if f in block and not isinstance(block[f], dict):
            errors.append(f"{where}.{f} must be an object")
    meta = block.get("metadata") if isinstance(block.get("metadata"), dict) else {}
    for f in META_LISTS:
        if f in meta and not (isinstance(meta[f], list) and all(isinstance(x, str) and x for x in meta[f])):
            errors.append(f"{where}.metadata.{f} must be a list of names")
    for f in ("agent", "plan", "variant_by"):
        if f in meta and not isinstance(meta[f], str):
            errors.append(f"{where}.metadata.{f} must be a string")
    return errors


def _record_view(record: Dict[str, Any]) -> Dict[str, Any]:
    cp = record.get("content_payload") if isinstance(record.get("content_payload"), dict) else {}
    return {**record, **cp}


def _value(view: Dict[str, Any], path: str) -> Any:
    value: Any = view
    for part in path.strip().split("."):
        value = value.get(part) if isinstance(value, dict) else None
    return value


def _render_record(value: Any, view: Dict[str, Any]) -> Any:
    if isinstance(value, dict):
        return {k: _render_record(v, view) for k, v in value.items()}
    if isinstance(value, list):
        return [_render_record(v, view) for v in value]
    if not isinstance(value, str) or "{{" not in value:
        return value
    whole = _RECORD_TOKEN.fullmatch(value.strip())
    if whole:
        return _value(view, whole.group(1))
    return _RECORD_TOKEN.sub(lambda m: "" if _value(view, m.group(1)) is None else str(_value(view, m.group(1))), value)


def _slug(value: Any) -> str:
    return re.sub(r"[^a-z0-9_-]+", "-", str(value).lower()).strip("-")[:48]


def for_record(dna: Dict[str, Any], record: Dict[str, Any]) -> Dict[str, Any]:
    """One record's declared DNA: {name, dna (fully rendered), missing (expected_context fields the record lacks)}.
    Empty values count as missing."""
    view = _record_view(record if isinstance(record, dict) else {})
    rendered = _render_record(dna, view)
    meta = rendered.get("metadata") or {}
    missing = [f for f in meta.get("expected_context") or [] if _value(view, f) in (None, "", [], {})]
    variant = _slug(meta.get("variant_by") or "") if meta.get("variant_by") not in (None, "") else ""
    name = f"{rendered['key']}.{variant}" if variant else rendered["key"]
    return {"name": name, "dna": rendered, "missing": missing}
