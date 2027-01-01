# @scry.entry
# id: code.acceptance-criteria~e2788dc7
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "scope:runtime"
#   - "runtime"
#   - "topic:goal-pursuit"
#   - "goal-pursuit"
#   - "topic:acceptance-criteria"
#   - "acceptance-criteria"
#   - "topic:probe"
#   - "probe"
#   - "topic:deliverable"
#   - "deliverable"
#   - "kind:code"
# summary: >
#   Module K — S1gp acceptance-criteria implementation for the
#   deliverable primitive. Validates the optional `extras.acceptance`
#   block on a scoped deliverable marker (FR1 shape, INV-1 scoped-only,
#   INV-3 probe-kind enum), and runs shell+https probes against
#   that block (FR2 execution: exit-code-to-met-or-unmet for shell,
#   HTTP-2xx-to-met for https, hard wall-clock timeout up to 600s
#   killing the probe and counting it unmet). Pure data + execution
#   contract. Counter lifecycle (FR3), drift transition to
#   blocked-on-trigger (FR5), originator escalation (FR6), and
#   output-progress derivation (FR4) ship in subsequent wakes;
#   this module exposes the validator and the probe executor only.
#   Also: k_acceptance, acceptance block validator, probe executor,
#   shell probe, https probe, FR1 schema, INV-1 scoped-only, INV-3
#   probe kind enum, FR2 execution semantics, S1gp data layer,
#   spec.acceptance-criteria~3d347b94, probe.kind, probe.timeout_seconds,
#   timeout-kill, SIGTERM SIGKILL grace.
# rationale: >
#   Goal-pursuit needs a structured probe surface attached to a
#   deliverable so the dispatcher (S2gp) can determine whether the
#   underlying goal is met without re-deriving the contract on every
#   read. This module is the data + execution layer the dispatcher
#   integration depends on.
# applies: validating an acceptance block on a marker write, running a probe against a deliverable, deriving the probe verdict, refusing acceptance on ambient buckets, refusing non-enum probe.kind, computing the probe.timeout_seconds bound
# seeded_questions:
#   - "How does k_acceptance validate the acceptance block?"
#   - "extras.acceptance schema validation"
#   - "How does a shell probe execute?"
#   - "shell probe exit code timeout SIGTERM SIGKILL"
#   - "How does an HTTPS probe execute?"
#   - "https probe 2xx met non-2xx unmet timeout"
#   - "What probe kinds are allowed in v0.1.0?"
#   - "probe.kind enum shell https"
#   - "Why is an ambient bucket forbidden from carrying acceptance?"
#   - "INV-1 scoped-only acceptance ambient refusal"
# @scry.entry.end

"""
Module K — S1gp acceptance-criteria.

Implements per spec.acceptance-criteria~3d347b94:

  FR1   — extras.acceptance schema (probe spec, cadence, counter,
          threshold, last-probed metadata)
  FR2   — Probe execution semantics (shell + https with hard timeout)
  FR3   — Counter lifecycle (pure resolver: maps verdict +
          progress-since-last-probe + current_counter + threshold to
          a CounterOutcome; the dispatcher (S2gp) applies the
          resolution to the marker. Case (d) — at-threshold drift —
          is computed here and surfaced as
          `triggers_drift=True`; the actual drift transition (FR5)
          requires the spec.deliverable rev-5 `blocked-on-trigger`
          lifecycle state, owned by the cwt lineage.)
  FR4   — Output-progress derivation (consumes the shared
          bookkeeping-fragments exclusion list from agent/lib/
          dormant.py per DR3 — no parallel copy here).
  FR6   — Originator escalation message writer + FR6.1 filename
          convention + FR6.2 filesystem-existence idempotency check
          (active inbox + .consumed/ archive) + FR6.3 one-per-drift
          via timestamp-bearing filename.
  INV-1 — Scoped-only acceptance (refuse on ambient)
  INV-3 — Probe-kind enum closed in v0.1.0 (refuse non-{shell,https})
  INV-5 — One escalation per drift event (enforced by FR6.2 lookup)
  INV-6 — Probe execution honors timeout (hard kill on shell, hard
          abort on https)

NOT implemented in this module (deferred to follow-on wakes):

  FR5   — Drift transition to blocked-on-trigger (needs deliverable
          rev-5 lifecycle state, which the cwt lineage adds; the
          FR3 resolver flags drift candidates via
          CounterOutcome.triggers_drift but does not write).
  INV-4 — Atomic drift write (composes FR3.triggers_drift + FR5).
"""

from __future__ import annotations

import os
import signal
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


# ------------------------------------------------------------------
# Constants — normative from spec.acceptance-criteria~3d347b94 FR1
# ------------------------------------------------------------------

# INV-3: probe-kind enum closed in v0.1.0.
ALLOWED_PROBE_KINDS = ("shell", "https")

# FR1: timeout bounds.
TIMEOUT_MIN_SECONDS = 1
TIMEOUT_MAX_SECONDS = 600  # 10 minutes

# FR1: interval lower bound.
INTERVAL_MIN_SECONDS = 1

# FR1: counter lower bound.
COUNTER_MIN = 0

# FR1: threshold lower bound + default.
THRESHOLD_MIN = 1
THRESHOLD_DEFAULT = 5

# FR1: last_verdict enum.
ALLOWED_VERDICTS = ("met", "unmet")

# FR2: last_unmet_evidence is bounded for the escalation surface.
EVIDENCE_MAX_CHARS = 1024

# FR2 SIGTERM→SIGKILL grace window on shell probe timeout.
SHELL_KILL_GRACE_SECONDS = 5

# FR1 required keys (always present when the block is present).
_ACCEPTANCE_ALWAYS_REQUIRED = (
    "probe",            # nested object with kind/spec/timeout_seconds
    "interval_seconds",
    "unmet_probe_counter",
    "unmet_probe_threshold",
)

_PROBE_ALWAYS_REQUIRED = (
    "kind",
    "spec",
    "timeout_seconds",
)


# ------------------------------------------------------------------
# Error type
# ------------------------------------------------------------------


class AcceptanceValidationError(ValueError):
    """Raised by validate_acceptance_block on any FR1/INV-1/INV-3
    violation. The message names the offending key + observed
    value where applicable."""


# ------------------------------------------------------------------
# Probe verdict shape
# ------------------------------------------------------------------


@dataclass(frozen=True)
class ProbeVerdict:
    """Result of a single FR2 probe execution.

    `verdict` is one of "met" / "unmet". `evidence` is a short
    substrate-captured fingerprint suitable for
    extras.acceptance.last_unmet_evidence (empty string when
    verdict == "met"). `started_at` is ISO 8601 UTC of the moment
    the probe started; the FR2 caller stores this in
    last_probed_at.
    """

    verdict: str
    evidence: str
    started_at: str


# ------------------------------------------------------------------
# FR1 + INV-1 + INV-3 — schema validation
# ------------------------------------------------------------------


def validate_acceptance_block(extras: dict[str, Any]) -> None:
    """Validate the extras.acceptance block (if present) per FR1.

    Refuses:
      - INV-1: extras.shape == "ambient" AND extras.acceptance present
      - INV-3: extras.acceptance.probe.kind not in ALLOWED_PROBE_KINDS
      - FR1 shape: missing required keys, out-of-bound integers,
        non-https URLs for kind=="https", multi-line shell specs,
        bad types

    Absence of extras.acceptance is permitted on any shape (DR1).

    Args:
        extras: the deliverable marker's extras dict (the whole
                extras block, not just the acceptance subdict —
                INV-1 needs shape).

    Raises:
        AcceptanceValidationError on any conformance violation.
    """
    if "acceptance" not in extras:
        # DR1 — absence is permitted.
        return

    acceptance = extras["acceptance"]
    if not isinstance(acceptance, dict):
        raise AcceptanceValidationError(
            f"FR1: extras.acceptance MUST be an object, got "
            f"{type(acceptance).__name__}"
        )

    # INV-1 — scoped-only.
    shape = extras.get("shape")
    if shape == "ambient":
        raise AcceptanceValidationError(
            "INV-1: extras.acceptance is forbidden on ambient buckets; "
            "remove the acceptance block or change shape to 'scoped'"
        )

    # FR1 — required top-level keys.
    for k in _ACCEPTANCE_ALWAYS_REQUIRED:
        if k not in acceptance:
            raise AcceptanceValidationError(
                f"FR1: extras.acceptance missing required key {k!r}"
            )

    # FR1 — probe object.
    probe = acceptance["probe"]
    if not isinstance(probe, dict):
        raise AcceptanceValidationError(
            f"FR1: extras.acceptance.probe MUST be an object, got "
            f"{type(probe).__name__}"
        )
    for k in _PROBE_ALWAYS_REQUIRED:
        if k not in probe:
            raise AcceptanceValidationError(
                f"FR1: extras.acceptance.probe missing required key {k!r}"
            )

    # INV-3 — probe.kind enum.
    kind = probe["kind"]
    if kind not in ALLOWED_PROBE_KINDS:
        raise AcceptanceValidationError(
            f"INV-3: extras.acceptance.probe.kind={kind!r} not in "
            f"{ALLOWED_PROBE_KINDS} (v0.1.0 enum closed)"
        )

    # FR1 — probe.spec shape per kind.
    spec_value = probe["spec"]
    if not isinstance(spec_value, str) or not spec_value:
        raise AcceptanceValidationError(
            "FR1: extras.acceptance.probe.spec MUST be a non-empty string"
        )
    if kind == "shell":
        if "\n" in spec_value:
            raise AcceptanceValidationError(
                "FR1: extras.acceptance.probe.spec MUST be a single-line "
                "command for shell probes (no newlines)"
            )
    elif kind == "https":
        # FR2 — plain http:// forbidden, only https://.
        if not spec_value.startswith("https://"):
            raise AcceptanceValidationError(
                f"FR2: extras.acceptance.probe.spec={spec_value!r} for "
                "https probe MUST start with 'https://' (plain http:// "
                "is forbidden — no transport security → no probe)"
            )

    # FR1 — probe.timeout_seconds in [1, 600].
    timeout = probe["timeout_seconds"]
    if not isinstance(timeout, int) or isinstance(timeout, bool):
        raise AcceptanceValidationError(
            f"FR1: extras.acceptance.probe.timeout_seconds MUST be an "
            f"integer, got {type(timeout).__name__}"
        )
    if timeout < TIMEOUT_MIN_SECONDS or timeout > TIMEOUT_MAX_SECONDS:
        raise AcceptanceValidationError(
            f"FR1: extras.acceptance.probe.timeout_seconds={timeout} "
            f"out of bounds [{TIMEOUT_MIN_SECONDS}, "
            f"{TIMEOUT_MAX_SECONDS}]"
        )

    # FR1 — interval_seconds >= 1.
    interval = acceptance["interval_seconds"]
    if not isinstance(interval, int) or isinstance(interval, bool):
        raise AcceptanceValidationError(
            f"FR1: extras.acceptance.interval_seconds MUST be an "
            f"integer, got {type(interval).__name__}"
        )
    if interval < INTERVAL_MIN_SECONDS:
        raise AcceptanceValidationError(
            f"FR1: extras.acceptance.interval_seconds={interval} "
            f"MUST be >= {INTERVAL_MIN_SECONDS}"
        )

    # FR1 — unmet_probe_counter >= 0.
    counter = acceptance["unmet_probe_counter"]
    if not isinstance(counter, int) or isinstance(counter, bool):
        raise AcceptanceValidationError(
            f"FR1: extras.acceptance.unmet_probe_counter MUST be an "
            f"integer, got {type(counter).__name__}"
        )
    if counter < COUNTER_MIN:
        raise AcceptanceValidationError(
            f"FR1: extras.acceptance.unmet_probe_counter={counter} "
            f"MUST be >= {COUNTER_MIN}"
        )

    # FR1 — unmet_probe_threshold >= 1.
    threshold = acceptance["unmet_probe_threshold"]
    if not isinstance(threshold, int) or isinstance(threshold, bool):
        raise AcceptanceValidationError(
            f"FR1: extras.acceptance.unmet_probe_threshold MUST be an "
            f"integer, got {type(threshold).__name__}"
        )
    if threshold < THRESHOLD_MIN:
        raise AcceptanceValidationError(
            f"FR1: extras.acceptance.unmet_probe_threshold={threshold} "
            f"MUST be >= {THRESHOLD_MIN}"
        )

    # FR1 — last_verdict (optional) enum.
    if "last_verdict" in acceptance:
        lv = acceptance["last_verdict"]
        if lv not in ALLOWED_VERDICTS:
            raise AcceptanceValidationError(
                f"FR1: extras.acceptance.last_verdict={lv!r} not in "
                f"{ALLOWED_VERDICTS}"
            )

    # FR1 — last_probed_at required when counter > 0 OR last_verdict
    # is present (i.e. a probe has run).
    has_run_signal = counter > 0 or "last_verdict" in acceptance
    if has_run_signal and "last_probed_at" not in acceptance:
        raise AcceptanceValidationError(
            "FR1: extras.acceptance.last_probed_at MUST be present "
            "when unmet_probe_counter > 0 OR last_verdict is set"
        )

    # FR1 — last_unmet_evidence required when last_verdict == "unmet".
    if acceptance.get("last_verdict") == "unmet":
        if "last_unmet_evidence" not in acceptance:
            raise AcceptanceValidationError(
                "FR1: extras.acceptance.last_unmet_evidence MUST be "
                "present when last_verdict == 'unmet'"
            )


def parse_acceptance(extras: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Return extras.acceptance if present, else None.

    Convenience for callers that don't want to type-guard the key
    access. Does NOT validate; use validate_acceptance_block first
    if validation is required.
    """
    block = extras.get("acceptance")
    return block if isinstance(block, dict) else None


# ------------------------------------------------------------------
# FR2 — probe execution
# ------------------------------------------------------------------


def _iso_now_utc() -> str:
    """ISO 8601 UTC with 'Z' suffix (no microseconds, no offset)."""
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _truncate_evidence(text: str) -> str:
    """Truncate to EVIDENCE_MAX_CHARS preserving prefix."""
    if len(text) <= EVIDENCE_MAX_CHARS:
        return text
    return text[:EVIDENCE_MAX_CHARS]


def _first_line(text: str) -> str:
    """First line of text, stripped of trailing CR/LF."""
    if not text:
        return ""
    nl = text.find("\n")
    if nl == -1:
        return text.rstrip("\r")
    return text[:nl].rstrip("\r")


def run_probe(
    probe: dict[str, Any],
    *,
    cwd: Optional[str] = None,
) -> ProbeVerdict:
    """Execute a probe per FR2 and return a ProbeVerdict.

    The `probe` argument is `extras.acceptance.probe` — a dict with
    `kind`, `spec`, and `timeout_seconds`. The dispatcher hook
    (S2gp) supplies this directly from the marker.

    Args:
        probe: the probe spec (already FR1-validated; caller is
               responsible for running validate_acceptance_block
               on the host extras before scheduling).
        cwd:   working directory for shell probes; defaults to
               os.getcwd(). Ignored for https probes.

    Returns:
        ProbeVerdict with verdict ∈ {"met","unmet"}, an evidence
        string (empty for met, fingerprint for unmet), and the ISO
        timestamp the probe started.

    Raises:
        ValueError if probe.kind is not in ALLOWED_PROBE_KINDS — the
        caller is expected to have already validated, but this is a
        defensive guard so an unknown kind never escapes silently.
    """
    started_at = _iso_now_utc()
    kind = probe.get("kind")
    if kind == "shell":
        return _run_shell_probe(probe, started_at, cwd)
    if kind == "https":
        return _run_https_probe(probe, started_at)
    raise ValueError(
        f"run_probe: unsupported probe.kind={kind!r}; must be one of "
        f"{ALLOWED_PROBE_KINDS}"
    )


def _run_shell_probe(
    probe: dict[str, Any],
    started_at: str,
    cwd: Optional[str],
) -> ProbeVerdict:
    """FR2 shell-probe execution: exit-code-to-met-or-unmet with
    SIGTERM then SIGKILL on timeout (5s grace per
    SHELL_KILL_GRACE_SECONDS)."""
    cmd = probe["spec"]
    timeout = probe["timeout_seconds"]
    work_dir = cwd if cwd is not None else os.getcwd()

    # Use a process group so we can kill children. shell=True gives
    # us a /bin/sh wrapper which is what FR2 specifies (single-line
    # shell command).
    proc = subprocess.Popen(
        cmd,
        shell=True,
        cwd=work_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    try:
        _stdout, stderr = proc.communicate(timeout=timeout)
        rc = proc.returncode
    except subprocess.TimeoutExpired:
        # SIGTERM the group; if it doesn't exit within grace, SIGKILL.
        _kill_group(proc, signal.SIGTERM)
        try:
            _stdout, stderr = proc.communicate(
                timeout=SHELL_KILL_GRACE_SECONDS,
            )
        except subprocess.TimeoutExpired:
            _kill_group(proc, signal.SIGKILL)
            try:
                _stdout, stderr = proc.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                stderr = b""
        evidence = _truncate_evidence(
            f"timeout after {timeout}s: "
            f"{_first_line(_decode(stderr))}"
        )
        return ProbeVerdict(
            verdict="unmet",
            evidence=evidence,
            started_at=started_at,
        )

    if rc == 0:
        return ProbeVerdict(
            verdict="met",
            evidence="",
            started_at=started_at,
        )

    evidence = _truncate_evidence(
        f"exit {rc}: {_first_line(_decode(stderr))}"
    )
    return ProbeVerdict(
        verdict="unmet",
        evidence=evidence,
        started_at=started_at,
    )


def _kill_group(proc: subprocess.Popen, sig: int) -> None:
    """Best-effort process-group kill. Swallows OSError (process
    already gone)."""
    try:
        os.killpg(os.getpgid(proc.pid), sig)
    except (OSError, ProcessLookupError):
        pass


def _decode(b: Optional[bytes]) -> str:
    if b is None:
        return ""
    try:
        return b.decode("utf-8", errors="replace")
    except Exception:
        return ""


def _run_https_probe(
    probe: dict[str, Any],
    started_at: str,
) -> ProbeVerdict:
    """FR2 https-probe execution: GET, HTTP 2xx → met, else unmet.
    Hard request timeout per probe.timeout_seconds."""
    url = probe["spec"]
    timeout = probe["timeout_seconds"]

    request = Request(url, method="GET")
    try:
        with urlopen(request, timeout=timeout) as resp:
            status = resp.status
            try:
                body = resp.read(EVIDENCE_MAX_CHARS + 64)
            except Exception:
                body = b""
        if 200 <= status < 300:
            return ProbeVerdict(
                verdict="met",
                evidence="",
                started_at=started_at,
            )
        evidence = _truncate_evidence(
            f"{status}: {_first_line(_decode(body))}"
        )
        return ProbeVerdict(
            verdict="unmet",
            evidence=evidence,
            started_at=started_at,
        )
    except HTTPError as e:
        # urllib raises HTTPError on non-2xx; some Python versions
        # bubble; treat as unmet with the status.
        body = b""
        try:
            body = e.read(EVIDENCE_MAX_CHARS + 64)
        except Exception:
            pass
        evidence = _truncate_evidence(
            f"{e.code}: {_first_line(_decode(body)) or e.reason}"
        )
        return ProbeVerdict(
            verdict="unmet",
            evidence=evidence,
            started_at=started_at,
        )
    except URLError as e:
        # DNS, connection refused, TLS, etc.
        reason = getattr(e, "reason", e)
        evidence = _truncate_evidence(
            f"URLError: {_first_line(str(reason))}"
        )
        return ProbeVerdict(
            verdict="unmet",
            evidence=evidence,
            started_at=started_at,
        )
    except TimeoutError:
        evidence = _truncate_evidence(f"timeout after {timeout}s")
        return ProbeVerdict(
            verdict="unmet",
            evidence=evidence,
            started_at=started_at,
        )
    except Exception as e:  # pragma: no cover - defensive
        evidence = _truncate_evidence(
            f"{type(e).__name__}: {_first_line(str(e))}"
        )
        return ProbeVerdict(
            verdict="unmet",
            evidence=evidence,
            started_at=started_at,
        )


# ------------------------------------------------------------------
# FR6 — Originator escalation message at drift
# ------------------------------------------------------------------


# FR6.1: filename suffix. The full filename is
# "{drift_at_iso}-gp-drift-{deliverable_id}.md".
_ESCALATION_FILENAME_FMT = "{drift_at}-gp-drift-{deliverable_id}.md"


class EscalationWriteError(RuntimeError):
    """Raised when the FR6 escalation write hits an unrecoverable
    filesystem condition (e.g. originator inbox dir absent and
    cannot be created)."""


def escalation_filename(drift_at: str, deliverable_id: str) -> str:
    """Build the FR6.1 escalation filename for a drift event.

    Args:
        drift_at: ISO 8601 UTC timestamp using dashes for the time
            portion (e.g. "2026-05-21T10-24-06Z"). This is the
            canonical form used throughout the originator inbox; if
            the caller has a colon-form timestamp, normalize first.
        deliverable_id: the scry ID of the drifted deliverable,
            including the "~" separator (verbatim).

    Returns:
        The filename (basename only — no directory).
    """
    return _ESCALATION_FILENAME_FMT.format(
        drift_at=drift_at,
        deliverable_id=deliverable_id,
    )


def find_existing_escalation(
    *,
    originator_inbox_dir: Path,
    drift_at: str,
    deliverable_id: str,
) -> Optional[Path]:
    """FR6.2 idempotency lookup. Search both the active inbox AND
    the .consumed/ archive for an exact-filename match.

    Returns the Path to the first matching file found, or None if
    no match. Active-inbox match takes precedence over .consumed/
    (the active path is checked first), so a caller that re-emits
    after the originator has consumed but BEFORE moving will still
    find the consumed copy as long as the active file is gone.

    Args:
        originator_inbox_dir: path to
            agent/runtime/tracks/originator/inbox/
        drift_at: dashed-ISO UTC timestamp of the drift event
        deliverable_id: scry ID of the drifted deliverable

    Returns:
        Path of the existing escalation file, or None.
    """
    filename = escalation_filename(drift_at, deliverable_id)
    active_path = originator_inbox_dir / filename
    if active_path.exists():
        return active_path
    consumed_path = originator_inbox_dir / ".consumed" / filename
    if consumed_path.exists():
        return consumed_path
    return None


def build_escalation_body(
    *,
    deliverable_id: str,
    drift_at: str,
    owning_track: str,
    probe: dict[str, Any],
    unmet_probe_counter: int,
    unmet_probe_threshold: int,
    last_unmet_evidence: str,
) -> str:
    """Render the FR6 escalation message text (frontmatter + body).

    Frontmatter:
        from: <owning_track>
        to: originator
        kind: request
        at: <drift_at>
        subject: "Goal-pursuit drift: <deliverable_id> blocked"

    Body:
        - deliverable id + owning track
        - probe spec verbatim (kind + spec)
        - counter/threshold at drift
        - last_unmet_evidence verbatim
        - drift timestamp
        - recommended originator action (verbatim suggested options
          per spec FR6 — re-open, supersede, manual close)
    """
    probe_kind = probe.get("kind", "<unknown>")
    probe_spec = probe.get("spec", "<unknown>")
    subject = (
        f"Goal-pursuit drift: {deliverable_id} blocked"
    )

    # Use a literal block style for evidence (preserves whitespace,
    # avoids YAML/Markdown escaping pitfalls).
    evidence_section = (
        last_unmet_evidence
        if last_unmet_evidence is not None
        else ""
    )

    # v1 inbox-protocol §3.1: required schema_version + UUID v4 id.
    from agent.lib import inbox_protocol as _ip
    _msg_id = _ip.mint_uuid_v4()
    lines = [
        "---",
        "schema_version: 1",
        f"id: {_msg_id}",
        f"from: {owning_track}",
        "to: originator",
        "kind: request",
        f"at: {drift_at}",
        f'subject: "{subject}"',
        "---",
        "",
        "# Goal-pursuit drift — blocked-on-trigger",
        "",
        f"**Deliverable:** `{deliverable_id}`",
        f"**Owning track:** `{owning_track}`",
        f"**Drift transition at:** `{drift_at}`",
        "",
        "## Probe",
        "",
        f"- **kind:** `{probe_kind}`",
        f"- **spec:** `{probe_spec}`",
        "",
        "## Counter",
        "",
        f"- **at drift:** "
        f"{unmet_probe_counter} / {unmet_probe_threshold}",
        "",
        "## Last unmet evidence",
        "",
        "```",
        evidence_section,
        "```",
        "",
        "## Recommended action",
        "",
        "Respond with an inbox message naming the deliverable to "
        "either:",
        "",
        "- (a) re-open the deliverable for fresh probe runs, or",
        "- (b) supersede it via a new deliverable per "
        "`spec.deliverable~5af0b171` FR3 "
        "`blocked-on-trigger → superseded` row, or",
        "- (c) close it manually if the goal has been achieved "
        "out-of-band.",
        "",
    ]
    return "\n".join(lines)


def write_originator_escalation(
    *,
    originator_inbox_dir: Path,
    deliverable_id: str,
    drift_at: str,
    owning_track: str,
    probe: dict[str, Any],
    unmet_probe_counter: int,
    unmet_probe_threshold: int,
    last_unmet_evidence: str,
) -> Optional[Path]:
    """FR6 originator-escalation writer with FR6.2 idempotency.

    Writes an escalation message file to the originator inbox if
    no matching file already exists in either the active inbox or
    the .consumed/ archive. The match is by exact filename
    (FR6.1 convention: "{drift_at}-gp-drift-{deliverable_id}.md").

    The write is atomic via write-to-temp + rename. A crash
    mid-write leaves either a complete file under the FR6.1 path
    (subsequent retries detect as "already emitted") or a
    half-written temp file (the retry overwrites and renames, then
    detects as already-emitted on the following retry).

    Args:
        originator_inbox_dir: path to
            agent/runtime/tracks/originator/inbox/. The directory
            MUST exist (the originator track is a substrate
            invariant; callers are not expected to create it).
        deliverable_id: scry ID of the drifted deliverable.
        drift_at: dashed-ISO UTC timestamp of the drift event.
        owning_track: the deliverable's owning track name.
        probe: dict with at least "kind" and "spec" keys.
        unmet_probe_counter: counter value AT the drift point
            (post-increment; equals or exceeds threshold).
        unmet_probe_threshold: threshold value at drift.
        last_unmet_evidence: verbatim fingerprint of the unmet
            probe (e.g. "503: upstream unreachable",
            "1: command not found", "URLError: ...").

    Returns:
        Path of the written escalation file. Returns the existing
        file's path (unchanged on disk) if FR6.2 finds a match —
        callers can distinguish via existence check + file mtime
        comparison if needed, but for the FR6.3 contract the
        return value alone is sufficient.

    Raises:
        EscalationWriteError on missing originator-inbox dir.
    """
    if not originator_inbox_dir.exists():
        raise EscalationWriteError(
            f"FR6: originator inbox dir does not exist: "
            f"{originator_inbox_dir}"
        )
    if not originator_inbox_dir.is_dir():
        raise EscalationWriteError(
            f"FR6: originator inbox path is not a directory: "
            f"{originator_inbox_dir}"
        )

    # FR6.2 — filesystem-existence check across active + .consumed/.
    existing = find_existing_escalation(
        originator_inbox_dir=originator_inbox_dir,
        drift_at=drift_at,
        deliverable_id=deliverable_id,
    )
    if existing is not None:
        # Idempotent skip — re-emission of the same drift event is
        # forbidden by INV-5 / FR6.3. Return the existing path so
        # callers can log it without re-deriving.
        return existing

    # No match — write fresh escalation. Atomic write-then-rename:
    # the temp file lives in the same dir so rename is intra-fs.
    filename = escalation_filename(drift_at, deliverable_id)
    target_path = originator_inbox_dir / filename
    # The temp suffix carries the PID so concurrent retries don't
    # stomp each other's temp file before the rename lands.
    tmp_path = (
        originator_inbox_dir / f".{filename}.tmp.{os.getpid()}"
    )

    body = build_escalation_body(
        deliverable_id=deliverable_id,
        drift_at=drift_at,
        owning_track=owning_track,
        probe=probe,
        unmet_probe_counter=unmet_probe_counter,
        unmet_probe_threshold=unmet_probe_threshold,
        last_unmet_evidence=last_unmet_evidence,
    )

    try:
        tmp_path.write_text(body, encoding="utf-8")
        os.replace(tmp_path, target_path)
    except Exception:
        # Best-effort cleanup of the temp file if rename failed.
        try:
            tmp_path.unlink()
        except FileNotFoundError:
            pass
        except Exception:
            pass
        raise

    return target_path


# ------------------------------------------------------------------
# FR3 — Counter lifecycle resolver (pure)
# ------------------------------------------------------------------


# FR3 case identifiers — surfaced on CounterOutcome.case for the
# dispatcher to branch on.
COUNTER_CASE_MET = "met"
COUNTER_CASE_UNMET_WITH_PROGRESS = "unmet-with-progress"
COUNTER_CASE_UNMET_UNDER_THRESHOLD = "unmet-no-progress-under-threshold"
COUNTER_CASE_UNMET_AT_THRESHOLD = "unmet-no-progress-at-threshold"

ALL_COUNTER_CASES = (
    COUNTER_CASE_MET,
    COUNTER_CASE_UNMET_WITH_PROGRESS,
    COUNTER_CASE_UNMET_UNDER_THRESHOLD,
    COUNTER_CASE_UNMET_AT_THRESHOLD,
)


@dataclass(frozen=True)
class CounterOutcome:
    """Result of FR3 counter-lifecycle resolution for a single probe run.

    Fields:
      case:           one of ALL_COUNTER_CASES — the FR3 case identifier.
      new_counter:    the post-resolution value the dispatcher MUST
                      flush to the marker (INV-2: persisted counter
                      is the single source of truth).
      triggers_close: True iff case == "met"; the dispatcher MUST
                      invoke spec.deliverable~5af0b171 FR6 close-out
                      against the host deliverable.
      triggers_drift: True iff case ==
                      "unmet-no-progress-at-threshold"; the
                      dispatcher MUST (per FR5) atomically write the
                      `blocked-on-trigger` lifecycle transition AND
                      emit the FR6 originator escalation. The
                      transition itself is owned by FR5 and depends
                      on the spec.deliverable rev-5 lifecycle state.
      is_first_probe: True iff `last_probed_at` was absent on entry
                      (the dispatcher passed `is_first_probe=True`).
                      The FR3 final paragraph rule has already been
                      applied — output-progress was suppressed to
                      False for counter-accrual purposes.

    Pure value. The caller (S2gp dispatcher integration) is
    responsible for mutating the marker and synchronizing status ⇔
    extras.lifecycle per DR7.
    """

    case: str
    new_counter: int
    triggers_close: bool
    triggers_drift: bool
    is_first_probe: bool


def compute_counter_outcome(
    *,
    verdict: str,
    has_progress: bool,
    current_counter: int,
    threshold: int,
    is_first_probe: bool,
) -> CounterOutcome:
    """FR3 — pure counter-lifecycle resolver.

    Maps a probe-run outcome to the four-way FR3 case identifier and
    the post-resolution counter value. Does NOT mutate any marker
    and does NOT perform side effects; the dispatcher (S2gp) applies
    the resolution. Drift-case execution (FR5) requires the
    deliverable rev-5 `blocked-on-trigger` lifecycle state and is
    NOT performed here; this function only surfaces the drift
    decision via ``triggers_drift=True``.

    Args:
      verdict:         "met" or "unmet" — the probe-run terminal verdict.
      has_progress:    True iff the FR4 derivation found at least one
                       non-bookkeeping artifact attributed to the
                       deliverable since `last_probed_at` (or
                       `opened_at` if no probe has yet run).
      current_counter: the marker's
                       extras.acceptance.unmet_probe_counter at
                       entry. MUST be >= 0.
      threshold:       extras.acceptance.unmet_probe_threshold. MUST
                       be >= 1.
      is_first_probe:  True iff `last_probed_at` is absent (no probe
                       has yet run against this deliverable). Per
                       FR3 final paragraph, has_progress is treated
                       as False for counter accrual on the first
                       probe regardless of any output-progress since
                       `opened_at`.

    Returns:
      CounterOutcome — the resolved case + new counter value +
                       flags for close-out (`triggers_close`) and
                       drift (`triggers_drift`).

    Raises:
      ValueError: if `verdict` is not "met" or "unmet", or if
                  `current_counter` or `threshold` violate FR1
                  lower bounds.
    """
    if verdict not in ALLOWED_VERDICTS:
        raise ValueError(
            f"FR3: verdict MUST be one of {ALLOWED_VERDICTS}, got "
            f"{verdict!r}"
        )
    if not isinstance(current_counter, int) or isinstance(current_counter, bool):
        raise ValueError(
            f"FR3: current_counter MUST be an int, got "
            f"{type(current_counter).__name__}"
        )
    if current_counter < COUNTER_MIN:
        raise ValueError(
            f"FR3: current_counter={current_counter} violates FR1 lower "
            f"bound (>={COUNTER_MIN})"
        )
    if not isinstance(threshold, int) or isinstance(threshold, bool):
        raise ValueError(
            f"FR3: threshold MUST be an int, got "
            f"{type(threshold).__name__}"
        )
    if threshold < THRESHOLD_MIN:
        raise ValueError(
            f"FR3: threshold={threshold} violates FR1 lower bound "
            f"(>={THRESHOLD_MIN})"
        )

    # Case (a) — met. Counter resets; deliverable closes.
    if verdict == "met":
        return CounterOutcome(
            case=COUNTER_CASE_MET,
            new_counter=0,
            triggers_close=True,
            triggers_drift=False,
            is_first_probe=is_first_probe,
        )

    # verdict == "unmet" from here on.

    # FR3 final paragraph: on the first probe, has_progress is
    # treated as False for counter-accrual purposes regardless of
    # any output-progress since `opened_at`.
    effective_progress = False if is_first_probe else has_progress

    # Case (b) — unmet with progress. Counter resets; deliverable stays active.
    if effective_progress:
        return CounterOutcome(
            case=COUNTER_CASE_UNMET_WITH_PROGRESS,
            new_counter=0,
            triggers_close=False,
            triggers_drift=False,
            is_first_probe=is_first_probe,
        )

    # No effective progress. Counter accrues.
    next_counter = current_counter + 1

    # Case (d) — unmet, no progress, threshold reached.
    if next_counter >= threshold:
        return CounterOutcome(
            case=COUNTER_CASE_UNMET_AT_THRESHOLD,
            new_counter=next_counter,
            triggers_close=False,
            triggers_drift=True,
            is_first_probe=is_first_probe,
        )

    # Case (c) — unmet, no progress, below threshold.
    return CounterOutcome(
        case=COUNTER_CASE_UNMET_UNDER_THRESHOLD,
        new_counter=next_counter,
        triggers_close=False,
        triggers_drift=False,
        is_first_probe=is_first_probe,
    )


# ------------------------------------------------------------------
# FR4 — Output-progress derivation
# ------------------------------------------------------------------
#
# The dormant-fragments exclusion list is consumed from
# agent/lib/dormant.py per spec.acceptance-criteria~3d347b94 FR4 DR3
# — this module MUST NOT carry a parallel copy.


def has_non_bookkeeping_file_write(artifact_paths: list[str]) -> bool:
    """Return True iff at least one path is OUTSIDE the bookkeeping
    exclusion list defined in agent.lib.dormant.

    Pure predicate. The caller (S2gp dispatcher integration or
    derive_progress_since_last_probe below) plumbs in the absolute
    paths of every file the attributed wake wrote.
    """
    # Imported here (not at module top) to keep k_acceptance.py
    # importable in environments that exercise it without the
    # surrounding runtime — the import path agent.lib.dormant has
    # no side effects but the late-bind matches the established
    # module style in this file.
    from agent.lib.dormant import is_bookkeeping_path

    for p in artifact_paths:
        if not is_bookkeeping_path(p):
            return True
    return False


def derive_progress_since_last_probe(
    *,
    artifact_file_writes: Optional[list[str]] = None,
    inbox_messages_consumed: Optional[list[str]] = None,
    followup_mutations: Optional[list[str]] = None,
    commits_attributable: int = 0,
) -> bool:
    """FR4 — derive `progress-since-last-probe` from the M1/M2/M3
    attribution surface of every wake attributed to the host
    deliverable since `last_probed_at` (or `opened_at` if no probe
    has yet run).

    Returns True iff at least one non-bookkeeping artifact is
    present in any of the four contribution categories enumerated by
    spec.acceptance-criteria~3d347b94 FR4:

      1. a git commit attributable to the wake (commits_attributable
         > 0);
      2. an inbox message consumed by the owning track AND the act
         of consuming it — the move from `inbox/` to
         `inbox/.consumed/` is itself a non-bookkeeping artifact per
         FR4 even though the path lives under `agent/runtime/`;
      3. a followup file created in `followup/` or transitioned to
         `.completed/` / `blocked-on-trigger/` — also non-bookkeeping
         per FR4 even though the path is under `agent/runtime/`;
      4. a file write outside the bookkeeping exclusion list defined
         in `agent.lib.dormant.BOOKKEEPING_FRAGMENTS`.

    All four arguments are optional. Empty / absent collections do
    NOT contribute output-progress; per the spec, "an absent
    contribution is not output-progress" (see CT6 third case).

    Args:
      artifact_file_writes:    absolute paths of files written by
                               attributed wakes; classified against
                               the bookkeeping exclusion list.
      inbox_messages_consumed: paths of inbox messages consumed by
                               the owning track during attributed
                               wakes. Any non-empty value is a
                               non-bookkeeping signal (M2).
      followup_mutations:      paths of followup files mutated by
                               attributed wakes (created in
                               `followup/`, or transitioned to
                               `.completed/` or
                               `blocked-on-trigger/`). Any non-empty
                               value is a non-bookkeeping signal
                               (M3).
      commits_attributable:    integer count of git commits
                               attributable to the deliverable
                               during attributed wakes. > 0 is a
                               non-bookkeeping signal (M1).

    Returns:
      bool: True iff at least one signal qualifies as
            non-bookkeeping.
    """
    if commits_attributable > 0:
        return True
    if inbox_messages_consumed:
        return True
    if followup_mutations:
        return True
    if artifact_file_writes and has_non_bookkeeping_file_write(
        artifact_file_writes
    ):
        return True
    return False


# @scry.bind impl~e2788dc7 spec.acceptance-criteria~3d347b94#FR1,FR2,FR3,FR4,FR6,FR6.1,FR6.2,FR6.3,INV-1,INV-2,INV-3,INV-5,INV-6,DR3
