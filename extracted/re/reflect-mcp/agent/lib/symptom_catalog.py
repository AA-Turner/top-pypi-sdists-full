# @scry.bind impl.symptom_catalog~e1f7aeba spec.health-probe-generator~1f7aeba2#FR1,FR2,FR6
"""Module — S3gp symptom catalog loader + validator.

Implements `spec.health-probe-generator~1f7aeba2`:

  FR1   — Symptom catalog file shape.
  FR1.deliverable_template — sub-schema (slug_template, summary_template,
          rationale_template, weight, tags).
  FR2   — Observation contract per symptom (http-status, log-pattern).
  FR6   — Catalog reload discipline (mtime-aware load helper).
  INV-4 — Catalog reload preserves valid state on bad edit.

Pure data layer. The generator phase (`agent/lib/hp_generator.py`)
consumes the loaded catalog.

The catalog file lives at `agent/runtime/symptom-catalog.yaml`. The
loader is the substrate's sole validation gate — every catalog hit on
disk MUST round-trip through `load_catalog` (or `reload_if_changed`).

Public surface:

  load_catalog(path)            — parse + validate a YAML catalog file
  reload_if_changed(state, path) — mtime-based reload preserving INV-4
  CatalogLoadError              — raised on validation failure
  SymptomEntry                  — dataclass per catalog entry
  Catalog                       — dataclass holding [SymptomEntry], mtime

The two static template fields (weight, tags) are validated as-is.
The three Jinja2 template fields (slug_template, summary_template,
rationale_template) are parse-checked at load time; an unparseable
template fails the entry per FR1.deliverable_template.

v0.1.0 observation kinds:
  - http-status: endpoint, bad_status_classes, consecutive_bad_threshold,
                 observation_interval_seconds
  - log-pattern: log_source, pattern, match_threshold, window_seconds

v0.1.0 probe kinds (per spec.acceptance-criteria FR1):
  - shell, https.

Any other observation kind or probe kind is refused at load time.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------
# Constants
# ------------------------------------------------------------------

# v0.1.0 enums (per spec).
OBSERVATION_KINDS = ("http-status", "log-pattern")
PROBE_KINDS = ("shell", "https")

# FR1 top-level required keys on a catalog entry.
ENTRY_REQUIRED_KEYS = (
    "symptom_key",
    "description",
    "owning_track",
    "observation",
    "probe_template",
    "deliverable_template",
)

# FR1.deliverable_template required sub-fields.
DT_REQUIRED_KEYS = (
    "slug_template",
    "summary_template",
    "rationale_template",
    "weight",
    "tags",
)

# Catalog defaults (per spec.acceptance-criteria S1gp; mirror its defaults).
DEFAULT_UNMET_PROBE_THRESHOLD = 5
DEFAULT_INTERVAL_SECONDS = 300

# Per-tick observation budget cap (per FR3); default 15s across all observations.
DEFAULT_TICK_BUDGET_SECONDS = 15.0

# symptom_key allowed shape: kebab-case identifier.
SYMPTOM_KEY_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


# ------------------------------------------------------------------
# Errors
# ------------------------------------------------------------------


class CatalogLoadError(ValueError):
    """Raised when the symptom catalog fails FR1/FR2/FR1.deliverable_template
    validation. Carries the offending symptom_key (and sub-field where
    applicable) in the message per CT9 / CT1 / CT9 acceptance criteria."""


# ------------------------------------------------------------------
# Dataclasses
# ------------------------------------------------------------------


@dataclass
class SymptomEntry:
    """One catalog entry. All fields validated by `load_catalog`."""

    symptom_key: str
    description: str
    owning_track: str
    observation: dict[str, Any]
    probe_template: dict[str, Any]
    deliverable_template: dict[str, Any]
    unmet_probe_threshold: int = DEFAULT_UNMET_PROBE_THRESHOLD
    interval_seconds: int = DEFAULT_INTERVAL_SECONDS
    # Raw entry kept for round-trip / debugging.
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class Catalog:
    """Loaded catalog. `path` is the source file; `mtime` is its mtime at
    load time, used by `reload_if_changed`. `entries` is the validated list
    of SymptomEntry objects (preserves declaration order)."""

    path: Path
    mtime: float
    entries: list[SymptomEntry] = field(default_factory=list)

    def by_track(self, track: str) -> list[SymptomEntry]:
        """Return entries whose owning_track matches (preserves order)."""
        return [e for e in self.entries if e.owning_track == track]


# ------------------------------------------------------------------
# Jinja2 parse check
# ------------------------------------------------------------------


def _check_jinja2_parseable(template: str, *, symptom_key: str, sub_field: str) -> None:
    """Raise CatalogLoadError if `template` does not parse as Jinja2.

    Per FR1.deliverable_template: templates that fail to parse MUST cause
    the entry to be rejected, naming both symptom_key and sub_field.

    We import jinja2 lazily so test fixtures can still import this module
    without the dep loaded.
    """
    try:
        from jinja2 import Environment, TemplateSyntaxError
    except ImportError as e:  # pragma: no cover
        raise CatalogLoadError(
            f"jinja2 not installed; required for symptom-catalog template "
            f"validation (offending {symptom_key!r}.{sub_field}): {e}"
        ) from e

    env = Environment()
    try:
        env.parse(template)
    except TemplateSyntaxError as e:
        raise CatalogLoadError(
            f"deliverable_template.{sub_field} for symptom_key={symptom_key!r} "
            f"is not a valid Jinja2 template: {e.message} (line {e.lineno})"
        ) from e


# ------------------------------------------------------------------
# Validators
# ------------------------------------------------------------------


def _validate_observation(obs: Any, *, symptom_key: str) -> dict[str, Any]:
    """FR2 observation contract validation. Returns the validated dict."""
    if not isinstance(obs, dict):
        raise CatalogLoadError(
            f"symptom_key={symptom_key!r}: observation must be an object"
        )
    kind = obs.get("kind")
    if kind not in OBSERVATION_KINDS:
        raise CatalogLoadError(
            f"symptom_key={symptom_key!r}: observation.kind={kind!r} not in "
            f"{OBSERVATION_KINDS}"
        )

    if kind == "http-status":
        endpoint = obs.get("endpoint")
        if not isinstance(endpoint, str) or not endpoint.startswith("https://"):
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: observation.endpoint must be "
                f"an https:// URL, got {endpoint!r}"
            )
        bad_classes = obs.get("bad_status_classes")
        if (
            not isinstance(bad_classes, list)
            or not bad_classes
            or not all(isinstance(c, int) and 1 <= c <= 5 for c in bad_classes)
        ):
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: observation.bad_status_classes "
                f"must be a non-empty list of ints in [1..5], got {bad_classes!r}"
            )
        threshold = obs.get("consecutive_bad_threshold")
        if not isinstance(threshold, int) or threshold < 1:
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: observation.consecutive_bad_threshold "
                f"must be an int >= 1, got {threshold!r}"
            )
        interval = obs.get("observation_interval_seconds")
        if not isinstance(interval, int) or interval < 1:
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: "
                f"observation.observation_interval_seconds must be an int >= 1, "
                f"got {interval!r}"
            )
    elif kind == "log-pattern":
        log_source = obs.get("log_source")
        if not isinstance(log_source, str) or not log_source:
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: observation.log_source must be "
                f"a non-empty string"
            )
        pattern = obs.get("pattern")
        if not isinstance(pattern, str) or not pattern:
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: observation.pattern must be "
                f"a non-empty regex string"
            )
        try:
            re.compile(pattern)
        except re.error as e:
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: observation.pattern is not a "
                f"valid regex: {e}"
            ) from e
        match_threshold = obs.get("match_threshold")
        if not isinstance(match_threshold, int) or match_threshold < 1:
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: observation.match_threshold "
                f"must be an int >= 1, got {match_threshold!r}"
            )
        window = obs.get("window_seconds")
        if not isinstance(window, int) or window < 1:
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: observation.window_seconds "
                f"must be an int >= 1, got {window!r}"
            )

    return obs


def _validate_probe_template(probe: Any, *, symptom_key: str) -> dict[str, Any]:
    """FR1 probe_template validation. Mirrors S1gp FR1 shape; rejects probe
    kinds outside the v0.1.0 enum."""
    if not isinstance(probe, dict):
        raise CatalogLoadError(
            f"symptom_key={symptom_key!r}: probe_template must be an object"
        )
    kind = probe.get("kind")
    if kind not in PROBE_KINDS:
        raise CatalogLoadError(
            f"symptom_key={symptom_key!r}: probe_template.kind={kind!r} not "
            f"in {PROBE_KINDS}"
        )
    spec = probe.get("spec")
    if not isinstance(spec, dict):
        raise CatalogLoadError(
            f"symptom_key={symptom_key!r}: probe_template.spec must be an object"
        )
    timeout = probe.get("timeout_seconds")
    if timeout is not None and (
        not isinstance(timeout, (int, float)) or timeout <= 0 or timeout > 600
    ):
        raise CatalogLoadError(
            f"symptom_key={symptom_key!r}: probe_template.timeout_seconds must "
            f"be a number in (0, 600], got {timeout!r}"
        )

    if kind == "https":
        url = spec.get("url")
        if not isinstance(url, str) or not url.startswith("https://"):
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: probe_template.spec.url must "
                f"be an https:// URL, got {url!r}"
            )
        method = spec.get("method", "GET")
        if method not in ("GET", "HEAD"):
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: probe_template.spec.method must "
                f"be GET or HEAD, got {method!r}"
            )
    elif kind == "shell":
        cmd = spec.get("cmd")
        if not isinstance(cmd, str) or not cmd.strip():
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: probe_template.spec.cmd must "
                f"be a non-empty shell command string"
            )

    return probe


def _validate_deliverable_template(
    dt: Any, *, symptom_key: str
) -> dict[str, Any]:
    """FR1.deliverable_template sub-schema. Per CT9: all five required
    sub-fields present, Jinja2 templates parse, weight is a number, tags is
    a list of strings. Diagnostics name both symptom_key and sub-field."""
    if not isinstance(dt, dict):
        raise CatalogLoadError(
            f"symptom_key={symptom_key!r}: deliverable_template must be an "
            f"object"
        )

    for k in DT_REQUIRED_KEYS:
        if k not in dt:
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: deliverable_template.{k} is "
                f"required (FR1.deliverable_template)"
            )

    for tmpl_field in ("slug_template", "summary_template", "rationale_template"):
        val = dt[tmpl_field]
        if not isinstance(val, str) or not val.strip():
            raise CatalogLoadError(
                f"symptom_key={symptom_key!r}: deliverable_template.{tmpl_field} "
                f"must be a non-empty string"
            )
        _check_jinja2_parseable(val, symptom_key=symptom_key, sub_field=tmpl_field)

    weight = dt["weight"]
    if not isinstance(weight, (int, float)) or isinstance(weight, bool):
        raise CatalogLoadError(
            f"symptom_key={symptom_key!r}: deliverable_template.weight must "
            f"be a number, got {type(weight).__name__}"
        )

    tags = dt["tags"]
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        raise CatalogLoadError(
            f"symptom_key={symptom_key!r}: deliverable_template.tags must "
            f"be a list of strings"
        )

    return dt


def _validate_entry(entry: Any) -> SymptomEntry:
    """FR1 entry shape + sub-schemas. Returns SymptomEntry. Raises
    CatalogLoadError naming the offending symptom_key on failure."""
    if not isinstance(entry, dict):
        raise CatalogLoadError(
            "catalog entry must be an object; got "
            f"{type(entry).__name__}"
        )

    sk = entry.get("symptom_key")
    if not isinstance(sk, str) or not sk:
        raise CatalogLoadError(
            f"catalog entry missing required field symptom_key (entry={entry!r})"
        )
    if not SYMPTOM_KEY_RE.match(sk):
        raise CatalogLoadError(
            f"symptom_key={sk!r}: must be kebab-case [a-z0-9-]+"
        )

    for k in ENTRY_REQUIRED_KEYS:
        if k not in entry:
            raise CatalogLoadError(
                f"symptom_key={sk!r}: catalog entry missing required field "
                f"{k!r}"
            )

    desc = entry["description"]
    if not isinstance(desc, str) or not desc.strip():
        raise CatalogLoadError(
            f"symptom_key={sk!r}: description must be a non-empty string"
        )

    owning_track = entry["owning_track"]
    if not isinstance(owning_track, str) or not owning_track.strip():
        raise CatalogLoadError(
            f"symptom_key={sk!r}: owning_track must be a non-empty string"
        )

    obs = _validate_observation(entry["observation"], symptom_key=sk)
    probe = _validate_probe_template(entry["probe_template"], symptom_key=sk)
    dt = _validate_deliverable_template(entry["deliverable_template"], symptom_key=sk)

    threshold = entry.get("unmet_probe_threshold", DEFAULT_UNMET_PROBE_THRESHOLD)
    if not isinstance(threshold, int) or threshold < 1:
        raise CatalogLoadError(
            f"symptom_key={sk!r}: unmet_probe_threshold must be an int >= 1, "
            f"got {threshold!r}"
        )

    interval = entry.get("interval_seconds", DEFAULT_INTERVAL_SECONDS)
    if not isinstance(interval, int) or interval < 1:
        raise CatalogLoadError(
            f"symptom_key={sk!r}: interval_seconds must be an int >= 1, "
            f"got {interval!r}"
        )

    return SymptomEntry(
        symptom_key=sk,
        description=desc,
        owning_track=owning_track,
        observation=obs,
        probe_template=probe,
        deliverable_template=dt,
        unmet_probe_threshold=threshold,
        interval_seconds=interval,
        raw=dict(entry),
    )


# ------------------------------------------------------------------
# Public load / reload
# ------------------------------------------------------------------


def load_catalog(path: Path) -> Catalog:
    """Parse + validate the catalog file. Raises CatalogLoadError on any
    schema failure (per FR1's whole-file validation discipline — no partial
    loads).

    A missing file returns an empty Catalog (treated as a no-op generator
    per FR1: "A catalog with zero entries is permitted").
    """
    path = Path(path)
    if not path.exists():
        return Catalog(path=path, mtime=0.0, entries=[])

    try:
        mtime = path.stat().st_mtime
    except OSError as e:
        raise CatalogLoadError(f"cannot stat catalog file {path}: {e}") from e

    try:
        text = path.read_text(encoding="utf-8")
    except OSError as e:
        raise CatalogLoadError(f"cannot read catalog file {path}: {e}") from e

    if not text.strip():
        return Catalog(path=path, mtime=mtime, entries=[])

    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise CatalogLoadError(f"YAML parse error in {path}: {e}") from e

    if data is None:
        return Catalog(path=path, mtime=mtime, entries=[])

    if not isinstance(data, dict):
        raise CatalogLoadError(
            f"catalog top-level must be a mapping with a 'symptoms' key, "
            f"got {type(data).__name__}"
        )

    symptoms = data.get("symptoms", [])
    if not isinstance(symptoms, list):
        raise CatalogLoadError(
            f"catalog 'symptoms' must be a list, got {type(symptoms).__name__}"
        )

    entries: list[SymptomEntry] = []
    seen_keys: dict[str, int] = {}  # symptom_key → first-index, for FR1 dup detection
    for idx, raw in enumerate(symptoms):
        entry = _validate_entry(raw)
        if entry.symptom_key in seen_keys:
            raise CatalogLoadError(
                f"duplicate symptom_key={entry.symptom_key!r} "
                f"(first at index {seen_keys[entry.symptom_key]}, "
                f"again at index {idx})"
            )
        seen_keys[entry.symptom_key] = idx
        entries.append(entry)

    return Catalog(path=path, mtime=mtime, entries=entries)


def reload_if_changed(
    current: Catalog | None, path: Path
) -> tuple[Catalog, bool, CatalogLoadError | None]:
    """FR6: mtime-aware reload. Returns (catalog, reloaded, error).

    - reloaded=True iff disk mtime is strictly greater than current.mtime.
    - On validation failure (INV-4), returns (current, False, error). The
      prior catalog is preserved; the error is returned so the caller can
      log loudly. A None current with a failed first load returns
      (empty Catalog, False, error) — caller decides whether to fail boot.
    """
    path = Path(path)
    if not path.exists():
        empty = Catalog(path=path, mtime=0.0, entries=[])
        if current is None:
            return empty, False, None
        # Catalog was deleted under us; preserve prior (INV-4 spirit).
        return current, False, None

    try:
        disk_mtime = path.stat().st_mtime
    except OSError as e:
        err = CatalogLoadError(f"cannot stat catalog file {path}: {e}")
        if current is None:
            return Catalog(path=path, mtime=0.0, entries=[]), False, err
        return current, False, err

    if current is not None and disk_mtime <= current.mtime:
        return current, False, None

    try:
        fresh = load_catalog(path)
    except CatalogLoadError as e:
        # INV-4: preserve prior valid state; surface the error.
        if current is None:
            return Catalog(path=path, mtime=0.0, entries=[]), False, e
        return current, False, e

    return fresh, True, None
