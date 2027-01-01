"""Compute: the vocabularies the machine daemon, the server and the SDK share (probe-node spec, P0).
Wire shapes live beside this file; the Go daemon mirrors them and is held to `vectors/`."""

from __future__ import annotations

from ..units import BYTES_PER_KIB, SECONDS_PER_DAY, SECONDS_PER_MINUTE

#: How often a machine daemon sends a state report, and how many missed reports make a machine `silent`.
REPORT_INTERVAL_SECONDS = 15
SILENT_AFTER_MISSED_REPORTS = 3
#: A silent machine with no other signal is `retired` (credential revoked, stints closed) after this.
RETIRE_AFTER_SECONDS = SECONDS_PER_DAY
#: An `uninstalling` machine unheard this long since its newest report is `retired` (credential revoked for
#: good, stints closed): nothing on it heard the order, so it would otherwise read "Removing Probe" forever.
UNINSTALL_ORDER_TIMEOUT_SECONDS = 10 * SECONDS_PER_MINUTE
#: A pod-mode machine (`ephemeral`: one job's container) unheard this long is `retired`: a container never comes
#: back (a restart enrolls a new machine), so it does not wait out the 24 h a machine gets.
CONTAINER_GONE_AFTER_SECONDS = 5 * SECONDS_PER_MINUTE
#: The metric step grid, shared with the SDK hardware rail (`sdk/hardware/grid.py` HW_STEP_SECONDS).
STEP_SECONDS = SECONDS_PER_MINUTE
#: The latest full report is kept on the machine row for the live view; larger reports are refused. 256 KiB holds
#: ~750 occupants without points (conformance F-21; it was 64 KiB, ~190).
MAX_REPORT_BYTES = 256 * BYTES_PER_KIB
MAX_POINTS_PER_REPORT = 5_000
MAX_GPUS_PER_MACHINE = 64
MAX_OCCUPANTS_PER_GPU = 64
MAX_LABELS = 32
MAX_LABEL_CHARS = 256

#: Credential prefixes: an enrollment token joins machines; a machine credential is one machine's own key.
ENROLLMENT_TOKEN_PREFIX = "probe_machine_enrollment_"
MACHINE_CREDENTIAL_PREFIX = "probe_machine_credential_"

#: The only process environment keys a daemon may read and send. Everything else is dropped on the machine.
#: The session keys are the coding-agent harnesses' `session_env` (foundation/harness_registry/harnesses.json).
ENV_ALLOWLIST = frozenset(
    {
        "PROBE_RUN_ID",
        "PROBE_LAUNCH_ID",
        "SLURM_JOB_ID",
        #: A SkyPilot managed job's id (T5): its stint names it, and `probe compute job stop` refuses it.
        "SKYPILOT_MANAGED_JOB_ID",
        "RAY_JOB_ID",
        "TORCHELASTIC_RUN_ID",
        "CLAUDE_CODE_SESSION_ID",
        "CODEX_THREAD_ID",
        "PI_SESSION_ID",
        "PROBE_KIMI_SESSION_ID",
        "CURSOR_CONVERSATION_ID",
        "ANTIGRAVITY_CONVERSATION_ID",
        "PROBE_AGENT_SESSION",
    }
)
#: The session `probe exec` forwards to a job it launches elsewhere (a Ray job's runtime env), `<agent>:<id>`.
FORWARDED_SESSION_ENV_KEY = "PROBE_AGENT_SESSION"
#: Which allowlisted keys name a coding-agent session (an untracked occupant's owner), first found wins: an agent's
#: own variable, then the forwarded one (its `<agent>:` prefix dropped).
AGENT_SESSION_ENV_KEYS = (
    "CLAUDE_CODE_SESSION_ID",
    "CODEX_THREAD_ID",
    "PI_SESSION_ID",
    "PROBE_KIMI_SESSION_ID",
    "CURSOR_CONVERSATION_ID",
    "ANTIGRAVITY_CONVERSATION_ID",
    FORWARDED_SESSION_ENV_KEY,
)
#: The metric aggregations the server accepts (closed: one unknown value refuses the batch).
SERVER_AGGS = frozenset({"mean", "sum", "min", "max", "count"})
