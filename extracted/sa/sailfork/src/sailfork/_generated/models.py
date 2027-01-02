# Written by `scripts/ops-drift.sh --write` (crates/sdk-gen) from the operation catalog. Edit the catalog, not this file.
from __future__ import annotations

from typing import Any, Literal, Optional, TypeAlias, Union

from pydantic import BaseModel, ConfigDict, Field


class _Model(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, protected_namespaces=())


class AcceptanceChange(_Model):
    """Supply zero for the first request, then the revision from the current issue."""
    decision: "AcceptanceAction"
    revision: int


class Advice(_Model):
    """One suggestion for sandboxes the caller can open."""
    basis: str
    cpus: float
    evidence: "AdviceEvidence"
    expires_at: Union[str, None] = Field(default=None, alias="expiresAt")
    kind: "AdviceKind"
    memory_mb: int = Field(alias="memoryMb")
    quarter_units_after: int = Field(alias="quarterUnitsAfter")
    quarter_units_now: int = Field(alias="quarterUnitsNow")
    repo: Union[str, None] = None
    sandbox: Union[str, None] = None
    saves_cents: int = Field(alias="savesCents")
    suggested_cpus: Union[float, None] = Field(default=None, alias="suggestedCpus")
    suggested_memory_mb: Union[int, None] = Field(default=None, alias="suggestedMemoryMb")
    suggested_minutes: Union[int, None] = Field(default=None, alias="suggestedMinutes")
    summary: str
    units_after: int = Field(alias="unitsAfter")
    units_now: int = Field(alias="unitsNow")
    vcpus: int


class AdviceEvidence(_Model):
    """What a suggestion rests on."""
    active_minutes: Union[int, None] = Field(default=None, alias="activeMinutes")
    days: int
    idle_seconds: Union[int, None] = Field(default=None, alias="idleSeconds")
    oom_runs: int = Field(alias="oomRuns")
    peak_cpu_milli: Union[int, None] = Field(default=None, alias="peakCpuMilli")
    peak_memory_mb: Union[int, None] = Field(default=None, alias="peakMemoryMb")
    period_days: int = Field(alias="periodDays")
    requested_minutes: Union[int, None] = Field(default=None, alias="requestedMinutes")
    runs: int


class AdvisoryDetail(_Model):
    """One problem in detail: what the databases say about it and the alerts of the repository (or organization) it
    stands for.
    """
    affected: list["AffectedRange"]
    alerts: list["DependencyAlert"]
    aliases: list[str]
    code: str
    cve: Union[str, None] = None
    details: str
    epss: Union[float, None] = None
    epss_percentile: Union[float, None] = Field(default=None, alias="epssPercentile")
    malicious: bool
    modified_at: Union[str, None] = Field(default=None, alias="modifiedAt")
    published_at: Union[str, None] = Field(default=None, alias="publishedAt")
    references: list["AdvisoryReference"]
    score: Union[float, None] = None
    severity: Union[str, None] = None
    summary: str
    vector: Union[str, None] = None
    weaknesses: list["Weakness"]


class AdvisoryReference(_Model):
    kind: str
    url: str


class AffectedRange(_Model):
    """A version range of a package that an advisory affects."""
    ecosystem: str
    fixed: Union[str, None] = None
    introduced: Union[str, None] = None
    last_affected: Union[str, None] = Field(default=None, alias="lastAffected")
    matches: list[str]
    package: str


class AffectedStep(_Model):
    command: str
    dir: str
    kind: str
    targets: list[str]


class AgentTrackingState(_Model):
    """Whether the account's agent work is tracked."""
    enabled: bool


class Annotation(_Model):
    """A note on lines of a file."""
    end_line: Union[int, None] = Field(default=None, alias="endLine")
    level: str
    message: str
    path: str
    start_line: int = Field(alias="startLine")
    title: Union[str, None] = None


class ApiError(_Model):
    """The error body every non-2xx response carries."""
    code: "ErrorCode"
    doc_url: str = Field(alias="docUrl")
    error: str
    hint: Union[str, None] = None
    param: Union[str, None] = None
    request_id: Union[str, None] = Field(default=None, alias="requestId")


class Artifacts(_Model):
    """`GET runs/{id}/artifacts`."""
    artifacts: list["RunArtifact"]


class AskOptionDraft(_Model):
    """An option an asker writes with a description."""
    description: Union[str, None] = None
    label: str


class AttachedForked(_Model):
    """A worktree made from an attached clone."""
    address: Union[str, None] = None
    branch: str
    files: int
    left_out: list[str] = Field(alias="leftOut")
    next: str
    worktree: str


class AttachedWorktree(_Model):
    """A clone attached with `sailfork worktree attach`, as of its last save. Only the person who attached it reads it."""
    base_sha: str = Field(alias="baseSha")
    branch: str
    created_at: str = Field(alias="createdAt")
    file_count: int = Field(alias="fileCount")
    files: list[str]
    folder: str
    id: str
    lease: int
    machine: str
    previous_sha: Union[str, None] = Field(default=None, alias="previousSha")
    repo: str
    saved_at: str = Field(alias="savedAt")
    snapshot_sha: str = Field(alias="snapshotSha")


class AttachedWorktrees(_Model):
    worktrees: list["AttachedWorktree"]


class AttentionRow(_Model):
    """One merge's attention record: what its risk score was and whether the threshold would have held it."""
    commit: str
    complete: bool
    incomplete_reason: Union[str, None] = Field(default=None, alias="incompleteReason")
    merged_at: str = Field(alias="mergedAt")
    pull: int
    score: Union[int, None] = None
    seconds_to_approve: Union[int, None] = Field(default=None, alias="secondsToApprove")
    threshold: int
    would_hold: Union[bool, None] = Field(default=None, alias="wouldHold")


class Attestation(_Model):
    """A merged change's provenance: a DSSE envelope whose payload is an in-toto statement with a SLSA provenance
    predicate. Ed25519 signs first, followed by ML-DSA-87 on new attestations.
    """
    log: Union["AttestationLog", None] = None
    payload: str
    payload_type: str = Field(alias="payloadType")
    redacted: bool
    signatures: list["AttestationSignature"]


class AttestationLog(_Model):
    """Inclusion of the full, unredacted envelope in the public log."""
    checkpoint: str
    envelope_hash: str = Field(alias="envelopeHash")
    inclusion: list[str]
    index: int


class AttestationSignature(_Model):
    """One signature of a DSSE envelope."""
    keyid: str
    sig: str


class AuditEvent(_Model):
    """`AuditEvent` of the frontend (`org-settings-sample.ts`) plus the machine-readable fields."""
    action: str
    actor: str
    agent: bool
    at: str
    id: str
    kind: "AuditKind"
    meta: dict[str, Any]
    target: str
    text: str


class AuditPage(_Model):
    events: list["AuditEvent"]
    next: Union[str, None] = None


class AutoConnectSettings(_Model):
    available: bool
    enabled: bool
    issuers: list[str]
    mcp_issuer: str = Field(alias="mcpIssuer")
    mcp_resource: str = Field(alias="mcpResource")
    tenant_id: str = Field(alias="tenantId")


class AutoMerge(_Model):
    """A pull request's auto-merge: `GET`, `PUT` and `DELETE pulls/{n}/auto-merge`."""
    by: Union[str, None] = None
    delete_branch: Union[bool, None] = Field(default=None, alias="deleteBranch")
    enabled: bool
    expected_head: Union[str, None] = Field(default=None, alias="expectedHead")
    merged: bool
    method: Union[str, None] = None
    position: Union[int, None] = None
    probe: Union["AutoMergeProbe", None] = None
    queued: bool
    since: Union[str, None] = None
    stack_top: Union[int, None] = Field(default=None, alias="stackTop")
    waiting: Union[str, None] = None


class AutoMergeProbe(_Model):
    """Active merged-result verification probe running for a queued auto-merge."""
    runs: list["AutoMergeProbeRun"]
    sha: str
    state: str


class AutoMergeProbeRun(_Model):
    """One CI run of an active auto-merge merged-result probe."""
    number: int
    state: str
    workflow: str


class AvatarSet(_Model):
    """The picture after an upload."""
    avatar_url: Union[str, None] = Field(default=None, alias="avatarUrl")


class BatchItem(_Model):
    """One issue of a batch. `{{ref}}` of another item in `title` or `body` becomes `#<number>`."""
    assignee: Union[str, None] = None
    blocked_by: Optional[list["ItemRef"]] = Field(default=None, alias="blockedBy")
    body: Optional[str] = None
    due: Union[str, None] = None
    estimate: Union[int, None] = None
    labels: Optional[list[str]] = None
    milestone: Union[str, None] = None
    parent: Union["ItemRef", None] = None
    priority: Optional["IssuePriority"] = None
    ref: str
    stage: Union["IssueStage", None] = None
    title: str


class BranchRestoreOutcome(_Model):
    """Per-branch outcome of `branches.restore`."""
    error: Union[str, None] = None
    name: str
    restored: bool
    sha: str


class BranchRestoreSpec(_Model):
    """One deleted branch to restore to a known commit SHA."""
    name: str
    sha: str


class BranchUpdated(_Model):
    """The answer of `POST pulls/{n}/update-branch` and `POST pulls/{n}/conflicts`."""
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    updated: bool


class BranchesRestored(_Model):
    """Result of restoring deleted branches on a repository."""
    results: list["BranchRestoreOutcome"]


class BriefCode(_Model):
    lines: list[str]
    start: int


class BriefComment(_Model):
    at: str
    author: str
    body: str
    charter: Union[str, None] = None
    proof: Union["CommentProof", None] = None
    suggestion: Union[str, None] = None


class BriefThread(_Model):
    """One unresolved review thread with the code it points at."""
    author: str
    code: Union["BriefCode", None] = None
    comments: list["BriefComment"]
    id: str
    line: int
    path: str
    quote: Union[str, None] = None
    side: "DiffSide"
    start_line: Union[int, None] = Field(default=None, alias="startLine")
    touched_by: Union["ThreadChange", None] = Field(default=None, alias="touchedBy")
    waiting_on: Union["Turn", None] = Field(default=None, alias="waitingOn")


class Caisson(_Model):
    address: Union[str, None] = None
    adopted: int
    ask: Union["CaissonAsk", None] = None
    attached: Union[str, None] = None
    base: "CaissonBase"
    branch: str
    branch_deleted: Union[bool, None] = Field(default=None, alias="branchDeleted")
    can_ship: Union[bool, None] = Field(default=None, alias="canShip")
    can_write: bool = Field(alias="canWrite")
    commits: list["PullCommit"]
    cursor: Union[str, None] = None
    delta: Union["CaissonDelta", None] = None
    dependencies: Union[list["CaissonDependency"], None] = None
    files: list["FileDiff"]
    forked: Union[str, None] = None
    forked_from: Union[str, None] = Field(default=None, alias="forkedFrom")
    holders: Union[int, None] = None
    id: str
    issue_restricted: Union[bool, None] = Field(default=None, alias="issueRestricted")
    notes: Union["CaissonNotes", None] = None
    opened_at: str = Field(alias="openedAt")
    opened_by: "Opener" = Field(alias="openedBy")
    opened_pull: Union["Pull", None] = Field(default=None, alias="openedPull")
    overlaps: list["Overlap"]
    pull: Union["CaissonPull", None] = None
    refused: Union["CaissonRefused", None] = None
    repo: str
    sandboxes: Union[list["CaissonSandbox"], None] = None
    scope: list[str]
    scope_overlaps: list["ScopeOverlap"] = Field(default=[], alias="scopeOverlaps")
    session: list["SessionStep"]
    shared: bool
    skipped_forks: list[str] = Field(alias="skippedForks")
    state: "CaissonState"
    stopped: Union[str, None] = None
    stopped_forks: list[str] = Field(alias="stoppedForks")
    title: str
    updated_at: str = Field(alias="updatedAt")


class CaissonAffected(_Model):
    """The test and build steps a caisson's changes affect."""
    changed: int
    mode: "AffectedMode"
    narrowing: str
    pruned: list[str]
    reason: str
    script: str
    skipped: list[str]
    steps: list["AffectedStep"]
    summary: str
    unowned: list[str]


class CaissonAsk(_Model):
    path: str
    why: str


class CaissonAskReview(_Model):
    """Details of the currently waiting held write on a caisson."""
    branch: str
    detail: Any = None
    from_: Union[str, None] = Field(default=None, alias="from")
    held_id: Union[str, None] = Field(default=None, alias="heldId")
    path: str
    repo: str
    why: str


class CaissonAskStatus(_Model):
    """Status of a specific held write on a caisson."""
    held_id: str = Field(alias="heldId")
    outcome: str
    path: str


class CaissonAstMatch(_Model):
    """One place an ast-grep pattern matched."""
    captures: dict[str, str]
    end_line: int = Field(alias="endLine")
    line: int
    path: str
    text: str


class CaissonAstMatches(_Model):
    """What a structural search found."""
    matches: list["CaissonAstMatch"]
    skipped: list[str]
    truncated: bool


class CaissonBase(_Model):
    branch: str
    sha: str


class CaissonBashResult(_Model):
    """How a bash run ended and what it changed."""
    changes: list["CaissonChanged"]
    dry_run: bool = Field(alias="dryRun")
    exit_code: int = Field(alias="exitCode")
    held: Any = None
    leases: list["LeaseConflict"]
    limit: Union[str, None] = None
    log_id: Union[str, None] = Field(default=None, alias="logId")
    log_truncated: Union[bool, None] = Field(default=None, alias="logTruncated")
    not_saved: Union[str, None] = Field(default=None, alias="notSaved")
    note: Union[str, None] = None
    ran_in: str = Field(alias="ranIn")
    rule: Any = None
    saved: bool
    skipped: list[str]
    stderr: str
    stderr_bytes: Union[int, None] = Field(default=None, alias="stderrBytes")
    stderr_truncated: bool = Field(alias="stderrTruncated")
    stdout: str
    stdout_bytes: Union[int, None] = Field(default=None, alias="stdoutBytes")
    stdout_truncated: bool = Field(alias="stdoutTruncated")


class CaissonBatchResult(_Model):
    """The answer of a batch."""
    changes: list["CaissonChanged"]
    dry_run: bool = Field(alias="dryRun")
    leases: list["LeaseConflict"]
    skipped: list[str]
    warnings: list[str] = []


class CaissonCancelled(_Model):
    """Active commands and jobs cancelled on a caisson."""
    cancelled_execs: int = Field(alias="cancelledExecs")
    cancelled_jobs: int = Field(alias="cancelledJobs")
    sandboxes: list[str]


class CaissonChange(_Model):
    """One file a caisson changes, as a list row draws it."""
    added: int
    added_bytes: int = Field(alias="addedBytes")
    path: str
    removed: int
    status: str


class CaissonChangeRequest(_Model):
    """One change in a batch: set exactly one of `edits`, `content`, `oid`, `delete`, `moveTo` or `restore`. `executable` goes
    with `edits`, `content` or `oid`, or alone on an existing file.
    """
    content: Union[str, None] = None
    delete: Optional[bool] = None
    edits: Union[list["CaissonEdit"], None] = None
    executable: Union[bool, None] = None
    move_to: Union[str, None] = Field(default=None, alias="moveTo")
    oid: Union[str, None] = None
    overwrite: Optional[bool] = None
    path: str
    restore: Optional[bool] = None
    symlink: Optional[bool] = None


class CaissonChanged(_Model):
    """What one change did."""
    action: str
    diff: str
    from_: Union[str, None] = Field(default=None, alias="from")
    oid: Union[str, None] = None
    path: str
    size: int


class CaissonCheckStep(_Model):
    """One command of a check and how it went."""
    command: str
    output: str
    status: str
    step: str


class CaissonChecked(_Model):
    """Every command a check ran, in order, and whether all of them passed."""
    formatted: list[str]
    note: Union[str, None] = None
    passed: bool
    steps: list["CaissonCheckStep"]


class CaissonCommitted(_Model):
    """One commit on a caisson's branch."""
    agent: bool
    at: str
    author: str
    format_note: Union[str, None] = Field(default=None, alias="formatNote")
    formatted: list[str]
    sha: str
    subject: str


class CaissonCompared(_Model):
    """Comparison of running the same command on a caisson's base commit and on its edits."""
    base: "SandboxExecResult"
    base_sha: str = Field(alias="baseSha")
    caisson: str
    edits: "SandboxExecResult"
    note: Union[str, None] = None
    only_in_base: list[str] = Field(alias="onlyInBase")
    only_in_edits: list[str] = Field(alias="onlyInEdits")
    verdict: str


class CaissonDelta(_Model):
    """What an answer to `after` carries of a caisson: every field but `session`, `files` and `commits` is whole."""
    files: bool
    from_: int = Field(alias="from")


class CaissonDependenciesStatus(_Model):
    caisson: str
    dependencies: list["CaissonDependency"]
    history: list["CaissonDependencyEvent"]


class CaissonDependency(_Model):
    """One upstream a worktree builds on."""
    latest: str
    mode: "CaissonDependencyMode"
    paths: list[str]
    revision: str
    source: str
    state: str


class CaissonDependencyEvent(_Model):
    action: str
    at: str
    revision: str
    source: str


class CaissonEdit(_Model):
    """One edit to a text file: an exact replacement (`old` and `new`), a regex replacement (`regex` and `new`), or
    lines inserted (`insertAfter` and `text`), or a definition replaced by name (`symbol`, `replace` and `new`).
    """
    all: Optional[bool] = None
    insert_after: Union[int, None] = Field(default=None, alias="insertAfter")
    new: Union[str, None] = None
    old: Union[str, None] = None
    regex: Union[str, None] = None
    replace: Union[str, None] = None
    symbol: Union[str, None] = None
    text: Union[str, None] = None


class CaissonFilesRead(_Model):
    files: list["CaissonFileRead"]


class CaissonGlob(_Model):
    paths: list[str]
    truncated: bool


class CaissonGrep(_Model):
    counts: Union[list["CaissonGrepCount"], None] = None
    files: Union[list[str], None] = None
    indexed: bool
    matches: Union[list["CaissonGrepMatch"], None] = None
    missing: list[str] = []
    mode: str
    next: Union[str, None] = None
    not_searched: list[str] = Field(alias="notSearched")
    resumed: bool
    searched: int
    skipped: list[str]
    truncated: bool


class CaissonGrepCount(_Model):
    count: int
    path: str


class CaissonGrepLine(_Model):
    line: int
    text: str


class CaissonGrepMatch(_Model):
    after: list["CaissonGrepLine"]
    before: list["CaissonGrepLine"]
    line: int
    path: str
    text: str


class CaissonIntended(_Model):
    """The symbols a caisson declared, and who else has them."""
    caisson: str
    conflicts: list["LeaseConflict"]
    risk: list["SymbolRisk"]
    skipped: list[str]
    symbols: list[str]


class CaissonJob(_Model):
    """A verification job and its result, bound to the caisson revision it started on."""
    caisson_id: str = Field(alias="caissonId")
    error: Any = None
    finished_at: Union[str, None] = Field(default=None, alias="finishedAt")
    id: str
    kind: "CaissonJobKind"
    result: Any = None
    revision: str
    shared_role: Union[str, None] = Field(default=None, alias="sharedRole")
    shared_run_id: Union[str, None] = Field(default=None, alias="sharedRunId")
    stale: bool
    started_at: str = Field(alias="startedAt")
    status: "CaissonJobStatus"


class CaissonLocated(_Model):
    """A caisson found by its id alone, with the owner its other routes go under."""
    address: Union[str, None] = None
    ask: Union["CaissonAsk", None] = None
    base: "CaissonBase"
    branch: str
    can_write: bool = Field(alias="canWrite")
    forked_from: Union[str, None] = Field(default=None, alias="forkedFrom")
    id: str
    opened_at: str = Field(alias="openedAt")
    opened_by: "Opener" = Field(alias="openedBy")
    owner: str
    pull: Union["CaissonPull", None] = None
    refused: Union["CaissonRefused", None] = None
    repo: str
    scope: list[str]
    state: "CaissonState"
    stopped: Union[str, None] = None
    title: str
    updated_at: str = Field(alias="updatedAt")


class CaissonLooked(_Model):
    """What linking looks to a caisson recorded."""
    caisson: str
    changed: list[str]
    recorded: int


class CaissonLspAnswer(_Model):
    """A language server's answer, or how far it is from one."""
    diagnostics: Union[list["CaissonLspPlace"], None] = None
    hover: Union[str, None] = None
    language: str
    locations: Union[list["CaissonLspPlace"], None] = None
    progress: list["CaissonLspProgress"]
    sandbox: str
    state: str
    truncated: Union[bool, None] = None


class CaissonLspPlace(_Model):
    """A place in a file, with the server's note about it."""
    code: Any = None
    column: Union[int, None] = None
    external: Union[bool, None] = None
    line: int
    message: Union[str, None] = None
    path: str
    severity: Union[str, None] = None
    text: Union[str, None] = None


class CaissonLspProgress(_Model):
    """A step of the language server's start-up."""
    message: Union[str, None] = None
    percentage: Union[int, None] = None
    title: str


class CaissonLspStopped(_Model):
    """The language server sandboxes that were stopped."""
    stopped: list[str]


class CaissonNotes(_Model):
    """The part of a caisson's session log that file notes read: where each file was edited, the real runs, and when the
    commits were made.
    """
    commits: list[str]
    edits: list["NotesEdit"]
    runs: list["NotesRun"]


class CaissonOidEntry(_Model):
    """Bulk OID lookup result for one path in a worktree."""
    oid: Union[str, None] = None
    path: str


class CaissonOidsResult(_Model):
    """Bulk OID lookup response for a worktree."""
    entries: list["CaissonOidEntry"]


class CaissonPage(_Model):
    """A page of caissons, newest first."""
    items: list["CaissonRow"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")


class CaissonPolicy(_Model):
    idle_minutes: int = Field(alias="idleMinutes")
    max_live: int = Field(alias="maxLive")
    max_live_limit: Union[int, None] = Field(default=None, alias="maxLiveLimit")
    max_live_per_agent: Union[int, None] = Field(default=None, alias="maxLivePerAgent")
    paths: list["PathRule"]
    require_review: "ReviewRequirement" = Field(alias="requireReview")
    scope_overlap: "ScopeOverlapRule" = Field(default="warn", alias="scopeOverlap")
    semantic_gates: Union["SemanticGates", None] = Field(default=None, alias="semanticGates")


class CaissonPreviewed(_Model):
    """A caisson's app, built and served at a link."""
    build: Union[str, None] = None
    check_token: str = Field(alias="checkToken")
    expires_at: str = Field(alias="expiresAt")
    listening: bool
    logs: str
    port: int
    preview: str
    reused: bool
    sandbox: str
    url: str


class CaissonPull(_Model):
    number: int
    repo: str


class CaissonRefused(_Model):
    at: str
    by: str
    note: str
    path: str


class CaissonReview(_Model):
    """One review of a caisson's code."""
    agent: bool
    at: str
    charter: Union[str, None] = None
    findings: list["ReviewFinding"]
    head: str
    head_sha: str = Field(alias="headSha")
    id: int
    post_error: Union[str, None] = Field(default=None, alias="postError")
    posted: Union[int, None] = None
    reviewer: str
    self_review: bool = Field(alias="selfReview")
    summary: str
    verdict: str
    via: Union[str, None] = None


class CaissonReviewStatus(_Model):
    """Where a caisson stands against the review its repository asks for."""
    blocked: Union[str, None] = None
    head: str
    level: str
    reviews: list["CaissonReview"]


class CaissonRow(_Model):
    """A caisson as a list shows it. With `brief` the row also names the files it changes and what it read."""
    address: Union[str, None] = None
    ask: Union["CaissonAsk", None] = None
    base: "CaissonBase"
    branch: str
    can_write: bool = Field(alias="canWrite")
    changes: Union[list["CaissonChange"], None] = None
    forked_from: Union[str, None] = Field(default=None, alias="forkedFrom")
    id: str
    opened_at: str = Field(alias="openedAt")
    opened_by: "Opener" = Field(alias="openedBy")
    pull: Union["CaissonPull", None] = None
    reads: Union[list[str], None] = None
    refused: Union["CaissonRefused", None] = None
    repo: str
    scope: list[str]
    state: "CaissonState"
    stats: Union["CaissonStats", None] = None
    stopped: Union[str, None] = None
    title: str
    updated_at: str = Field(alias="updatedAt")


class CaissonSandbox(_Model):
    """Summary of a live sandbox attached to a worktree."""
    expires_at: Union[str, None] = Field(default=None, alias="expiresAt")
    id: str
    state: str
    waits: Union[str, None] = None


class CaissonScoped(_Model):
    """A caisson after its scope was widened: what the call added and the scope now, not the caisson's diff."""
    added: list[str]
    files: int
    id: str
    scope: list[str]


class CaissonSeriesApplied(_Model):
    """Result of applying a verified mail patch series to a clean worktree in one server call."""
    applied: int
    check_error: Union[str, None] = Field(default=None, alias="checkError")
    checks: Union["CaissonJob", None] = None
    files: list[str]
    id: str
    series: str


class CaissonShipped(_Model):
    """What a ship did: the commit it made (null when nothing was pending), and the pull request it opened or found
    already open.
    """
    auto_merge: Union["AutoMerge", None] = Field(default=None, alias="autoMerge")
    auto_merge_error: Union[str, None] = Field(default=None, alias="autoMergeError")
    auto_merge_held: Union[str, None] = Field(default=None, alias="autoMergeHeld")
    commit: Union[str, None] = None
    compared: int
    conflicts: list["PairConflict"]
    format_note: Union[str, None] = Field(default=None, alias="formatNote")
    formatted: list[str]
    not_compared: int = Field(default=0, alias="notCompared")
    pull: "Pull"
    release_error: Union[str, None] = Field(default=None, alias="releaseError")
    repo: str
    reused: bool


class CaissonStats(_Model):
    """Totals of a caisson's changes, without its files."""
    added: int
    files: int
    removed: int


class CaissonTestOutputFile(_Model):
    """One output file collected from `/work` after a test command."""
    content_base64: Union[str, None] = Field(default=None, alias="contentBase64")
    error: Union[str, None] = None
    name: str
    path: str
    size: int


class CaissonTestOutputs(_Model):
    """Files collected from `/work` matching `outputs` patterns after a test command."""
    files: list["CaissonTestOutputFile"]
    missing: list[str]
    omitted: int


class CaissonTested(_Model):
    """How a test run ended."""
    affected: Union["CaissonAffected", None] = None
    missing_command_hint: Union[str, None] = Field(default=None, alias="missingCommandHint")
    note: Union[str, None] = None
    nothing_affected: Union[bool, None] = Field(default=None, alias="nothingAffected")
    notice: Union[str, None] = None
    outputs: Union["CaissonTestOutputs", None] = None
    result: "SandboxExecResult"
    sandbox: str
    sandbox_check: Union[dict[str, Any], None] = Field(default=None, alias="sandboxCheck")
    saved: Union[dict[str, Any], None] = None
    shared_role: Union[str, None] = Field(default=None, alias="sharedRole")
    shared_run_id: Union[str, None] = Field(default=None, alias="sharedRunId")
    sizing: Union[dict[str, Any], None] = None
    unsaved: Union["CaissonUnsaved", None] = None


class CaissonUnsaved(_Model):
    """Files modified in `/work` that were not saved back to the caisson."""
    conflict: Union[str, None] = None
    files: list[str]
    total: int


class CaissonUpstreamInput(_Model):
    """One upstream dependency to attach when opening or ensuring a worktree's dependencies."""
    mode: Union["CaissonDependencyMode", None] = None
    revision: Union[str, None] = None
    source: str


class Capacity(_Model):
    """Room on a host, in the three dimensions placement guarantees."""
    disk_gb: int = Field(alias="diskGb")
    memory_mb: int = Field(alias="memoryMb")
    vcpus: int


class ChangedSymbol(_Model):
    """One definition a change adds, removes or changes the body of."""
    change: "SymbolChange"
    container: Union[str, None] = None
    end_line: int = Field(alias="endLine")
    kind: str
    line: int
    name: str
    path: str
    signature: bool


class Charter(_Model):
    """A live agent: who it answers for, what it reaches and until when."""
    branches: list[str]
    created_at: str = Field(alias="createdAt")
    expires: str
    id: str
    issue: Union[str, None] = None
    last_used: Union[str, None] = Field(default=None, alias="lastUsed")
    machine_minutes: Union[int, None] = Field(default=None, alias="machineMinutes")
    name: str
    parent: Union[str, None] = None
    paths: Union[list[str], None] = None
    repos: list[str]
    user: str


class CharterCreated(_Model):
    """A new agent and its secret, shown once."""
    charter: "Charter"
    secret: str


class CharterEnded(_Model):
    """The agents a removal ended."""
    ended: list[str]


class Check(_Model):
    """One CI job, or one check run an app or a person reported, on a pull request's head commit, from
    `GET pulls/{n}/checks`. A check run has `run` 0, an empty `job` and its reporter's name as `workflow`.
    """
    check_run: Union["CheckRun", None] = Field(default=None, alias="checkRun")
    failed_steps: list["CheckStep"] = Field(alias="failedSteps")
    finished_at: Union[str, None] = Field(default=None, alias="finishedAt")
    job: str
    name: str
    required_as: Union[str, None] = Field(default=None, alias="requiredAs")
    run: int
    run_address: Union[str, None] = Field(default=None, alias="runAddress")
    seconds: Union[float, None] = None
    source: "CheckSource"
    started_at: str = Field(alias="startedAt")
    state: "CheckState"
    workflow: str


class CheckAnnotation(_Model):
    """A note on lines of a file, as a check run keeps it."""
    end_line: int = Field(alias="endLine")
    level: "CheckAnnotationLevel"
    message: str
    path: str
    start_line: int = Field(alias="startLine")
    title: Union[str, None] = None


class CheckRun(_Model):
    """A check run as every route shows it."""
    actions: list["CheckRunButton"]
    annotations: list["CheckAnnotation"]
    app: Union["CheckRunApp", None] = None
    completed_at: Union[str, None] = Field(default=None, alias="completedAt")
    conclusion: Union["CheckRunConclusion", None] = None
    created_at: str = Field(alias="createdAt")
    details_url: Union[str, None] = Field(default=None, alias="detailsUrl")
    external_id: Union[str, None] = Field(default=None, alias="externalId")
    head_sha: str = Field(alias="headSha")
    id: int
    name: str
    output: "CheckRunText"
    owner: str
    started_at: Union[str, None] = Field(default=None, alias="startedAt")
    state: "CheckState"
    status: "CheckRunStatus"
    updated_at: str = Field(alias="updatedAt")


class CheckRunAction(_Model):
    """A button on a check run."""
    description: Optional[str] = None
    identifier: str
    label: str


class CheckRunApp(_Model):
    """The app that reports a check run."""
    name: str
    slug: str


class CheckRunBody(_Model):
    """Text shown with a check run, and the annotations on files that come with it."""
    annotations: Optional[list["Annotation"]] = None
    summary: Union[str, None] = None
    text: Union[str, None] = None
    title: Union[str, None] = None


class CheckRunButton(_Model):
    """A button on a check run, as the run shows it."""
    description: str
    identifier: str
    label: str


class CheckRunList(_Model):
    """The check runs on a commit."""
    check_runs: list["CheckRun"] = Field(alias="checkRuns")
    total: int


class CheckRunText(_Model):
    """What a check run says."""
    summary: Union[str, None] = None
    text: Union[str, None] = None
    title: Union[str, None] = None


class CheckStanding(_Model):
    """One passing CI job and whether its result still holds."""
    changed: list[str]
    changed_count: int = Field(alias="changedCount")
    job: str
    landed: Union[str, None] = None
    name: str
    reason: Union[str, None] = None
    run: int
    standing: "Standing"
    workflow: str


class CheckStep(_Model):
    index: int
    name: str


class ChecksCoverage(_Model):
    """Changed lines that no test ran, from `GET pulls/{n}/checks`, read from the lcov or Cobertura reports the head's
    jobs wrote. A hint, never a result: present only when some job stored a report and either executable changed
    lines were not run or a job's report could not be used. The full list is at `ci.pull_coverage`.
    """
    command: str
    examples: list[str]
    executable: int
    files: int
    known: bool
    not_in_report: int = Field(alias="notInReport")
    reason: Union[str, None] = None
    unrun: int


class ChecksTests(_Model):
    """How a pull request's test runs differ from its base branch, summed over its workflows, from `GET pulls/{n}/checks`.
    Present only when a test disappeared, became skipped or started failing; the full lists are at `ci.pull_tests`.
    """
    became_skipped: int = Field(alias="becameSkipped")
    command: str
    disappeared: int
    examples: list[str]
    started_failing: int = Field(alias="startedFailing")
    unknown: int


class ChecksUnopened(_Model):
    """Changed files that no job of a pull request's head looked at, from `GET pulls/{n}/checks`. A hint, never a result:
    present only when the repository turns read sets on and either some files were not looked at or it could not be
    told. A job looked at a file when it read it, found it absent or `stat`ed it. The full list is at `ci.pull_unopened`.
    """
    changed: int
    command: str
    examples: list[str]
    known: bool
    reason: Union[str, None] = None
    unopened: int


class Claim(_Model):
    """The lease an agent holds on an issue; it lapses at `until` unless renewed."""
    agent: Union[str, None] = None
    at: str
    by: str
    client: Union[str, None] = None
    id: Union[str, None] = None
    last_update_at: Union[str, None] = Field(default=None, alias="lastUpdateAt")
    parent_lease: Union[str, None] = Field(default=None, alias="parentLease")
    session: Union[str, None] = None
    surface: Union["Surface", None] = None
    token: Union[str, None] = None
    until: Union[str, None] = None


class CleanFailure(_Model):
    error: str
    name: str


class CleanedCategory(_Model):
    """What a cleanup found in one category. With `dry_run`, `removed` is 0 and `count` and `bytes` are what a real run
    would remove.
    """
    bytes: int
    category: "CleanCategory"
    count: int
    failed: list["CleanFailure"]
    held: int
    removed: int


class CloneDefaults(_Model):
    """How `sailfork repo clone` clones a repository when the caller passes no options: the folders to check out and
    whether to skip file contents until they are needed (a blobless partial clone). Set by repo admins.
    """
    blobless: bool
    sparse: list[str]


class CloneDefaultsEdit(_Model):
    """Partial update to a repository's clone defaults; omitted fields keep their existing values."""
    blobless: Union[bool, None] = None
    sparse: Union[list[str], None] = None


class CloudRun(_Model):
    """One coding agent working on one issue, on the machine of the person who started it."""
    agent: "RunAgent"
    ask: Union[str, None] = None
    created_at: str = Field(alias="createdAt")
    deadline_at: Union[str, None] = Field(default=None, alias="deadlineAt")
    doing: Union[str, None] = None
    ended_at: Union[str, None] = Field(default=None, alias="endedAt")
    id: str
    instructions: Union[str, None] = None
    issue: int
    issue_title: Union[str, None] = Field(default=None, alias="issueTitle")
    milestone_run: Union[str, None] = Field(default=None, alias="milestoneRun")
    minutes: int
    model: Union[str, None] = None
    note: Union[str, None] = None
    onto: Union[int, None] = None
    pull: Union[int, None] = None
    repo: str
    result: Union[str, None] = None
    resumes_at: Union[str, None] = Field(default=None, alias="resumesAt")
    started_at: Union[str, None] = Field(default=None, alias="startedAt")
    state: "CloudRunState"
    timed_out: bool = Field(alias="timedOut")
    url: str
    waited: int
    waiting_for: Union["CloudRunWait", None] = Field(default=None, alias="waitingFor")
    waiting_since: Union[str, None] = Field(default=None, alias="waitingSince")
    worktree: Union[str, None] = None


class CloudRunBatchAnswer(_Model):
    """Result of [`CloudRunBatchStart`]."""
    errors: list["CloudRunBatchError"]
    needs_setup: bool = Field(alias="needsSetup")
    started: list["CloudRunBatchStarted"]


class CloudRunBatchError(_Model):
    """One issue that could not be started in [`CloudRunBatchStart`]."""
    issue: int
    message: str
    repo: str
    status: int


class CloudRunBatchItem(_Model):
    """One issue in a [`CloudRunBatchStart`] request."""
    issue: int
    repo: str


class CloudRunBatchStarted(_Model):
    """One run started by [`CloudRunBatchStart`]."""
    created: bool
    run: "CloudRun"


class CloudRunEvent(_Model):
    """One thing that happened in a cloud run. Keys and tokens in it are masked, and a long `body` is cut."""
    at: str
    body: str
    kind: "CloudRunEventKind"
    seq: int


class CloudRunEvents(_Model):
    """Events of a cloud run, oldest first."""
    events: list["CloudRunEvent"]
    more: bool
    state: "CloudRunState"


class CloudRunPage(_Model):
    """A page of cloud runs, newest first."""
    items: list["CloudRun"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")


class CodeLine(_Model):
    column: int
    number: int
    ranges: list[list[int]]
    text: str


class CodeSnippet(_Model):
    lines: list["CodeLine"]


class Collision(_Model):
    """One definition that one change removes or re-signs while the other uses its name."""
    direction: "CollisionDirection"
    other: "CollisionPeer"
    references: list["RefSite"]
    symbol: "ChangedSymbol"


class CollisionPeer(_Model):
    """The other change of a collision."""
    branch: str
    caisson: Union[str, None] = None
    caisson_address: Union[str, None] = Field(default=None, alias="caissonAddress")
    holder: str
    kind: "ChangeSource"
    pull: Union[int, None] = None
    title: str


class CollisionScan(_Model):
    """What one answer looked at and left out."""
    caissons: int
    capped: bool
    more_in_flight: bool = Field(alias="moreInFlight")
    pulls: int
    refs_truncated: bool = Field(alias="refsTruncated")
    unavailable: int


class Collisions(_Model):
    """The collisions of one in-flight change with the others."""
    collisions: list["Collision"]
    ref: str
    rules: str
    scan: "CollisionScan"


class CommentProof(_Model):
    """A command and its result attached to a comment."""
    command: str
    commit: Union[str, None] = None
    exit_code: Union[int, None] = Field(default=None, alias="exitCode")
    output: str
    source: "ProofSource"
    verified: bool


class CommitContinues(_Model):
    """Where a path's history goes on past a merge that brought its repository in as a folder."""
    commit: str
    path: str


class CommitPage(_Model):
    commits: list["CommitRecord"]
    counts: Union[list[Union[int, None]], None] = None
    cursor: Union[str, None] = None
    cut: Union[bool, None] = None
    indexed: Union[int, None] = None
    next: Union[str, None] = None
    partial: Union[bool, None] = None
    sha: Union[str, None] = None


class CommitRecord(_Model):
    """A commit as the explorer API sends it. The same keys as `Commit`; the SDKs know it by this name."""
    added: int
    at: str
    author: str
    committed_at: Union[str, None] = Field(default=None, alias="committedAt")
    continues: Union["CommitContinues", None] = None
    email: str
    files: int
    path: Union[str, None] = None
    pending: bool
    removed: int
    sha: str
    short: str
    subject: str
    verification: Union["CommitVerification", None] = None


class CommitSigner(_Model):
    """The account that signed a commit or tag."""
    avatar_url: Union[str, None] = Field(default=None, alias="avatarUrl")
    handle: str
    name: str


class CommitVerification(_Model):
    """Whether a commit or tag signature verified, as the badge shows it."""
    key_fingerprint: Union[str, None] = Field(default=None, alias="keyFingerprint")
    kind: Union["SignatureKind", None] = None
    reason: Union[str, None] = None
    signer: Union["CommitSigner", None] = None
    state: "VerificationState"
    verified_at: Union[str, None] = Field(default=None, alias="verifiedAt")


class CommitView(_Model):
    """What `commit view --json` prints: the server's answer for `GET commits/{sha}`, passed through whole."""
    body: str
    child: Union["CommitRecord", None] = None
    commit: "CommitRecord"
    files: list["FileDiff"]
    files_total: int = Field(alias="filesTotal")
    parent: Union["CommitRecord", None] = None


class CompareFiles(_Model):
    """One page of a comparison's files with their hunks."""
    files: list["FileDiff"]
    from_: int = Field(alias="from")


class CompareView(_Model):
    """`head` against `base`: the commits `head` adds since their merge base and the files it changes."""
    ahead: int
    ahead_more: Union[bool, None] = Field(default=None, alias="aheadMore")
    base: Union[str, None] = None
    behind: int
    behind_more: Union[bool, None] = Field(default=None, alias="behindMore")
    commits: list["CommitRecord"]
    files: list["FileDiff"]
    files_more: Union[bool, None] = Field(default=None, alias="filesMore")
    files_total: int = Field(alias="filesTotal")
    files_truncated: bool = Field(default=False, alias="filesTruncated")
    head: Union[str, None] = None
    merge_base: Union[str, None] = Field(default=None, alias="mergeBase")


class ConflictFile(_Model):
    base: Union["ConflictSide", None] = None
    head: Union["ConflictSide", None] = None
    kind: "ConflictKind"
    merged: Union[str, None] = None
    path: str


class ConflictResolution(_Model):
    """Exactly one of `content` (the resolved text) or `take` (one side's version, which deletes the path when that
    side has none).
    """
    content: Union[str, None] = None
    path: str
    take: Union["ConflictTake", None] = None


class ConflictSide(_Model):
    binary: bool
    mode: int
    sha: str
    size: int


class ContextEntry(_Model):
    """One thing a writer added to an issue's context. Only Sailfork writes `verified` entries, from `caisson test` and
    `caisson check` runs it saw.
    """
    agent: Union[str, None] = None
    at: str
    branch: Union[str, None] = None
    by: str
    commit: Union[str, None] = None
    exit_code: Union[int, None] = Field(default=None, alias="exitCode")
    id: str
    kind: "ContextEntryKind"
    paths: list[str]
    rule: Union[int, None] = None
    session: Union[str, None] = None
    stale: bool
    text: str


class ContractBreak(_Model):
    """A route, a migration rule or an exported Rust item a change breaks."""
    consumers: list[str]
    consumers_truncated: bool = Field(alias="consumersTruncated")
    kind: str
    path: str
    summary: str


class Contributor(_Model):
    """Someone who wrote commits."""
    commits: int
    email: str
    first_at: str = Field(alias="firstAt")
    last_at: str = Field(alias="lastAt")
    months: list[tuple[str, int]]
    name: str
    person: Union["ResolvedPerson", None] = None


class ContributorCount(_Model):
    """How far a count is."""
    done: int
    state: "ContributorCountState"
    total: Union[int, None] = None


class ContributorPage(_Model):
    """Who committed to the default branch."""
    commits: Union[int, None] = None
    counted: "ContributorCount"
    head: Union[str, None] = None
    items: list["Contributor"]
    limited: bool
    merges: Union[int, None] = None
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")
    people: Union[int, None] = None
    source: Union["ContributorSource", None] = None


class ContributorSource(_Model):
    """Where an imported project came from, as the merge that brought it in says."""
    commit: str
    url: Union[str, None] = None
    without_history: bool = Field(alias="withoutHistory")


class CreatedIssue(_Model):
    """An issue a batch created."""
    number: int
    ref: str
    url: str


class Delegate(_Model):
    """The agent working an issue right now: a live lease, seen from outside."""
    agent: str
    client: Union[str, None] = None
    last_update_at: Union[str, None] = Field(default=None, alias="lastUpdateAt")
    lease_id: Union[str, None] = Field(default=None, alias="leaseId")
    owner: str
    parent_lease: Union[str, None] = Field(default=None, alias="parentLease")
    session: Union[str, None] = None
    surface: Union["Surface", None] = None
    token_id: str = Field(alias="tokenId")
    until: str


class DelegateAsk(_Model):
    """Asks one of the caller's own agent tokens to take the issue."""
    token_id: str = Field(alias="tokenId")


class DelegateRequest(_Model):
    """A person asking one of their agents to take an issue."""
    agent: str
    at: str
    by: str
    token_id: str = Field(alias="tokenId")


class DelegatedRuntimeUsage(_Model):
    coverage: str
    expires_at: str = Field(alias="expiresAt")
    limit_seconds: int = Field(alias="limitSeconds")
    one_run: bool = Field(alias="oneRun")
    reserved_seconds: int = Field(alias="reservedSeconds")
    used_seconds: int = Field(alias="usedSeconds")


class DelegatedSandbox(_Model):
    auto: Union[str, None] = None
    cache: Union[bool, None] = None
    caisson: Union[str, None] = None
    class_: Union["SandboxClass", None] = Field(default=None, alias="class")
    cpus: Union[float, None] = None
    disk_gb: Union[int, None] = Field(default=None, alias="diskGb")
    dotenv: Union[bool, None] = None
    env: Optional[dict[str, str]] = None
    fresh_workspace: Union[bool, None] = Field(default=None, alias="freshWorkspace")
    host: Union[str, None] = None
    image: Union[str, None] = None
    labels: Optional[list[str]] = None
    memory_mb: Union[int, None] = Field(default=None, alias="memoryMb")
    minutes: Union[int, None] = None
    network: Union[str, None] = None
    persistent: Union[bool, None] = None
    ref: Union[str, None] = None
    repo: Union[str, None] = None
    secrets: Union[bool, None] = None
    size: Union["SandboxSizeMode", None] = None
    sparse: Optional[list[str]] = None
    token: Union["SandboxTokenMode", None] = None
    vcpus: Union[int, None] = None
    wait_seconds: Union[int, None] = Field(default=None, alias="waitSeconds")


class DeletionScheduled(_Model):
    """When a scheduled account deletion happens."""
    blockers: list[str]
    deletion_at: str = Field(alias="deletionAt")


class DepChange(_Model):
    """A package a lockfile adds (no `from`), removes (no `to`) or moves between versions."""
    from_: Union[str, None] = Field(default=None, alias="from")
    name: str
    to: Union[str, None] = None


class DependencyAlert(_Model):
    """One advisory that affects one package in one lockfile of a repository's default branch."""
    advisory: str
    aliases: list[str]
    closed_at: Union[str, None] = Field(default=None, alias="closedAt")
    cve: Union[str, None] = None
    dismissed_at: Union[str, None] = Field(default=None, alias="dismissedAt")
    dismissed_by: Union[str, None] = Field(default=None, alias="dismissedBy")
    dismissed_reason: Union[str, None] = Field(default=None, alias="dismissedReason")
    ecosystem: str
    fix_error: Union[str, None] = Field(default=None, alias="fixError")
    fix_pull: Union[int, None] = Field(default=None, alias="fixPull")
    fix_state: Union["DependencyFixState", None] = Field(default=None, alias="fixState")
    fix_wait_until: Union[str, None] = Field(default=None, alias="fixWaitUntil")
    fixed_version: Union[str, None] = Field(default=None, alias="fixedVersion")
    id: int
    malicious: bool
    opened_at: str = Field(alias="openedAt")
    package: str
    path: str
    published_at: Union[str, None] = Field(default=None, alias="publishedAt")
    repo: str
    score: Union[float, None] = None
    severity: Union[str, None] = None
    state: "AlertState"
    summary: str
    vector: Union[str, None] = None
    versions: list[str]


class DependencyAlertPage(_Model):
    items: list["DependencyAlert"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")
    not_scanned: list["UnscannedLockfile"] = Field(alias="notScanned")
    scan: "ScanStatus"


class DependencyFix(_Model):
    actionable: bool = False
    closed_by_person: bool = Field(alias="closedByPerson")
    ecosystem: str
    error: Union[str, None] = None
    malicious: bool
    package: str
    paths: list[str]
    pull: Union[int, None] = None
    serious: bool
    state: "DependencyFixState"
    wait_until: Union[str, None] = Field(default=None, alias="waitUntil")


class DependencyFixPage(_Model):
    enabled: bool
    items: list["DependencyFix"]


class DependencyPackage(_Model):
    """One package in one lockfile, with its problems."""
    counts: "SeverityCounts"
    ecosystem: str
    fixed_version: Union[str, None] = Field(default=None, alias="fixedVersion")
    malicious: bool
    package: str
    path: str
    problems: list["DependencyProblem"]
    versions: list[str]
    worst: Union[str, None] = None


class DependencyPackagePage(_Model):
    items: list["DependencyPackage"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")
    not_scanned: list["UnscannedLockfile"] = Field(alias="notScanned")
    scan: "ScanStatus"


class DependencyProblem(_Model):
    """One problem of a package: alerts that share a code (a GHSA and a RUSTSEC entry of one CVE) are one problem."""
    advisory: str
    alert_ids: list[int] = Field(alias="alertIds")
    aliases: list[str]
    closed_at: Union[str, None] = Field(default=None, alias="closedAt")
    cve: Union[str, None] = None
    dismissed_at: Union[str, None] = Field(default=None, alias="dismissedAt")
    dismissed_by: Union[str, None] = Field(default=None, alias="dismissedBy")
    dismissed_reason: Union[str, None] = Field(default=None, alias="dismissedReason")
    ecosystem: str
    fix_error: Union[str, None] = Field(default=None, alias="fixError")
    fix_pull: Union[int, None] = Field(default=None, alias="fixPull")
    fix_state: Union["DependencyFixState", None] = Field(default=None, alias="fixState")
    fix_wait_until: Union[str, None] = Field(default=None, alias="fixWaitUntil")
    fixed_version: Union[str, None] = Field(default=None, alias="fixedVersion")
    id: int
    malicious: bool
    opened_at: str = Field(alias="openedAt")
    package: str
    path: str
    published_at: Union[str, None] = Field(default=None, alias="publishedAt")
    repo: str
    score: Union[float, None] = None
    severity: Union[str, None] = None
    state: "AlertState"
    summary: str
    vector: Union[str, None] = None
    versions: list[str]


class DependencyRescanStatus(_Model):
    pending: bool


class DeployApproved(_Model):
    """`POST .../runs/{id}/jobs/{job}/approve`: who let the deploy go on, and when."""
    approved_by: str = Field(alias="approvedBy")
    at: str


class DeployRejected(_Model):
    """`POST .../runs/{id}/jobs/{job}/reject`: why the deploy stopped, and when."""
    at: str
    reason: str


class DiffHunk(_Model):
    header: str
    lines: list["DiffLine"]


class DiffLine(_Model):
    kind: "LineKind"
    new: Union[int, None] = None
    old: Union[int, None] = None
    reformat: bool
    spans: list[tuple[int, int]]
    text: str


class DiffTotals(_Model):
    added: int
    files: int
    removed: int


class DrydockHost(_Model):
    allowed_images: Union[list[str], None] = Field(default=None, alias="allowedImages")
    arch: Union[str, None] = None
    auto_upgrade: bool = Field(alias="autoUpgrade")
    ceilings: Union["HostFlags", None] = None
    ci_services: Union[bool, None] = Field(default=None, alias="ciServices")
    cleanup: Union["DrydockHostCleanup", None] = None
    cpus: Union[int, None] = None
    created_at: str = Field(alias="createdAt")
    created_by: str = Field(alias="createdBy")
    disk_gb: Union[int, None] = Field(default=None, alias="diskGb")
    drain_deadline: Union[str, None] = Field(default=None, alias="drainDeadline")
    egress: Union["EgressPolicy", None] = None
    egress_broken: Union[str, None] = Field(default=None, alias="egressBroken")
    enrolled: bool
    env_recipient: Union[str, None] = Field(default=None, alias="envRecipient")
    gvisor_platform: Union[str, None] = Field(default=None, alias="gvisorPlatform")
    gvisor_platform_reason: Union[str, None] = Field(default=None, alias="gvisorPlatformReason")
    id: str
    isolation: Union["HostIsolation", None] = None
    labels: list[str]
    last_seen_at: Union[str, None] = Field(default=None, alias="lastSeenAt")
    limits: list[str]
    max_sandboxes: Union[int, None] = Field(default=None, alias="maxSandboxes")
    memory_mb: Union[int, None] = Field(default=None, alias="memoryMb")
    name: str
    network: Union["EgressPolicy", None] = None
    online: bool
    overrides: "DrydockHostSettings"
    patches: Union["HostPatches", None] = None
    pool: bool
    preview: bool
    private_egress: bool = Field(alias="privateEgress")
    public_key: Union[str, None] = Field(default=None, alias="publicKey")
    reserved: "Capacity"
    running: int
    runsc_version: Union[str, None] = Field(default=None, alias="runscVersion")
    schedulable: bool
    token_hint: str = Field(alias="tokenHint")
    upgrade: Union[str, None] = None
    usage: Union["DrydockHostUsage", None] = None
    version: Union[str, None] = None


class DrydockHostCleanup(_Model):
    """The last cleanup Sailfork ran on a host, kept after it ends so a page or CLI that came back reads how it went."""
    categories: list["CleanCategory"]
    dry_run: bool = Field(alias="dryRun")
    error: Union[str, None] = None
    finished_at: Union[str, None] = Field(default=None, alias="finishedAt")
    report: list["CleanedCategory"]
    started_at: str = Field(alias="startedAt")
    started_by: str = Field(alias="startedBy")
    state: "CleanupState"


class DrydockHostSettings(_Model):
    """Overrides of a host's [`HostFlags`], each `None` following the flag. `PUT .../drydock/hosts/{id}/settings` sets
    all three at once, so a field left out clears its override.
    """
    cache_gb: Union[int, None] = Field(default=None, alias="cacheGb")
    max_sandboxes: Union[int, None] = Field(default=None, alias="maxSandboxes")
    warm: Union[int, None] = None


class DrydockHostUsage(_Model):
    """A host's [`HostUsage`] and when it was measured."""
    at: str
    cpu_permille: int = Field(alias="cpuPermille")
    disk_available_gb: Union[int, None] = Field(default=None, alias="diskAvailableGb")
    disk_total_gb: int = Field(alias="diskTotalGb")
    disk_used_gb: int = Field(alias="diskUsedGb")
    extra_pools: list[int] = Field(alias="extraPools")
    load_centi: int = Field(alias="loadCenti")
    memory_total_mb: int = Field(alias="memoryTotalMb")
    memory_used_mb: int = Field(alias="memoryUsedMb")
    pools: list[int]


class EnvAuthorization(_Model):
    """A grant, signed on a person's device, for Drydock hosts to decrypt a repository's env files for one caisson or one
    command until a time. The host checks the signature itself; this is what the server relays and lists.
    """
    body: str
    created_at: str = Field(alias="createdAt")
    expires_at: str = Field(alias="expiresAt")
    hosts: list[str]
    id: str
    issued_at: str = Field(alias="issuedAt")
    paths: list[str]
    revoked_at: Union[str, None] = Field(default=None, alias="revokedAt")
    scope: str
    sig: str
    signer: str
    signer_user: Union[str, None] = Field(default=None, alias="signerUser")
    target: str


class EnvAuthorizations(_Model):
    authorizations: list["EnvAuthorization"]
    revocations: list["EnvSigned"]


class EnvChain(_Model):
    admin: bool
    cloud: Union["EnvCloud", None] = None
    entries: list["EnvChainEntry"]
    owner_id: str = Field(alias="ownerId")
    pending_removals: list["EnvPendingRemoval"] = Field(alias="pendingRemovals")
    people: list["EnvPerson"]
    repos: list["EnvRepo"]
    requests: list["EnvDeviceRequest"]
    user_id: str = Field(alias="userId")


class EnvChainEntry(_Model):
    body: str
    created_at: str = Field(alias="createdAt")
    epoch: int
    sig: str


class EnvCloud(_Model):
    """The opt-in Sailfork cloud recipient (`DeviceKind::Cloud`) for a repository's env files."""
    age_recipient: Union[str, None] = Field(default=None, alias="ageRecipient")
    available: bool
    device_id: Union[str, None] = Field(default=None, alias="deviceId")
    granted: bool
    granted_device_id: Union[str, None] = Field(default=None, alias="grantedDeviceId")
    name: str
    pending: Union[str, None] = None
    pending_at: Union[str, None] = Field(default=None, alias="pendingAt")
    pending_by: Union[str, None] = Field(default=None, alias="pendingBy")
    sign_key: Union[str, None] = Field(default=None, alias="signKey")


class EnvDeviceRequest(_Model):
    """A device asking to join an owner's env device chain; an admin device approves it by signing a new entry."""
    age_recipient: str = Field(alias="ageRecipient")
    created_at: str = Field(alias="createdAt")
    head: Union[str, None] = None
    id: int
    name: str
    sign_key: str = Field(alias="signKey")
    user: Union[str, None] = None
    user_id: str = Field(alias="userId")


class EnvFile(_Model):
    """The current version of one env file. The manifest and its signature let a device check it without trusting the
    server; the ciphertext is age, readable only by the devices the chain grants.
    """
    ciphertext: Union[str, None] = None
    deleted: bool
    epoch: int
    keys: list[str]
    manifest: str
    path: str
    sig: str
    updated_at: str = Field(alias="updatedAt")
    updated_by: Union[str, None] = Field(default=None, alias="updatedBy")
    version: int


class EnvFileWrite(_Model):
    """A new version of one env file: its signed manifest and its age ciphertext (empty for a deletion)."""
    ciphertext: str
    manifest: str
    path: str
    sig: str


class EnvFiles(_Model):
    epoch: int
    files: list["EnvFile"]
    owner_id: str = Field(alias="ownerId")
    repo_id: str = Field(alias="repoId")


class EnvKeys(_Model):
    files: list["EnvKeysFile"]


class EnvKeysFile(_Model):
    """One live env file's key names; never a value."""
    author: Union[str, None] = None
    keys: list[str]
    path: str
    updated_at: str = Field(alias="updatedAt")
    version: int


class EnvLog(_Model):
    path: str
    versions: list["EnvLogEntry"]


class EnvLogEntry(_Model):
    author: Union[str, None] = None
    created_at: str = Field(alias="createdAt")
    deleted: bool
    epoch: int
    keys: list[str]
    message: Union[str, None] = None
    version: int


class EnvPendingRemoval(_Model):
    """Someone the chain head still encrypts to who has lost access: a granted user without write access to the repo,
    or (no `repo`) an admin device whose user is no longer an owner. An admin device's next chain entry removes them.
    """
    repo: Union[str, None] = None
    repo_name: Union[str, None] = Field(default=None, alias="repoName")
    user: Union[str, None] = None
    user_id: str = Field(alias="userId")


class EnvPerson(_Model):
    handle: str
    id: str


class EnvRekeyFile(_Model):
    """An [`EnvFileWrite`] of any of the owner's repositories, re-encrypted alongside a chain entry."""
    ciphertext: str
    manifest: str
    path: str
    repo: str
    sig: str


class EnvRepo(_Model):
    id: str
    slug: str


class EnvSigned(_Model):
    """A JSON body and a device's Ed25519 signature over its exact bytes (end-to-end encrypted env files)."""
    body: str
    sig: str


class ErrorLocation(_Model):
    """Where an error in a step's log points."""
    col: Union[int, None] = None
    file: str
    line: Union[int, None] = None
    message: str
    tool: str


class Event(_Model):
    """One thing that happened: a push, a review, a check finishing, a comment."""
    action: str
    actor: Union[str, None] = None
    agent: Union[str, None] = None
    agent_surface: Union["Surface", None] = Field(default=None, alias="agentSurface")
    at: str
    data: dict[str, Any]
    id: int
    mentions: list[str]
    number: Union[int, None] = None
    pull: bool
    repo: str
    type: str


class EventPage(_Model):
    cursor: str
    events: list["Event"]
    more: bool


class EventSubscription(_Model):
    """A saved event filter and where its readers stopped."""
    created: str
    cursor: str
    name: str
    number: Union[int, None] = None
    org: Union[str, None] = None
    pull: Union[bool, None] = None
    repo: Union[str, None] = None
    types: list[str]
    updated: str


class FailedStep(_Model):
    """One failed step (or a failed job with no failed step): its log's last lines and the error locations in it."""
    cause: str = ""
    command: Union[str, None] = None
    errors: list["ErrorLocation"]
    evidence: list[str] = []
    exit_code: Union[int, None] = Field(default=None, alias="exitCode")
    job: str
    job_name: str = Field(alias="jobName")
    next_action: str = Field(default="", alias="nextAction")
    possible_causes: list[str] = Field(default=[], alias="possibleCauses")
    step: Union[int, None] = None
    step_name: Union[str, None] = Field(default=None, alias="stepName")
    tail: list[str]


class FeedbackReceipt(_Model):
    """Receipt returned when authenticated product feedback is accepted."""
    handle: str
    sent: bool


class FileDiff(_Model):
    """What a diff entry says about a file beyond its lines; every field is null or false when it has nothing to say."""
    added: int
    binary: bool
    bom: Union["BomChange", None] = None
    deps: Union[list["DepChange"], None] = None
    encoding: Union["Encoding", None] = None
    eol: Union["Sides2", None] = None
    from_: Union[str, None] = Field(default=None, alias="from")
    generated: bool
    hunks: list["DiffHunk"]
    kind: Union["EntryKind", None] = None
    lfs: Union["LfsObject", None] = None
    mode: Union["Sides", None] = None
    no_newline: Union["SideSet", None] = Field(default=None, alias="noNewline")
    old_encoding: Union["Encoding", None] = Field(default=None, alias="oldEncoding")
    old_lfs: Union["LfsObject", None] = Field(default=None, alias="oldLfs")
    path: str
    pending: bool
    removed: int
    status: "FileStatus"
    submodule: Union["Sides", None] = None
    symlink: Union["Sides", None] = None
    truncated: bool
    vendored: bool


class FileHit(_Model):
    default_branch: Union[str, None] = Field(default=None, alias="defaultBranch")
    definitions: list["HitDefinition"]
    language: str
    match_count: int = Field(alias="matchCount")
    path: str
    ref: Union[str, None] = None
    repo: str
    snippets: list["CodeSnippet"]
    test: bool
    uses: list[int]


class FindingResolution(_Model):
    at: str
    by: str
    note: str
    outcome: Union["ThreadOutcome", None] = None
    self_resolved: bool = Field(alias="selfResolved")


class FirstPull(_Model):
    """How a pull mirror's first pull stands, for anyone who can read the repository. It holds nothing of the mirror's
    address, credentials or log: those stay behind the admin-only mirrors list.
    """
    newest_tag: Union[str, None] = Field(default=None, alias="newestTag")
    progress: Union["SyncProgress", None] = None
    state: "FirstPullState"


class FolderCount(_Model):
    files: int
    folder: str
    matches: int
    repo: str


class GithubInstallUrl(_Model):
    """Where to install the Sailfork GitHub App."""
    url: str


class GithubInstallation(_Model):
    """A GitHub account the app is installed on, reachable with the caller's own GitHub token."""
    account_login: str = Field(alias="accountLogin")
    account_type: str = Field(alias="accountType")
    id: int
    repository_selection: str = Field(alias="repositorySelection")
    suspended: bool


class GithubMark(_Model):
    """One copy on GitHub that a push mirror keeps, and whether it says there that it is a mirror."""
    applied: bool
    copy_: str = Field(alias="copy")
    error: Union[str, None] = None
    mirror_id: str = Field(alias="mirrorId")
    note: Union[str, None] = None
    on: bool


class GithubMarks(_Model):
    """The push mirrors to GitHub through the Sailfork GitHub App."""
    mirrors: list["GithubMark"]


class GithubPullSettings(_Model):
    """How pull requests sent to GitHub are written there, and whether every new one is sent on its own."""
    footer: bool
    send_all: bool = Field(default=False, alias="sendAll")
    send_mirror_id: Union[str, None] = Field(default=None, alias="sendMirrorId")
    send_to: Union[str, None] = Field(default=None, alias="sendTo")


class GithubPullStatus(_Model):
    """Where sending a pull request to GitHub stands. The address and the GitHub pull request's number go to anyone who
    can read the repository when the GitHub repository is public, and otherwise to people who can write.
    """
    configured: Union[bool, None] = None
    detail: Union[str, None] = None
    footer: Union[bool, None] = None
    footer_chosen: Union[bool, None] = Field(default=None, alias="footerChosen")
    number: Union[int, None] = None
    offer: bool
    reason: Union[str, None] = None
    repo: Union[str, None] = None
    state: Union["GithubPullState", None] = None
    status: "GithubPullLink"
    url: Union[str, None] = None


class GithubRepo(_Model):
    """A GitHub repository an installation can read."""
    clone_url: str = Field(alias="cloneUrl")
    default_branch: str = Field(alias="defaultBranch")
    description: Union[str, None] = None
    full_name: str = Field(alias="fullName")
    html_url: str = Field(alias="htmlUrl")
    id: int
    name: str
    owner: str
    private: bool


class GpgKey(_Model):
    """A GPG public key on the caller's account. It signs commits and tags; it does not sign in."""
    added: str
    emails: list["GpgKeyEmail"]
    expires_at: Union[str, None] = Field(default=None, alias="expiresAt")
    fingerprint: str
    id: str
    key_id: str = Field(alias="keyId")
    subkey_ids: list[str] = Field(alias="subkeyIds")
    title: str


class GpgKeyEmail(_Model):
    """An address in a GPG key's user IDs."""
    address: str
    verified: bool


class HandedOver(_Model):
    """What was passed and the record of it."""
    ask: Union[str, None] = None
    handed_to: "HandedTo" = Field(alias="handedTo")
    held: Union[str, None] = None
    kind: "HandoffKind"
    number: Union[int, None] = None
    repo: Union[str, None] = None


class HandedTo(_Model):
    """Who something was passed to, by whom, when and with what note. A held change records it on the held row for every
    person who may decide it to see; a question shows it to the person it was passed to.
    """
    at: str
    by: "HeldPerson"
    note: Union[str, None] = None
    to: "HeldPerson"


class Held(_Model):
    """The 202 body of a write a person must approve first."""
    held: str
    kind: str
    message: str
    summary: str
    url: str


class HeldCaisson(_Model):
    """A caisson write waiting for a person with push access."""
    address: Union[str, None] = None
    approval_url: str = Field(alias="approvalUrl")
    held_id: Union[str, None] = Field(default=None, alias="heldId")
    id: str
    org: str
    repo: str


class HeldDecided(_Model):
    approved: bool
    id: str


class HeldDetail(_Model):
    """An `ask` step: who the held write is from and what it changes; `diff` is null for a region-limited file."""
    by: str
    diff: Union[str, None] = None
    truncated: bool
    verb: "HeldVerb"


class HeldListing(_Model):
    caissons: list["HeldCaisson"]
    decided: list["HeldRequest"]
    pending: list["HeldRequest"]


class HeldPerson(_Model):
    """A person named on a held request."""
    avatar_url: Union[str, None] = Field(default=None, alias="avatarUrl")
    handle: str
    name: str


class HeldPreview(_Model):
    """What approving a held sandbox preview lets the agent publish."""
    audience: "PreviewAudience"
    minutes: int
    port: int
    sandbox: str
    sandbox_expires_at: Union[str, None] = Field(default=None, alias="sandboxExpiresAt")


class HeldRequest(_Model):
    """An agent request held for a person, pending or decided."""
    actor: str
    agent_last_seen_at: Union[str, None] = Field(default=None, alias="agentLastSeenAt")
    approval_url: Union[str, None] = Field(default=None, alias="approvalUrl")
    approved: Union[bool, None] = None
    branch: Union[str, None] = None
    caisson_id: Union[str, None] = Field(default=None, alias="caissonId")
    client: Union[str, None] = None
    created_at: str = Field(alias="createdAt")
    decided_at: Union[str, None] = Field(default=None, alias="decidedAt")
    decided_by: Union[str, None] = Field(default=None, alias="decidedBy")
    decider: Union["HeldPerson", None] = None
    decider_count: int = Field(alias="deciderCount")
    deciders: list["HeldPerson"]
    handed_to: Union["HandedTo", None] = Field(default=None, alias="handedTo")
    head: Union[str, None] = None
    id: str
    kind: "HeldRequestKind"
    number: Union[int, None] = None
    org: str
    outcome: Union[str, None] = None
    path: Union[str, None] = None
    preview: Union["HeldPreview", None] = None
    repo: Union[str, None] = None
    summary: str
    token: Union[str, None] = None
    used_at: Union[str, None] = Field(default=None, alias="usedAt")


class Hidden(_Model):
    at: str
    by: str
    reason: "HideReason"


class HitDefinition(_Model):
    container: Union[str, None] = None
    end_line: int = Field(alias="endLine")
    kind: str
    line: int
    name: str
    text: str


class HostFlags(_Model):
    """What a daemon was started with: the ceilings of the overrides Sailfork sets (`--cache-gb`, `--warm`,
    `--max-sandboxes`). The daemon applies the smaller of an override and its ceiling.
    """
    cache_gb: int = Field(alias="cacheGb")
    max_sandboxes: int = Field(alias="maxSandboxes")
    warm: int


class HostPatches(_Model):
    """What a host runs of its kernel, Docker, containerd and gVisor against what its package sources and gVisor's release
    bucket offer, as its daemon last checked.
    """
    checked_at: str = Field(alias="checkedAt")
    components: list["PatchComponent"]
    reboot_pending: Union[bool, None] = Field(default=None, alias="rebootPending")
    run: Union["PatchRun", None] = None
    stale: bool


class Inbox(_Model):
    counts: "InboxCounts"
    items: list["InboxItem"]
    unread: int
    workspaces: list["WorkspaceUnread"]


class InboxCode(_Model):
    """Lines a comment was written about, as they read then."""
    line: int
    path: str
    text: str


class InboxCounts(_Model):
    following: int
    for_you: int = Field(alias="forYou")


class InboxItem(_Model):
    """One inbox entry: a notification, or the agent updates of one issue from one agent folded into the latest."""
    actor: Union[str, None] = None
    agent: Union[str, None] = None
    at: str
    body: str
    code: Union["InboxCode", None] = None
    done: bool
    holder_session: Union[str, None] = Field(default=None, alias="holderSession")
    id: str
    ids: list[str]
    kind: str
    link: str
    muted: bool
    read: bool
    state: str
    tab: str
    title: str
    via: Union["InboxVia", None] = None
    workspace: str


class InboxVia(_Model):
    """A team a mention came through."""
    name: str
    team: str


class InsightBefore(_Model):
    """The same numbers for the period of the same length right before."""
    added: int
    clean: int
    deploys: int
    failed_runs: int = Field(alias="failedRuns")
    filed: int
    landed: int
    machine_seconds: Union[int, None] = Field(default=None, alias="machineSeconds")
    merged: int
    removed: int
    repairs: int
    runs: int
    since: str
    stages: "InsightStages"
    time_to_land: Union[int, None] = Field(default=None, alias="timeToLand")


class InsightCode(_Model):
    """Where the changes met. Only people with write access who can read every folder see it."""
    conflicts: list["InsightConflict"]
    files: list["InsightFile"]


class InsightConflict(_Model):
    """Two open branches that do not merge with each other."""
    branches: list[str]
    paths: list[str]
    pulls: list[Union[int, None]]


class InsightEffort(_Model):
    """What the work took. Only people with write access see it."""
    calls: int
    check_seconds: int = Field(alias="checkSeconds")
    dropped_seconds: int = Field(alias="droppedSeconds")
    failed_calls: int = Field(alias="failedCalls")
    machine_seconds: int = Field(alias="machineSeconds")
    stumbles: list["InsightTool"]
    worktrees: int
    worktrees_stopped: int = Field(alias="worktreesStopped")


class InsightFile(_Model):
    """A file many changes meet in."""
    open: int
    owned: Union[bool, None] = None
    path: str
    worktrees: int


class InsightFlaky(_Model):
    """A test that both passed and failed on the same commit."""
    name: str
    times: int


class InsightFlow(_Model):
    """Work as it moved through the period."""
    added: int
    deploys: int
    dropped: int
    filed: int
    landed: int
    moving: int
    removed: int
    slices: list["InsightSlice"]
    slowest_tenth: Union[int, None] = Field(default=None, alias="slowestTenth")
    stages: "InsightStages"
    time_to_land: Union[int, None] = Field(default=None, alias="timeToLand")
    waiting: int


class InsightHeld(_Model):
    """Whether the work held."""
    clean: int
    failed_runs: int = Field(alias="failedRuns")
    findings: Union[int, None] = None
    findings_settled: Union[int, None] = Field(default=None, alias="findingsSettled")
    flaky: list["InsightFlaky"]
    merged: int
    reopened: int
    repairs: int
    reverted: int
    risky: list["InsightRisk"]
    runs: int


class InsightOutcome(_Model):
    """One piece of work: an issue with the pull requests that closed it, or a pull request that closes no issue."""
    agent: Union[str, None] = None
    by: Union[str, None] = None
    ended_at: Union[str, None] = Field(default=None, alias="endedAt")
    failed_runs: int = Field(alias="failedRuns")
    issue: Union[int, None] = None
    live_at: Union[str, None] = Field(default=None, alias="liveAt")
    machine_seconds: Union[int, None] = Field(default=None, alias="machineSeconds")
    opened_at: str = Field(alias="openedAt")
    pulls: list[int]
    reopened: bool
    repairs: list[int]
    result: "InsightResult"
    review_at: Union[str, None] = Field(default=None, alias="reviewAt")
    started_at: Union[str, None] = Field(default=None, alias="startedAt")
    title: str
    tries: int
    waits_for: Union[str, None] = Field(default=None, alias="waitsFor")


class InsightRisk(_Model):
    """A merged pull request whose recorded risk was high."""
    pull: int
    score: int
    title: Union[str, None] = None


class InsightSlice(_Model):
    """One slice of the period."""
    added: int
    at: str
    check_seconds: Union[int, None] = Field(default=None, alias="checkSeconds")
    deploys: int
    failed_runs: int = Field(alias="failedRuns")
    filed: int
    landed: int
    machine_seconds: Union[int, None] = Field(default=None, alias="machineSeconds")
    removed: int
    repairs: int
    runs: int
    time_to_land: Union[int, None] = Field(default=None, alias="timeToLand")


class InsightStages(_Model):
    """How long landed work spent in each stage: the median, in seconds. `null` when nothing that landed has the stage."""
    building: Union[int, None] = None
    queued: Union[int, None] = None
    release: Union[int, None] = None
    review: Union[int, None] = None


class InsightTool(_Model):
    """A tool agents called."""
    calls: int
    failed: int
    tool: str


class InsightWait(_Model):
    """Something that goes on only after a person acts."""
    issue: Union[int, None] = None
    kind: "InsightWaitKind"
    pull: Union[int, None] = None
    since: Union[str, None] = None
    text: str
    worktree: Union[str, None] = None


class InsightWorker(_Model):
    """Someone who landed work."""
    agent: Union[str, None] = None
    by: str
    clean: int
    landed: int
    machine_seconds: Union[int, None] = Field(default=None, alias="machineSeconds")
    merged: int
    repaired: int
    slices: list[int]
    time_to_land: Union[int, None] = Field(default=None, alias="timeToLand")


class Issue(_Model):
    acceptance: Union["IssueAcceptance", None] = None
    assignee: Union[str, None] = None
    assignees: list[str]
    at: str
    author: str
    blocked_by: list[int] = Field(alias="blockedBy")
    body: str
    charter: Union[str, None] = None
    claim: Union["Claim", None] = None
    close_reason: Union["CloseReason", None] = Field(default=None, alias="closeReason")
    closed_at: Union[str, None] = Field(default=None, alias="closedAt")
    comments: list["IssueComment"]
    context: Union["IssueContext", None] = None
    delegate: Union["Delegate", None] = None
    delegate_request: Union["DelegateRequest", None] = Field(default=None, alias="delegateRequest")
    due: Union[str, None] = None
    duplicate_of: Union[int, None] = Field(default=None, alias="duplicateOf")
    estimate: Union["IssueEstimate", None] = None
    events: list["IssueEvent"]
    labels: list[str]
    locked: bool
    milestone: Union[str, None] = None
    needs_input: bool = Field(alias="needsInput")
    number: int
    on_github: Union[str, None] = Field(default=None, alias="onGithub")
    owner: Union[str, None] = None
    owner_agent: bool = Field(alias="ownerAgent")
    parent: Union[int, None] = None
    priority: "IssuePriority"
    pull: Union[int, None] = None
    reactions: list["Reaction"]
    snoozed_until: Union[str, None] = Field(default=None, alias="snoozedUntil")
    stage: "IssueStage"
    state: "IssueState"
    status: "IssueStatus"
    subscribers: list[str]
    title: str
    triaged_by: Union[str, None] = Field(default=None, alias="triagedBy")
    updated_at: str = Field(alias="updatedAt")
    upstream: Union["ItemUpstream", None] = None


class IssueAcceptance(_Model):
    changed_at: str = Field(alias="changedAt")
    changed_by: str = Field(alias="changedBy")
    expires_at: str = Field(alias="expiresAt")
    requested_at: str = Field(alias="requestedAt")
    requested_by: str = Field(alias="requestedBy")
    revision: int
    state: "AcceptanceState"
    team: str
    team_id: str = Field(alias="teamId")


class IssueAsk(_Model):
    """A question for a person, answered in place."""
    agent: Union[str, None] = None
    answer: Union["IssueAskAnswer", None] = None
    at: str
    by: str
    id: str
    kind: "AskKind"
    options: list["IssueAskOption"]
    other: bool
    recommended: Union[str, None] = None
    text: str


class IssueAskAnswer(_Model):
    agent: Union[str, None] = None
    at: str
    by: str
    choices: list[str]
    text: str


class IssueAskOption(_Model):
    description: Union[str, None] = None
    label: str


class IssueComment(_Model):
    agent: bool
    at: str
    author: str
    body: str
    charter: Union[str, None] = None
    edited: Union[str, None] = None
    hidden: Union["Hidden", None] = None
    id: Union[str, None] = None
    in_person: bool = Field(alias="inPerson")
    kind: "CommentKind"
    outside: bool = False
    proof: Union["CommentProof", None] = None
    reactions: list["Reaction"]
    via: Union[str, None] = None
    via_surface: Union["Surface", None] = Field(default=None, alias="viaSurface")


class IssueContext(_Model):
    """Where the work stands, for whoever picks the issue up next."""
    agent: Union[str, None] = None
    asks: list["IssueAsk"]
    at: str
    branch: Union[str, None] = None
    by: str
    decisions: list[str]
    entries: list["ContextEntry"]
    files: list[str]
    next: list[str]
    questions: list[str]
    session: Union[str, None] = None
    state: str
    tried: list[str]
    verified: list[str]
    visibility: "ContextVisibility"


class IssueDetail(_Model):
    """An issue with its relations."""
    acceptance: Union["IssueAcceptance", None] = None
    acceptance_supported: bool = Field(default=False, alias="acceptanceSupported")
    assignee: Union[str, None] = None
    assignees: list[str]
    at: str
    author: str
    blocked_by: list[int] = Field(alias="blockedBy")
    blocking: list[int]
    body: str
    caisson: Union["PullCaisson", None] = None
    charter: Union[str, None] = None
    claim: Union["Claim", None] = None
    close_reason: Union["CloseReason", None] = Field(default=None, alias="closeReason")
    closed_at: Union[str, None] = Field(default=None, alias="closedAt")
    comments: list["IssueComment"]
    context: Union["IssueContext", None] = None
    delegate: Union["Delegate", None] = None
    delegate_request: Union["DelegateRequest", None] = Field(default=None, alias="delegateRequest")
    due: Union[str, None] = None
    duplicate_of: Union[int, None] = Field(default=None, alias="duplicateOf")
    estimate: Union["IssueEstimate", None] = None
    events: list["IssueEvent"]
    handoff: Union["IssueHandoff", None] = None
    labels: list[str]
    locked: bool
    milestone: Union[str, None] = None
    needs_input: bool = Field(alias="needsInput")
    number: int
    on_github: Union[str, None] = Field(default=None, alias="onGithub")
    owner: Union[str, None] = None
    owner_agent: bool = Field(alias="ownerAgent")
    parent: Union[int, None] = None
    priority: "IssuePriority"
    pull: Union[int, None] = None
    pull_summary: Union["IssuePullSummary", None] = Field(default=None, alias="pullSummary")
    pulls: list[int] = []
    reactions: list["Reaction"]
    restricted: bool = False
    rollup: Union["Rollup", None] = None
    snoozed_until: Union[str, None] = Field(default=None, alias="snoozedUntil")
    stage: "IssueStage"
    state: "IssueState"
    status: "IssueStatus"
    sub_issues: list["SubIssue"] = Field(alias="subIssues")
    subscribers: list[str]
    title: str
    transfer_status: Union["TransferStatus", None] = Field(default=None, alias="transferStatus")
    triaged_by: Union[str, None] = Field(default=None, alias="triagedBy")
    updated_at: str = Field(alias="updatedAt")
    upstream: Union["ItemUpstream", None] = None


class IssueEvent(_Model):
    """One change to an issue, newest last."""
    actor: str
    agent: Union[str, None] = None
    at: str
    field: str
    from_: Union[str, None] = Field(default=None, alias="from")
    in_person: bool = Field(default=False, alias="inPerson")
    to: Union[str, None] = None


class IssueHandoff(_Model):
    """A worktree the worker releasing an issue left for the next one (`issue release --handoff`), with its uncommitted
    edits; the next claim of the issue receives it.
    """
    agent: Union[str, None] = None
    at: str
    branch: str
    by: str
    caisson: str
    caisson_address: Union[str, None] = Field(default=None, alias="caissonAddress")
    note: Union[str, None] = None
    state: str
    taken_agent: Union[str, None] = Field(default=None, alias="takenAgent")
    taken_at: Union[str, None] = Field(default=None, alias="takenAt")
    taken_by: Union[str, None] = Field(default=None, alias="takenBy")
    uncommitted: int


class IssueListItem(_Model):
    """One issue row in `issues.list`, with optional `transferStatus` when `include=transferStatus` is requested."""
    acceptance: Union["IssueAcceptance", None] = None
    assignee: Union[str, None] = None
    assignees: list[str]
    at: str
    author: str
    blocked_by: list[int] = Field(alias="blockedBy")
    body: str
    charter: Union[str, None] = None
    claim: Union["Claim", None] = None
    close_reason: Union["CloseReason", None] = Field(default=None, alias="closeReason")
    closed_at: Union[str, None] = Field(default=None, alias="closedAt")
    comments: list["IssueComment"]
    context: Union["IssueContext", None] = None
    delegate: Union["Delegate", None] = None
    delegate_request: Union["DelegateRequest", None] = Field(default=None, alias="delegateRequest")
    due: Union[str, None] = None
    duplicate_of: Union[int, None] = Field(default=None, alias="duplicateOf")
    estimate: Union["IssueEstimate", None] = None
    events: list["IssueEvent"]
    labels: list[str]
    locked: bool
    milestone: Union[str, None] = None
    needs_input: bool = Field(alias="needsInput")
    number: int
    on_github: Union[str, None] = Field(default=None, alias="onGithub")
    owner: Union[str, None] = None
    owner_agent: bool = Field(alias="ownerAgent")
    parent: Union[int, None] = None
    priority: "IssuePriority"
    pull: Union[int, None] = None
    reactions: list["Reaction"]
    snoozed_until: Union[str, None] = Field(default=None, alias="snoozedUntil")
    stage: "IssueStage"
    state: "IssueState"
    status: "IssueStatus"
    subscribers: list[str]
    title: str
    transfer_status: Union["TransferStatus", None] = Field(default=None, alias="transferStatus")
    triaged_by: Union[str, None] = Field(default=None, alias="triagedBy")
    updated_at: str = Field(alias="updatedAt")
    upstream: Union["ItemUpstream", None] = None


class IssuePage(_Model):
    items: list["IssueListItem"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")


class IssuePullSummary(_Model):
    """Concise summary of a pull request linked to an issue."""
    auto_merge: Union["AutoMerge", None] = Field(default=None, alias="autoMerge")
    checks: "Checks"
    number: int
    review: "Review"
    state: "PullState"


class IssueShipped(_Model):
    """What shipping an issue's worktree did: commit, open or reuse its pull request, optionally arm auto-merge, and
    release the caller's lease on the issue.
    """
    auto_merge: Union["AutoMerge", None] = Field(default=None, alias="autoMerge")
    auto_merge_error: Union[str, None] = Field(default=None, alias="autoMergeError")
    auto_merge_held: Union[str, None] = Field(default=None, alias="autoMergeHeld")
    branch: str
    caisson: str
    commit: Union[str, None] = None
    compared: int
    conflicts: list["PairConflict"]
    format_note: Union[str, None] = Field(default=None, alias="formatNote")
    formatted: list[str]
    issue: int
    merged: bool
    not_compared: int = Field(alias="notCompared")
    pull: "Pull"
    release_error: Union[str, None] = Field(default=None, alias="releaseError")
    released: bool
    repo: str
    reused: bool


class IssueStartRun(_Model):
    """Cloud run options to start immediately on a newly created issue."""
    agent: Union["RunAgent", None] = None
    instructions: Union[str, None] = None
    minutes: Union[int, None] = None
    model: Union[str, None] = None


class IssueStarted(_Model):
    """What starting work on an issue left behind."""
    blocker_warnings: list[str] = Field(default=[], alias="blockerWarnings")
    branch: str
    branch_warning: Union[str, None] = Field(default=None, alias="branchWarning")
    caisson: "Caisson"
    issue: "Issue"
    overlaps: list["Overlap"]
    reused: bool
    scope_source: Union[str, None] = Field(default=None, alias="scopeSource")


class ItemUpstream(_Model):
    """Where an issue or pull request is on GitHub."""
    number: int
    url: str


class JobSandbox(_Model):
    """A sandbox opened from a job's kept files."""
    org: str
    sandbox: str
    state: str


class KeptStep(_Model):
    """The failed step of a job whose files were kept: what it ran, where and with what environment, so a command in the
    restored files starts from the same place without reading a log. Values with an expression are in `env` only when
    they resolve from the run's own facts; a secret's value is never here.
    """
    env: dict[str, str]
    env_unresolved: list[str] = Field(alias="envUnresolved")
    name: str
    position: int
    run: Union[str, None] = None
    secrets: list[str]
    shell: Union[str, None] = None
    uses: Union[str, None] = None
    working_directory: str = Field(alias="workingDirectory")


class KeyProof(_Model):
    """What to sign to prove a key is the caller's."""
    command: str
    message: str
    namespace: str


class Label(_Model):
    """A label's record."""
    created_at: str = Field(alias="createdAt")
    description: str
    name: str
    updated_at: str = Field(alias="updatedAt")


class LabelItem(_Model):
    """A label with how many open and closed issues carry it. A name only issues use has an empty description."""
    closed: int
    description: str
    name: str
    open: int


class LabelList(_Model):
    items: list["LabelItem"]


class LeaseConflict(_Model):
    """A symbol that another live caisson or an open pull request leases or changes."""
    branch: Union[str, None] = None
    caisson: Union[str, None] = None
    caisson_address: Union[str, None] = Field(default=None, alias="caissonAddress")
    kind: "LeaseKind"
    pull: Union[int, None] = None
    symbol: str


class Ledger(_Model):
    """The operations, hand edits, checks and intent behind a commit or a pull request."""
    checks: list["LedgerCheck"]
    commits: list[str]
    contract: list["ContractBreak"]
    contract_checked: bool = Field(alias="contractChecked")
    contract_truncated: bool = Field(alias="contractTruncated")
    intent: "LedgerIntent"
    omitted: list[str]
    operations: list["LedgerOperation"]
    proof: "LedgerProof"
    residue: list["LedgerResidue"]
    uninferred: int


class LedgerCheck(_Model):
    """A command a caisson ran on exactly the code a commit holds."""
    at: str
    command: str
    commit: str
    duration_ms: Union[int, None] = Field(default=None, alias="durationMs")
    exit_code: Union[int, None] = Field(default=None, alias="exitCode")
    timed_out: bool = Field(alias="timedOut")


class LedgerIntent(_Model):
    """What a change says it is for, from the caissons that made its commits."""
    caissons: list[str]
    issues: list[int]


class LedgerOperation(_Model):
    """A typed edit a caisson made: an LSP rename or an ast-grep rewrite."""
    commit: str
    files: list[str]
    inferred: bool
    kind: str
    spec: Any = None
    summary: str
    verified: bool


class LedgerProof(_Model):
    """Whether a ledger is a verified rename, and why it is or is not. A rename counts as verified when the server saw
    each edit replace one name with the new one; the check runs in the author's own sandbox, so this tells a reviewer
    what the evidence is, not that nobody could have forged it.
    """
    reasons: list[str]
    state: "ProofState"


class LedgerResidue(_Model):
    """The changes to one file that no operation explains."""
    diffs: list[str]
    path: str
    whole: bool


class LfsObject(_Model):
    """The object a Git LFS pointer names. `stored` is set by the server, which knows whether the object was uploaded;
    null where that is unknown.
    """
    oid: str
    size: int
    stored: Union[bool, None] = None


class LineRange(_Model):
    """A run of lines, both ends included."""
    end: int
    start: int


class LiveActivityToken(_Model):
    """A registered Live Activity token."""
    expires_at: Union[str, None] = Field(default=None, alias="expiresAt")
    kind: "LiveActivityTokenKind"
    subject: Union[str, None] = None


class Look(_Model):
    """One read or search of the repository made outside the caisson."""
    kind: "LookKind"
    note: Union[str, None] = None
    target: str
    version: Union[str, None] = None


class MeAgent(_Model):
    """The caller's agent and the limits of its credential."""
    branches: list[str]
    expires: str
    id: str
    issue: Union[str, None] = None
    name: str
    parent: Union[str, None] = None
    paths: Union[list[str], None] = None
    repos: list[str]


class MeUpdated(_Model):
    """The account after a profile change."""
    avatar_url: Union[str, None] = Field(default=None, alias="avatarUrl")
    email: str
    handle: str
    id: str
    name: str


class MeView(_Model):
    """The signed-in account with the addresses its clone URLs use."""
    admin: bool
    agent: Union["MeAgent", None] = None
    avatar_url: Union[str, None] = Field(default=None, alias="avatarUrl")
    commit_email: str = Field(alias="commitEmail")
    commit_emails: list[str] = Field(alias="commitEmails")
    current_token: Union["Token", None] = Field(default=None, alias="currentToken")
    email: str
    git_base: str = Field(alias="gitBase")
    handle: str
    id: str
    name: str
    onboarded_at: Union[str, None] = Field(default=None, alias="onboardedAt")
    safety_operator: bool = Field(alias="safetyOperator")
    ssh_base: Union[str, None] = Field(default=None, alias="sshBase")
    terms_stale: bool = Field(alias="termsStale")
    vigilant_commits: bool = Field(alias="vigilantCommits")


class MergeAttention(_Model):
    """Recent merges with their attention records."""
    rows: list["AttentionRow"]


class MergeGateItem(_Model):
    """One structured merge-gate verdict computed on the server for a pull request."""
    detail: str
    id: str
    info: bool
    label: str
    quiet: bool
    state: "MergeGateState"


class Mergeable(_Model):
    """Whether the head merges into the base as the branches stand: `clean`, `conflict` (with the files that do not
    merge in `conflicts`) or `unknown` (merged, closed, a branch gone, or the check failed).
    """
    conflicts: list[str]
    state: str


class Milestone(_Model):
    """A milestone's record."""
    closed_at: Union[str, None] = Field(default=None, alias="closedAt")
    created_at: str = Field(alias="createdAt")
    delegate: Union["Delegate", None] = None
    description: str
    due: Union[str, None] = None
    handoff: Union["MilestoneHandoff", None] = None
    owner: Union[str, None] = None
    state: "MilestoneState"
    title: str
    updated_at: str = Field(alias="updatedAt")


class MilestoneBoard(_Model):
    """A milestone run with its issues."""
    issues: list["MilestoneIssue"]
    more: int
    run: "MilestoneRun"


class MilestoneCounts(_Model):
    """How many issues of a milestone run stand where. Each issue counts in one of these, but `needsYou` counts some of
    `active` again.
    """
    active: int
    blocked: int
    closed: int
    done: int
    failed: int
    needs_you: int = Field(alias="needsYou")
    ready: int
    skipped: int
    stopped: int


class MilestoneHandoff(_Model):
    """A handoff note left when the previous holder released a milestone."""
    agent: Union[str, None] = None
    at: str
    by: str
    note: str


class MilestoneIssue(_Model):
    """An issue on the board of a milestone run."""
    issue: int
    onto: Union[int, None] = None
    run: Union["MilestoneIssueRun", None] = None
    skip: Union["MilestoneSkip", None] = None
    state: "MilestoneIssueState"
    title: Union[str, None] = None
    waits_for: list[int] = Field(alias="waitsFor")
    why: Union[str, None] = None


class MilestoneIssueRun(_Model):
    """The run on an issue of a milestone run, in short: `runs.get` has the rest."""
    ask: Union[str, None] = None
    doing: Union[str, None] = None
    ended_at: Union[str, None] = Field(default=None, alias="endedAt")
    id: str
    note: Union[str, None] = None
    pull: Union[int, None] = None
    resumes_at: Union[str, None] = Field(default=None, alias="resumesAt")
    started_at: Union[str, None] = Field(default=None, alias="startedAt")
    state: "CloudRunState"
    waiting_for: Union["CloudRunWait", None] = Field(default=None, alias="waitingFor")


class MilestoneItem(_Model):
    """A milestone with how many open and closed issues are in it. A title only issues use has no `id` and counts as open."""
    closed: int
    closed_at: Union[str, None] = Field(default=None, alias="closedAt")
    delegate: Union["Delegate", None] = None
    description: str
    due: Union[str, None] = None
    handoff: Union["MilestoneHandoff", None] = None
    id: Union[str, None] = None
    in_progress: int = Field(alias="inProgress")
    name: str
    open: int
    owner: Union[str, None] = None
    state: "MilestoneState"


class MilestoneList(_Model):
    items: list["MilestoneItem"]


class MilestoneRun(_Model):
    """Cloud runs on the issues of one milestone, a few at once, until none is left to start."""
    agent: "RunAgent"
    at_once: int = Field(alias="atOnce")
    counts: "MilestoneCounts"
    created_at: str = Field(alias="createdAt")
    ended_at: Union[str, None] = Field(default=None, alias="endedAt")
    id: str
    instructions: Union[str, None] = None
    milestone: str
    minutes: int
    model: Union[str, None] = None
    note: Union[str, None] = None
    paused_for: Union["MilestonePause", None] = Field(default=None, alias="pausedFor")
    repo: str
    resumes_at: Union[str, None] = Field(default=None, alias="resumesAt")
    state: "MilestoneRunState"
    url: str


class MilestoneRunPage(_Model):
    """A page of milestone runs, newest first."""
    items: list["MilestoneRun"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")


class Mute(_Model):
    """An organization or repository you muted."""
    created_at: str = Field(alias="createdAt")
    kind: str
    target: str
    until: Union[str, None] = None


class MuteList(_Model):
    mutes: list["Mute"]


class MyCaisson(_Model):
    """One of the caller's caissons with the owner its other routes go under."""
    address: Union[str, None] = None
    ask: Union["CaissonAsk", None] = None
    base: "CaissonBase"
    branch: str
    can_write: bool = Field(alias="canWrite")
    forked_from: Union[str, None] = Field(default=None, alias="forkedFrom")
    id: str
    last_step: Union["MyCaissonStep", None] = Field(default=None, alias="lastStep")
    opened_at: str = Field(alias="openedAt")
    opened_by: "Opener" = Field(alias="openedBy")
    owner: str
    pull: Union["CaissonPull", None] = None
    refused: Union["CaissonRefused", None] = None
    repo: str
    scope: list[str]
    state: "CaissonState"
    stopped: Union[str, None] = None
    title: str
    updated_at: str = Field(alias="updatedAt")


class MyCaissonCounts(_Model):
    """How many of the caller's caissons are live, by state."""
    editing: int
    review: int
    waiting: int


class MyCaissonPage(_Model):
    """A page of the caller's caissons."""
    counts: "MyCaissonCounts"
    items: list["MyCaisson"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")


class MyCaissonStep(_Model):
    """The latest thing a caisson did, for an activity line."""
    at: str
    kind: str
    note: Union[str, None] = None
    target: str


class MyIssue(_Model):
    number: int
    repo: str
    state: "IssueState"
    status: "IssueStatus"
    title: str
    url: str


class MyIssuePage(_Model):
    """A page of the caller's issues across repositories."""
    items: list["MyIssuePageItem"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")


class MyIssuePageItem(_Model):
    """An issue of one of the caller's repositories lists, with where it lives."""
    issue: "Issue"
    owner: str
    repo: str


class MyIssues(_Model):
    items: list["MyIssue"]


class MyPull(_Model):
    """A pull request of one of the caller's repositories lists, with where it lives."""
    agent: bool
    agent_client: Union[str, None] = Field(default=None, alias="agentClient")
    agent_surface: Union["Surface", None] = Field(default=None, alias="agentSurface")
    at: str
    author: str
    base: str
    body: list[str]
    body_text: Union[str, None] = Field(default=None, alias="bodyText")
    branch: str
    charter: Union[str, None] = None
    checks: "Checks"
    closes: list[int]
    head: Union[str, None] = None
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    locked: bool
    merge: Union["PullMerge", None] = None
    number: int
    owner: str
    parent: Union[int, None] = None
    repo: str
    review: "Review"
    reviewer: Union[str, None] = None
    state: "PullState"
    title: str
    upstream: Union["ItemUpstream", None] = None
    url: Union[str, None] = None


class MyPullPage(_Model):
    """A page of the caller's pull requests across repositories."""
    items: list["MyPull"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")


class MyRun(_Model):
    """One run with where it lives and what it needs a progress strip to draw."""
    actor: str
    actor_handle: str = Field(alias="actorHandle")
    agent: bool
    conclusion: Union["MyRunState", None] = None
    failed_step: Union["MyRunFailedStep", None] = Field(default=None, alias="failedStep")
    finished_at: Union[str, None] = Field(default=None, alias="finishedAt")
    gate: Union["MyRunGate", None] = None
    id: int
    owner: str
    progress: "MyRunProgress"
    repo: str
    started_at: str = Field(alias="startedAt")
    state: "MyRunState"
    trigger: "MyRunTrigger"
    url: str
    uuid: str
    workflow: str


class MyRunCount(_Model):
    """How far a run's jobs or steps have got."""
    done: int
    failed: int
    running: int
    total: int


class MyRunCounts(_Model):
    """How many of the caller's runs are not finished, across every repository they can read; unaffected by `state`,
    `repo` and `cursor`.
    """
    queued: int
    running: int
    waiting: int


class MyRunFailedStep(_Model):
    """The first job and step that failed, in job and step order."""
    job: str
    step: Union[str, None] = None


class MyRunGate(_Model):
    """The first job waiting for an approval."""
    job: str
    reason: Union[str, None] = None


class MyRunPage(_Model):
    """A page of the caller's runs."""
    counts: "MyRunCounts"
    items: list["MyRun"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")


class MyRunProgress(_Model):
    jobs: "MyRunCount"
    steps: "MyRunCount"


class MyRunTrigger(_Model):
    branch: str
    kind: "MyRunTriggerKind"
    pull: Union[int, None] = None
    sha: str
    subject: str


class NameDefinition(_Model):
    """A definition of the name a search asked for."""
    container: Union[str, None] = None
    end_line: int = Field(alias="endLine")
    kind: str
    line: int
    name: str
    path: str
    repo: str
    text: str


class NeedsAsk(_Model):
    """One unanswered agent question on an issue assigned to the caller."""
    ask: "IssueAsk"
    handed_to: Union["HandedTo", None] = Field(default=None, alias="handedTo")
    key: str
    later_until: Union[str, None] = Field(default=None, alias="laterUntil")
    number: int
    owner: str
    repo: str
    title: str
    url: str


class NeedsHeld(_Model):
    """One held change the caller may decide."""
    agent: "NeedsHeldAgent"
    branch: Union[str, None] = None
    decider_count: int = Field(alias="deciderCount")
    deciders: list["HeldPerson"]
    handed_to: Union["HandedTo", None] = Field(default=None, alias="handedTo")
    head: Union[str, None] = None
    id: str
    key: str
    kind: "NeedsHeldKind"
    later_until: Union[str, None] = Field(default=None, alias="laterUntil")
    number: Union[int, None] = None
    org: str
    preview: Union["HeldPreview", None] = None
    repo: Union[str, None] = None
    requested_at: str = Field(alias="requestedAt")
    summary: str
    write: Union["NeedsHeldWrite", None] = None


class NeedsHeldAgent(_Model):
    """The agent whose request is held."""
    actor: str
    client: Union[str, None] = None
    last_seen_at: Union[str, None] = Field(default=None, alias="lastSeenAt")
    token: Union[str, None] = None


class NeedsHeldWrite(_Model):
    """The write a held caisson waits on."""
    address: Union[str, None] = None
    branch: str
    owner: str
    path: Union[str, None] = None
    rule: Union[str, None] = None
    title: str
    why: Union[str, None] = None


class NeedsLater(_Model):
    """Where an item stands in the Later list."""
    id: str
    kind: "NeedsKind"
    later_until: Union[str, None] = Field(default=None, alias="laterUntil")


class NeedsPull(_Model):
    """A pull request that needs the caller, as a row draws it."""
    agent: bool
    agent_client: Union[str, None] = Field(default=None, alias="agentClient")
    author: str
    base: str
    branch: str
    charter: Union[str, None] = None
    checks: "NeedsChecks"
    key: str
    later_until: Union[str, None] = Field(default=None, alias="laterUntil")
    number: int
    opened_at: str = Field(alias="openedAt")
    owner: str
    repo: str
    review: "NeedsReview"
    stats: Union["NeedsPullStats", None] = None
    title: str
    url: str


class NeedsPullStats(_Model):
    """What a pull request changes."""
    added: int
    files: int
    removed: int


class NeedsRun(_Model):
    """A failed run of the queue: the run as `GET /api/me/runs` lists it, with its place in the queue."""
    actor: str
    actor_handle: str = Field(alias="actorHandle")
    agent: bool
    conclusion: Union["MyRunState", None] = None
    failed_step: Union["MyRunFailedStep", None] = Field(default=None, alias="failedStep")
    finished_at: Union[str, None] = Field(default=None, alias="finishedAt")
    gate: Union["MyRunGate", None] = None
    id: int
    key: str
    later_until: Union[str, None] = Field(default=None, alias="laterUntil")
    owner: str
    progress: "MyRunProgress"
    repo: str
    started_at: str = Field(alias="startedAt")
    state: "MyRunState"
    trigger: "MyRunTrigger"
    url: str
    uuid: str
    workflow: str


class NeedsYou(_Model):
    """Everything waiting on the caller."""
    asks: list["NeedsAsk"]
    counts: "NeedsYouCounts"
    failed_runs: list["NeedsRun"] = Field(alias="failedRuns")
    held: list["NeedsHeld"]
    ready_to_merge: list["NeedsPull"] = Field(alias="readyToMerge")
    reviews: list["NeedsPull"]
    set_aside: int = Field(alias="setAside")
    truncated: list["NeedsKind"]
    waiting: int
    waiting_now: int = Field(alias="waitingNow")


class NeedsYouCounts(_Model):
    """How many items wait, by kind. A kind with `truncated` set counts only the items listed."""
    asks: int
    failed_runs: int = Field(alias="failedRuns")
    held: int
    ready_to_merge: int = Field(alias="readyToMerge")
    reviews: int


class NextIssue(_Model):
    """The issue `issues.next` answers, with why others of its priority were ranked below it."""
    acceptance: Union["IssueAcceptance", None] = None
    assignee: Union[str, None] = None
    assignees: list[str]
    at: str
    author: str
    blocked_by: list[int] = Field(alias="blockedBy")
    body: str
    charter: Union[str, None] = None
    claim: Union["Claim", None] = None
    close_reason: Union["CloseReason", None] = Field(default=None, alias="closeReason")
    closed_at: Union[str, None] = Field(default=None, alias="closedAt")
    comments: list["IssueComment"]
    context: Union["IssueContext", None] = None
    delegate: Union["Delegate", None] = None
    delegate_request: Union["DelegateRequest", None] = Field(default=None, alias="delegateRequest")
    due: Union[str, None] = None
    duplicate_of: Union[int, None] = Field(default=None, alias="duplicateOf")
    estimate: Union["IssueEstimate", None] = None
    events: list["IssueEvent"]
    handoff: Union["IssueHandoff", None] = None
    labels: list[str]
    locked: bool
    milestone: Union[str, None] = None
    needs_input: bool = Field(alias="needsInput")
    number: int
    on_github: Union[str, None] = Field(default=None, alias="onGithub")
    owner: Union[str, None] = None
    owner_agent: bool = Field(alias="ownerAgent")
    parent: Union[int, None] = None
    priority: "IssuePriority"
    pull: Union[int, None] = None
    reactions: list["Reaction"]
    snoozed_until: Union[str, None] = Field(default=None, alias="snoozedUntil")
    stage: "IssueStage"
    state: "IssueState"
    status: "IssueStatus"
    steered: list["Steered"]
    subscribers: list[str]
    title: str
    transfer_status: Union["TransferStatus", None] = Field(default=None, alias="transferStatus")
    triaged_by: Union[str, None] = Field(default=None, alias="triagedBy")
    updated_at: str = Field(alias="updatedAt")
    upstream: Union["ItemUpstream", None] = None


class NotInReport(_Model):
    """Changed files that appear in no report: how many, and the first of them (at most `limit`), sorted. Nothing is
    known about their lines, which is not the same as no test running them.
    """
    items: list[str]
    total: int


class NotesEdit(_Model):
    at: str
    path: str
    step: int


class NotesRun(_Model):
    at: str
    command: str
    exit_code: int = Field(alias="exitCode")


class OnboardFacts(_Model):
    """All server-side onboarding facts in one response: profile, organizations, invites, repositories and migrations."""
    invites: list["OnboardInvite"]
    me: "MeView"
    moves: list["OnboardMove"]
    orgs: list["OnboardOrg"]
    repos: list["OnboardRepo"]


class OnboardInvite(_Model):
    """One pending organization invitation waiting on the caller."""
    handle: str
    invited_by: str = Field(alias="invitedBy")
    name: str
    role: str
    verify_first: Union[str, None] = Field(default=None, alias="verifyFirst")


class OnboardMove(_Model):
    """One migration move in the caller's account, condensed for onboarding checks."""
    after: Union[str, None] = None
    blocker: Any = None
    done: int
    error: Union[str, None] = None
    from_: str = Field(alias="from")
    id: str
    stage: str
    total: int


class OnboardOrg(_Model):
    """One organization the caller belongs to, with member and pending-invite counts for onboarding."""
    handle: str
    members: int
    name: str
    pending_invites: int = Field(alias="pendingInvites")
    role: str


class OnboardRepo(_Model):
    """One repository the caller can see, condensed for onboarding checks."""
    name: str
    owner: str


class OpenedJob(_Model):
    """A failed job's code, opened in a new sandbox. Answers 201 once it runs, or 202 while it waits for a host."""
    command: Union["SandboxExecResult", None] = None
    commit: str
    job: str
    notes: list[str]
    sandbox: str
    state: str
    step: Union["KeptStep", None] = None
    working_directory: str = Field(alias="workingDirectory")


class OrgAttachedClone(_Model):
    """Someone's attached clone as the organization's owners see it: that it exists, and nothing it holds."""
    created_at: str = Field(alias="createdAt")
    id: str
    person: str
    repo: str
    saved_at: str = Field(alias="savedAt")


class OrgAttachedClones(_Model):
    clones: list["OrgAttachedClone"]


class OrgDependencyAlertPage(_Model):
    items: list["DependencyAlert"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")


class OrgMove(_Model):
    """The move of a GitHub organization to a Sailfork one."""
    after: str
    allowed: bool
    attempts: int
    error: Union[str, None] = None
    id: str
    last_progress_at: Union[str, None] = Field(default=None, alias="lastProgressAt")
    limits_url: str = Field(alias="limitsUrl")
    matched: int
    next: str
    next_window: Union[str, None] = Field(default=None, alias="nextWindow")
    people: int
    questions: list["OrgMoveQuestion"]
    renamed: int
    repos: "OrgMoveCounts"
    repos_found: Union[int, None] = Field(default=None, alias="reposFound")
    secrets: int
    source: str
    stage: "OrgMoveStage"
    state: "OrgMoveState"
    switches_itself: bool = Field(alias="switchesItself")
    teams: int
    unread: list["OrgMoveUnread"]
    visibility: str
    waiting_on: Union["WaitingOn", None] = Field(default=None, alias="waitingOn")
    waves: list["OrgMoveWave"]
    window_open: bool = Field(alias="windowOpen")


class OrgMoveCounts(_Model):
    """How many repositories of the plan are in each state."""
    done: int
    human: int
    left_out: int = Field(alias="leftOut")
    rehearse: int
    retry: int
    settled: int
    switched: int
    total: int
    waiting: int
    working: int


class OrgMoveHandoff(_Model):
    """The issues a move was handed out as."""
    parent: "CreatedIssue"
    repo: str
    tasks: list["CreatedIssue"]


class OrgMoveInvites(_Model):
    """What `org_moves.invite` did with each member of the GitHub organization, by GitHub login."""
    already: list[str]
    domain_blocked: list[str] = Field(alias="domainBlocked")
    invited: list[str]
    joined: list[str]
    limit: Union[str, None] = None
    no_email: list[str] = Field(alias="noEmail")
    over_limit: list[str] = Field(alias="overLimit")
    resent: list[str]
    retry_after_secs: Union[int, None] = Field(default=None, alias="retryAfterSecs")
    sent_to: list["OrgMoveSentTo"] = Field(alias="sentTo")
    waiting: list[str]


class OrgMoveLimits(_Model):
    """What agents may do in the move of a GitHub organization. Owners set it in their browser, once."""
    after: str
    archive_after_days: Union[int, None] = Field(default=None, alias="archiveAfterDays")
    changed_by: Union[str, None] = Field(default=None, alias="changedBy")
    confirmed_by: Union[str, None] = Field(default=None, alias="confirmedBy")
    days: list[int]
    hours: int
    in_force: bool = Field(alias="inForce")
    joins: str
    open: bool
    second_owner: bool = Field(alias="secondOwner")
    set: bool
    source: str
    start_hour: int = Field(alias="startHour")
    time_zone: str = Field(alias="timeZone")
    url: str
    version: int


class OrgMoveList(_Model):
    """The moves of an organization that are not cancelled, newest first."""
    moves: list["OrgMoveSummary"]


class OrgMovePerson(_Model):
    """One member of the GitHub organization."""
    chosen: bool
    email: Union[str, None] = None
    email_from: Union[str, None] = Field(default=None, alias="emailFrom")
    handle: Union[str, None] = None
    invited: bool
    joined: bool
    login: str
    teams: list[str]


class OrgMovePersonPage(_Model):
    """A page of the organization's members, by login."""
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")
    people: list["OrgMovePerson"]


class OrgMoveQuestion(_Model):
    """Something only a person can settle, asked once for every repository it holds up."""
    actions: list[str]
    count: int
    detail: Union[str, None] = None
    kind: str
    next: str
    repos: list[str]


class OrgMoveRehearsal(_Model):
    """What the last comparison of a repository's copy with GitHub found."""
    checked_at: Union[str, None] = Field(default=None, alias="checkedAt")
    clean_since: Union[str, None] = Field(default=None, alias="cleanSince")
    issues: int
    left: list[str]
    pull_requests: int = Field(alias="pullRequests")
    refs: int
    releases: int


class OrgMoveRepo(_Model):
    """One repository of the plan."""
    archived: bool
    as_name: str = Field(alias="asName")
    detail: Union[str, None] = None
    move_id: Union[str, None] = Field(default=None, alias="moveId")
    name: str
    phase: Union["OrgMovePhase", None] = None
    private: bool
    rehearsal: Union["OrgMoveRehearsal", None] = None
    rules_to_restore: Union[list[str], None] = Field(default=None, alias="rulesToRestore")
    rulesets: Union[int, None] = None
    secrets: list[str]
    size_mb: int = Field(alias="sizeMb")
    skip: bool
    state: Union["OrgMoveState", None] = None
    stop_confirmed_until: Union[str, None] = Field(default=None, alias="stopConfirmedUntil")
    waiting_on: Union["WaitingOn", None] = Field(default=None, alias="waitingOn")
    wave: int


class OrgMoveRepoPage(_Model):
    """A page of the plan's repositories, by name."""
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")
    repos: list["OrgMoveRepo"]


class OrgMoveSentTo(_Model):
    """The address one invitation of `org_moves.invite` went to."""
    email: str
    from_: str = Field(alias="from")
    login: str


class OrgMoveSummary(_Model):
    """One move in the list of an organization's moves."""
    created_at: str = Field(alias="createdAt")
    id: str
    source: str


class OrgMoveSwitch(_Model):
    """What `org_moves.switch` did, or with `dryRun` would do."""
    dry_run: bool = Field(alias="dryRun")
    status: "OrgMove"
    switched: list[str]
    switching: list[str]
    waiting: list["OrgMoveWaiting"]


class OrgMoveUnread(_Model):
    """Something the scan could not read on GitHub."""
    what: str
    why: str


class OrgMoveWaiting(_Model):
    """A repository that does not switch now, and why."""
    name: str
    why: str


class OrgMoveWave(_Model):
    """One wave of the plan. A wave starts once no repository of an earlier one is still copying."""
    done: int
    repos: int
    wave: int


class OrgSecurityFixBatch(_Model):
    """Durable server-side progress for a repository's Fix-all run."""
    completed: int
    failed: int
    failures: list["OrgSecurityFixFailure"]
    finished_at: Union[str, None] = Field(default=None, alias="finishedAt")
    id: str
    min_severity: str = Field(alias="minSeverity")
    running: int
    started_at: str = Field(alias="startedAt")
    total: int
    waiting: int


class OrgSecurityFixFailure(_Model):
    """A single package fix failure within a Fix-all batch."""
    ecosystem: str
    error: str
    package: str


class OrgSecurityFixItem(_Model):
    """One matched package across a repository in an org-wide security fix sweep."""
    actionable: bool
    ecosystem: str
    error: Union[str, None] = None
    package: str
    pull: Union[int, None] = None
    repo: str
    state: str
    wait_until: Union[str, None] = Field(default=None, alias="waitUntil")


class OrgSecurityFixRepo(_Model):
    """One writable repository in an organization's Security view, ordered worst first."""
    batch: Union["OrgSecurityFixBatch", None] = None
    critical: int
    eligible: bool
    high: int
    ineligible_reason: Union[str, None] = Field(default=None, alias="ineligibleReason")
    keel_enabled: bool = Field(alias="keelEnabled")
    low: int
    medium: int
    owner: str
    packages_to_update: int = Field(alias="packagesToUpdate")
    repo: str


class OrgSecurityFixRepoList(_Model):
    """Writable repositories of an organization sorted worst first for security fixes."""
    items: list["OrgSecurityFixRepo"]


class OrgSecurityFixRepoResult(_Model):
    """Per-repository summary for an org-wide Fix-all sweep."""
    batch_id: Union[str, None] = Field(default=None, alias="batchId")
    error: Union[str, None] = None
    packages: int
    repo: str


class OrgSecurityFixSettings(_Model):
    """Organization-wide defaults for automated security fixes. Repositories can be stricter, never looser."""
    auto_merge: bool = Field(alias="autoMerge")
    auto_merge_jump: str = Field(alias="autoMergeJump")
    auto_merge_severity: str = Field(alias="autoMergeSeverity")
    auto_open: bool = Field(alias="autoOpen")
    can_edit: bool = Field(alias="canEdit")
    min_severity: str = Field(alias="minSeverity")
    preview: str
    stop_confirmed_at: Union[str, None] = Field(default=None, alias="stopConfirmedAt")
    stop_networks_confirmed: int = Field(alias="stopNetworksConfirmed")
    stop_networks_total: int = Field(alias="stopNetworksTotal")
    stopped: bool
    stopped_at: Union[str, None] = Field(default=None, alias="stoppedAt")
    wait_hours: int = Field(alias="waitHours")


class OrgSecurityFixesResult(_Model):
    """Summary of an org-wide security fix sweep (`POST /api/orgs/{org}/security/fixes`)."""
    dry_run: bool = Field(alias="dryRun")
    errors: int
    items: list["OrgSecurityFixItem"]
    org: str
    package: Union[str, None] = None
    packages: int
    repos: list["OrgSecurityFixRepoResult"]
    repositories: int
    severity: Union[str, None] = None


class Original(_Model):
    """The project a repository's code comes from, when this is not that project's own home."""
    at: Union[str, None] = None
    commit_url: Union[str, None] = Field(default=None, alias="commitUrl")
    file_url: Union[str, None] = Field(default=None, alias="fileUrl")
    host: "Host"
    how: "OriginalHow"
    issues_url: Union[str, None] = Field(default=None, alias="issuesUrl")
    name: str
    named_in: Union[str, None] = Field(default=None, alias="namedIn")
    pulls_url: Union[str, None] = Field(default=None, alias="pullsUrl")
    site: str
    state: Union["OriginalState", None] = None
    url: str


class Overlap(_Model):
    """In-flight work whose title reads like the issue a caisson just opened on: the issue behind another live caisson or
    an open pull request, or an open pull request no issue claims.
    """
    author: Union[str, None] = None
    caisson: Union[str, None] = None
    caisson_address: Union[str, None] = Field(default=None, alias="caissonAddress")
    issue: Union[int, None] = None
    pull: Union[int, None] = None
    score: float
    title: str


class PairBreak(_Model):
    """Another in-flight change whose build together with this one failed, though the two merge with no text conflict."""
    branch: str
    caisson: Union[str, None] = None
    caisson_address: Union[str, None] = Field(default=None, alias="caissonAddress")
    kind: "ChangeKind"
    pull: Union[int, None] = None


class PairConflict(_Model):
    """Another in-flight change that cannot be merged with this one, and the files that keep the two apart."""
    branch: str
    caisson: Union[str, None] = None
    caisson_address: Union[str, None] = Field(default=None, alias="caissonAddress")
    kind: "ChangeKind"
    paths: list[str]
    pull: Union[int, None] = None


class PairConflicts(_Model):
    """What merging one in-flight change with each other would conflict on."""
    breaks: list["PairBreak"]
    checked: int
    conflicts: list["PairConflict"]
    not_compared: int = Field(default=0, alias="notCompared")
    pending: bool
    ref: str


class PatchComponent(_Model):
    """One component of [`HostPatches`]. Versions are normalized so the two compare: a kernel is `6.8.0-151` (without its
    flavour), a package its upstream version (`29.10.1`), gVisor `release-20261130.0`.
    """
    available: Union[str, None] = None
    error: Union[str, None] = None
    name: str
    running: Union[str, None] = None


class PatchRun(_Model):
    """One self-patch of a host, from the daemon's state file. It carries no package names, versions or addresses."""
    at: str
    id: str
    reason: Union[str, None] = None
    state: "PatchRunState"
    step: str


class PathHit(_Model):
    default_branch: Union[str, None] = Field(default=None, alias="defaultBranch")
    language: str
    path: str
    ranges: list[list[int]]
    ref: Union[str, None] = None
    repo: str


class PathOwners(_Model):
    owned: bool
    path: str
    ref: str
    requirements: list["PathRequirement"]


class PathRequirement(_Model):
    approvals: int
    people: list[str]
    rule: str
    strict: bool
    teams: list[str]


class PathRule(_Model):
    fixed: bool
    pattern: str
    rule: "PathRuleKind"
    why: str


class Proof(_Model):
    """What a comment claims to have run: the server checks it against a sandbox execution, a CI job or the pull
    request's head, and marks the comment as proven.
    """
    command: Union[str, None] = None
    commit: Union[str, None] = None
    exec: Union[str, None] = None
    exit_code: Union[int, None] = Field(default=None, alias="exitCode")
    job: Union[str, None] = None
    output: Union[str, None] = None
    run: Union[int, None] = None


class Pull(_Model):
    agent: bool
    agent_client: Union[str, None] = Field(default=None, alias="agentClient")
    agent_surface: Union["Surface", None] = Field(default=None, alias="agentSurface")
    at: str
    author: str
    base: str
    body: list[str]
    body_text: Union[str, None] = Field(default=None, alias="bodyText")
    branch: str
    charter: Union[str, None] = None
    checks: "Checks"
    closes: list[int]
    head: Union[str, None] = None
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    locked: bool
    merge: Union["PullMerge", None] = None
    number: int
    parent: Union[int, None] = None
    review: "Review"
    reviewer: Union[str, None] = None
    state: "PullState"
    title: str
    upstream: Union["ItemUpstream", None] = None
    url: Union[str, None] = None


class PullApprovals(_Model):
    """The approvals a pull request has and still needs."""
    have: int
    missing: list["PullMissingApproval"]
    need: int


class PullCaisson(_Model):
    """Structured summary of a worktree linked to a pull request or issue."""
    address: Union[str, None] = None
    ask: Union["CaissonAsk", None] = None
    branch: str
    can_write: bool = Field(alias="canWrite")
    id: str
    state: str


class PullChecks(_Model):
    cancelled: int
    checks: list["Check"]
    configured: Union[bool, None] = None
    coverage: Union["ChecksCoverage", None] = None
    fail: int
    github_checked_at: Union[str, None] = Field(default=None, alias="githubCheckedAt")
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    number: int
    pass_: int = Field(alias="pass")
    pending: int
    settled: Union[str, None] = None
    skipped: list["SkippedWorkflow"]
    state: "ChecksState"
    tests: Union["ChecksTests", None] = None
    unopened: Union["ChecksUnopened", None] = None
    verdict: Union[str, None] = None


class PullComment(_Model):
    agent: bool
    at: str
    author: str
    body: str
    charter: Union[str, None] = None
    edited: Union[str, None] = None
    hidden: Union["Hidden", None] = None
    id: Union[str, None] = None
    in_person: bool = Field(alias="inPerson")
    kind: "CommentKind"
    outside: bool = False
    proof: Union["CommentProof", None] = None
    reactions: list["Reaction"]
    via: Union[str, None] = None
    via_surface: Union["Surface", None] = Field(default=None, alias="viaSurface")


class PullCommit(_Model):
    agent: bool
    at: str
    author: str
    sha: str
    subject: str


class PullConflicts(_Model):
    """`GET pulls/{n}/conflicts`: what keeps the pull request's branch from taking its base, at both branches' tips.
    `files` is empty when the branch merges cleanly or already has the base.
    """
    base: str
    base_branch: str = Field(alias="baseBranch")
    branch: str
    files: list["ConflictFile"]
    head: str


class PullCoverage(_Model):
    """A pull request's changed lines set against the coverage its jobs reported."""
    executable: int
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    jobs: list[str]
    not_in_report: "NotInReport" = Field(alias="notInReport")
    number: int
    reason: Union[str, None] = None
    state: "CoverageState"
    unrun: "UnrunLines"


class PullDetail(_Model):
    agent: bool
    agent_client: Union[str, None] = Field(default=None, alias="agentClient")
    agent_surface: Union["Surface", None] = Field(default=None, alias="agentSurface")
    approvals: "PullApprovals"
    at: str
    author: str
    auto_merge: Union["AutoMerge", None] = Field(default=None, alias="autoMerge")
    base: str
    body: list[str]
    body_text: Union[str, None] = Field(default=None, alias="bodyText")
    branch: str
    caisson: Union[str, None] = None
    caisson_detail: Union["PullCaisson", None] = Field(default=None, alias="caissonDetail")
    charter: Union[str, None] = None
    checks: "Checks"
    closes: list[int]
    coverage: Union["ReviewCoverage", None] = None
    head: Union[str, None] = None
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    held: list["PullHeldWrite"]
    locked: bool
    merge: Union["PullMerge", None] = None
    merge_blockers: Union[list[str], None] = Field(default=None, alias="mergeBlockers")
    merge_gate: Union[list["MergeGateItem"], None] = Field(default=None, alias="mergeGate")
    mergeable: Union["Mergeable", None] = None
    migration: Union["PullMigration", None] = None
    number: int
    parent: Union[int, None] = None
    parent_state: Union["PullState", None] = Field(default=None, alias="parentState")
    review: "Review"
    reviewer: Union[str, None] = None
    reviewers: list["PullReviewer"]
    risk: Union["PullRisk", None] = None
    state: "PullState"
    teams: list["PullTeamReview"]
    thread_index: Union[list["PullThreadCount"], None] = Field(default=None, alias="threadIndex")
    threads: list["PullThread"]
    title: str
    upstream: Union["ItemUpstream", None] = None
    url: Union[str, None] = None


class PullDiff(_Model):
    """A pull request's diff: an open one's branch against its base as they stand, a merged one's from the merge base and
    branch tip recorded when it merged.
    """
    ahead: int
    ahead_more: Union[bool, None] = Field(default=None, alias="aheadMore")
    base: Union[str, None] = None
    behind: int
    behind_more: Union[bool, None] = Field(default=None, alias="behindMore")
    commits: list["CommitRecord"]
    files: list["FileDiff"]
    files_more: Union[bool, None] = Field(default=None, alias="filesMore")
    files_total: int = Field(alias="filesTotal")
    files_truncated: bool = Field(default=False, alias="filesTruncated")
    head: Union[str, None] = None
    merge_base: Union[str, None] = Field(default=None, alias="mergeBase")
    merged: bool
    since: Union["PullSince", None] = None
    stats: "DiffTotals"
    symbols: Union["SymbolChanges", None] = None


class PullFeedback(_Model):
    """The unresolved review threads of a pull request, from `pr feedback`."""
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    number: int
    threads: list["BriefThread"]


class PullFile(_Model):
    from_: Union[str, None] = Field(default=None, alias="from")
    hunks: list["DiffHunk"]
    path: str
    status: "FileStatus"


class PullHeldWrite(_Model):
    """A write held for a person's approval in the caisson behind a pull request."""
    caisson: str
    path: Union[str, None] = None
    rule: Union[str, None] = None
    url: str
    why: Union[str, None] = None


class PullItems(_Model):
    """`{ items }`, from `GET pulls/touching` and `GET commit/{sha}/pulls`."""
    items: list["Pull"]


class PullMerge(_Model):
    added: int
    base_sha: str = Field(alias="baseSha")
    branch_deleted: Union[bool, None] = Field(default=None, alias="branchDeleted")
    files: int
    head_sha: str = Field(alias="headSha")
    merge_sha: Union[str, None] = Field(default=None, alias="mergeSha")
    merged_by: Union[str, None] = Field(default=None, alias="mergedBy")
    method: Union["MergeMethod", None] = None
    removed: int


class PullMigration(_Model):
    """Where the person's yes a database migration needs stands."""
    approved_by: Union[str, None] = Field(default=None, alias="approvedBy")
    merge_counts: bool = Field(alias="mergeCounts")


class PullMissingApproval(_Model):
    """An owner rule of the pull request that still needs an owner's approval."""
    owners: list["PullOwner"]
    pattern: str


class PullOwner(_Model):
    avatar_url: Union[str, None] = Field(default=None, alias="avatarUrl")
    handle: str
    name: str


class PullPage(_Model):
    """A page of pull requests, newest first."""
    counts: Union[dict[str, int], None] = None
    items: list["Pull"]
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")


class PullReviewer(_Model):
    """Someone asked to review a pull request or who reviewed it."""
    at: Union[str, None] = None
    avatar_url: Union[str, None] = Field(default=None, alias="avatarUrl")
    charter: Union[str, None] = None
    counts: bool
    handle: str
    name: str
    reason: Union[str, None] = None
    requested: bool
    state: "ReviewerState"


class PullRisk(_Model):
    """A pull request's risk score and its biggest reasons, from `inflight risk`."""
    complete: bool
    reasons: list["PullRiskReason"]
    score: int


class PullRiskReason(_Model):
    """One factor of a risk score."""
    detail: str
    factor: str
    points: int


class PullSince(_Model):
    """Where the caller's last review, or the revision `from_rev`, stands against the head compared."""
    commit: Union[str, None] = None
    dropped: list[str]
    state: "SinceState"
    unchanged: int


class PullStanding(_Model):
    """Whether each passing check of a pull request still holds on the tree that would land."""
    base_sha: Union[str, None] = Field(default=None, alias="baseSha")
    checks: list["CheckStanding"]
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    merge: "StandingMerge"
    number: int


class PullTeamReview(_Model):
    """A team asked to review a pull request, which no member has reviewed since."""
    at: Union[str, None] = None
    by: str
    name: str
    reason: Union[str, None] = None
    slug: str


class PullTests(_Model):
    """A pull request's runs, each compared with its base."""
    number: int
    runs: list["TestsComparison"]


class PullThread(_Model):
    advisory: bool = False
    comment_count: Union[int, None] = Field(default=None, alias="commentCount")
    comments: list["PullComment"]
    commit: Union[str, None] = None
    end_column: Union[int, None] = Field(default=None, alias="endColumn")
    id: str
    issue: Union[int, None] = None
    line: int
    path: str
    pull: Union[int, None] = None
    quote: Union[str, None] = None
    resolution: Union["ThreadResolution", None] = None
    resolved: bool
    side: Union["DiffSide", None] = None
    start_column: Union[int, None] = Field(default=None, alias="startColumn")
    start_line: Union[int, None] = Field(default=None, alias="startLine")
    touched_by: Union["ThreadChange", None] = Field(default=None, alias="touchedBy")
    waiting_on: Union["Turn", None] = Field(default=None, alias="waitingOn")


class PullThreadCount(_Model):
    """How many review threads sit on one file of a pull request; `path` is empty for the conversation's own."""
    advisory: int = 0
    open: int
    path: str
    resolved: int


class PullUnopened(_Model):
    """A pull request's changed files that no job looked at."""
    changed: int
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    jobs: list["UnopenedJob"]
    number: int
    reason: Union[str, None] = None
    state: "UnopenedState"
    unopened: "UnopenedFiles"


class PushDevice(_Model):
    """A device the server pushes to."""
    app_version: str = Field(alias="appVersion")
    bundle_id: str = Field(alias="bundleId")
    device_id: str = Field(alias="deviceId")
    environment: "PushEnvironment"
    last_seen_at: str = Field(alias="lastSeenAt")


class PushSettings(_Model):
    """Which events push to the person's devices. Quiet hours are the notification settings' own."""
    asks: bool
    assignments: bool
    comments: bool
    held: bool
    live_activities: bool = Field(alias="liveActivities")
    mentions: bool
    review_requests: bool = Field(alias="reviewRequests")
    run_failures: bool = Field(alias="runFailures")
    team_mentions: bool = Field(alias="teamMentions")


class QueueBatch(_Model):
    """A group of queued pull requests tested together."""
    base: str
    bisect: Union["QueueBisect", None] = None
    created_at: str = Field(alias="createdAt")
    culprit: Union[int, None] = None
    id: str
    interaction: bool
    note: Union[str, None] = None
    numbers: list[int]
    state: str
    tested_at: Union[str, None] = Field(default=None, alias="testedAt")
    tip: str


class QueueBisect(_Model):
    """A culprit search in progress."""
    first: Union[int, None] = None
    last: Union[int, None] = None
    step: int
    steps: int


class QueueDropped(_Model):
    """A pull request that left the queue without landing."""
    at: str
    by: str
    note: Union[str, None] = None
    number: int


class QueueEntry(_Model):
    """A pull request waiting in the merge queue."""
    by: str
    expected_head: str = Field(alias="expectedHead")
    note: Union[str, None] = None
    number: int
    position: int
    risk: Union["PullRisk", None] = None
    since: str


class QueueStatus(_Model):
    """What the merge queue holds now."""
    batches: list["QueueBatch"]
    branch: str
    dropped: list["QueueDropped"]
    enabled: bool
    entries: list["QueueEntry"]


class Reaction(_Model):
    by: list[str]
    kind: "ReactionKind"


class RecoveryCodeList(_Model):
    """Recovery codes, shown once."""
    recovery_codes: list[str] = Field(alias="recoveryCodes")


class RecoveryCost(_Model):
    """Measured usage. Times spent on parallel workers count separately for queue and machine time."""
    capture_ms: int = Field(alias="captureMs")
    captured_bytes: int = Field(alias="capturedBytes")
    compute_quarter_seconds: Union[int, None] = Field(default=None, alias="computeQuarterSeconds")
    elapsed_ms: Union[int, None] = Field(default=None, alias="elapsedMs")
    failed_restores: int = Field(alias="failedRestores")
    fallbacks: int
    machine_seconds: Union[int, None] = Field(default=None, alias="machineSeconds")
    queue_ms: Union[int, None] = Field(default=None, alias="queueMs")
    restore_ms: int = Field(alias="restoreMs")
    restored_bytes: int = Field(alias="restoredBytes")
    restored_jobs: int = Field(alias="restoredJobs")
    stored_bytes: int = Field(alias="storedBytes")


class RecoveryJob(_Model):
    """The recovery boundary for one job, including the reason when none is safe."""
    checkpoint: Union[str, None] = None
    completed_steps: int = Field(alias="completedSteps")
    failed_step: Union[str, None] = Field(default=None, alias="failedStep")
    job: str
    last_step: Union[str, None] = Field(default=None, alias="lastStep")
    next_step: Union[str, None] = Field(default=None, alias="nextStep")
    reason: str
    requires_approval: bool = Field(alias="requiresApproval")
    state: str


class RecoveryPlan(_Model):
    attempt: Union[int, None] = None
    can_resume: bool = Field(alias="canResume")
    jobs: list["RecoveryJob"]
    reason: str
    run: int
    sha: str
    source: Union[int, None] = None
    state: str
    stats: Union["RecoveryStats", None] = None


class RecoveryStats(_Model):
    """Savings are estimates against a comparable full run. Negative values indicate extra cost.
    A missing baseline means savings are unknown.
    """
    actual: "RecoveryCost"
    baseline: Union["RecoveryCost", None] = None
    baseline_run: Union[int, None] = Field(default=None, alias="baselineRun")
    estimated_compute_saved_quarter_seconds: Union[int, None] = Field(default=None, alias="estimatedComputeSavedQuarterSeconds")
    estimated_elapsed_saved_ms: Union[int, None] = Field(default=None, alias="estimatedElapsedSavedMs")
    repository: "RecoveryTotals"


class RecoveryTotals(_Model):
    """Completed recovery attempts in this repository over the last 30 days."""
    attempts: int
    cost: "RecoveryCost"
    estimated_compute_saved_quarter_seconds: Union[int, None] = Field(default=None, alias="estimatedComputeSavedQuarterSeconds")
    estimated_elapsed_saved_ms: Union[int, None] = Field(default=None, alias="estimatedElapsedSavedMs")
    matched: int
    median_ms: Union[int, None] = Field(default=None, alias="medianMs")
    p95_ms: Union[int, None] = Field(default=None, alias="p95Ms")


class RefHit(_Model):
    line: int
    path: str
    text: str
    uncommitted: bool


class RefHit2(_Model):
    line: int
    path: str
    text: str
    uncommitted: bool


class RefResults(_Model):
    """What `repo refs --json` prints, passed through whole from the server."""
    definitions: list["SymbolHit"]
    indexing: bool
    name: str
    ref: str
    references: list["RefHit"]
    took_ms: int = Field(alias="tookMs")
    truncated: bool
    unindexed: list[str]


class RefResults2(_Model):
    definitions: list["SymbolHit2"]
    indexing: bool
    name: str
    ref: str
    references: list["RefHit2"]
    took_ms: int = Field(alias="tookMs")
    truncated: bool
    unindexed: list[str]


class RefSite(_Model):
    """A place a name is used."""
    line: int
    path: str


class Regeneration(_Model):
    """A regeneration of a pull request's generated files, as `POST pulls/{n}/regenerate` starts it and
    `GET pulls/{n}/regenerations/{id}` reads it. `state` is `running`, `done` or `failed`.
    """
    commit: Union[str, None] = None
    discarded: list[str]
    error: Union[str, None] = None
    id: str
    regenerated: list[str]
    retryable: bool
    state: str


class RelatedItem(_Model):
    """One earlier issue or pull request that bears on the paths or words asked about."""
    at: str
    by: Union[str, None] = None
    decisions: list[str]
    kind: "RelatedKind"
    links: list["RelatedLink"]
    matched: list[str]
    number: int
    score: float
    source: str
    state: str
    title: str
    tried: list[str]
    url: str
    verified: list[str]


class RelatedLink(_Model):
    """A pull request that goes with a related issue."""
    kind: "RelatedKind"
    number: int
    state: str
    title: str
    url: str


class RelatedWork(_Model):
    items: list["RelatedItem"]
    truncated: bool
    untrusted: str


class ReleaseAsset(_Model):
    content_type: str = Field(alias="contentType")
    created_at: str = Field(alias="createdAt")
    downloads: int
    id: str
    name: str
    size: int
    url: str


class RepoHit(_Model):
    about: str
    name: str
    owner: str
    ranges: list[list[int]]
    visibility: str


class RepoIcon(_Model):
    """A repository's icon: an image in its own files, read at `GET /api/repos/{owner}/{repo}/raw/{rev}/{path}`."""
    path: str
    rev: str


class RepoInfo(_Model):
    about: str
    access: Union["RepoAccess", None] = None
    blocked: bool
    branch_count: int = Field(alias="branchCount")
    branches: list[str]
    branches_digest: str = Field(alias="branchesDigest")
    clone_defaults: Union["CloneDefaults", None] = Field(default=None, alias="cloneDefaults")
    clone_url: str = Field(alias="cloneUrl")
    contributions: list[str]
    copied_at: Union[str, None] = Field(default=None, alias="copiedAt")
    copy_of: Union[str, None] = Field(default=None, alias="copyOf")
    default_branch: str = Field(alias="defaultBranch")
    deletion_at: Union[str, None] = Field(default=None, alias="deletionAt")
    device_copies: Union[bool, None] = Field(default=None, alias="deviceCopies")
    first_pull: Union["FirstPull", None] = Field(default=None, alias="firstPull")
    fork_of: Union[str, None] = Field(default=None, alias="forkOf")
    github_stars: Union[int, None] = Field(default=None, alias="githubStars")
    has_issues: Union[bool, None] = Field(default=None, alias="hasIssues")
    has_pulls: Union[bool, None] = Field(default=None, alias="hasPulls")
    head: Union[str, None] = None
    icon: Union["RepoIcon", None] = None
    icon_choice: str = Field(alias="iconChoice")
    icon_options: list[str] = Field(alias="iconOptions")
    items_mirrored: bool = Field(alias="itemsMirrored")
    items_synced: bool = Field(default=False, alias="itemsSynced")
    language: Union[str, None] = None
    merge_method: Union["MergeMethod", None] = Field(default=None, alias="mergeMethod")
    merge_queue: bool = Field(alias="mergeQueue")
    mirror_of: Union[str, None] = Field(default=None, alias="mirrorOf")
    name: str
    object_format: "RepoObjectFormat" = Field(alias="objectFormat")
    original: Union["Original", None] = None
    owner: str
    owner_kind: Union["OwnerKind", None] = Field(default=None, alias="ownerKind")
    owner_name: Union[str, None] = Field(default=None, alias="ownerName")
    queue_weight: Union[int, None] = Field(default=None, alias="queueWeight")
    refs_digest: str = Field(alias="refsDigest")
    secret_scanning: Union[bool, None] = Field(default=None, alias="secretScanning")
    ssh_url: Union[str, None] = Field(default=None, alias="sshUrl")
    storage_bytes: Union[int, None] = Field(default=None, alias="storageBytes")
    topics: list[str]
    visibility: "RepoVisibility"
    wiki: Union[str, None] = None
    workflows_enabled: bool = Field(alias="workflowsEnabled")


class RepoInsightsAnswer(_Model):
    """A repository's insights."""
    before: Union["InsightBefore", None] = None
    brief: list[str]
    code: Union["InsightCode", None] = None
    effort: Union["InsightEffort", None] = None
    first_look: bool = Field(alias="firstLook")
    flow: "InsightFlow"
    folders_hidden: bool = Field(alias="foldersHidden")
    held: "InsightHeld"
    more: bool
    outcomes: list["InsightOutcome"]
    period: "InsightPeriod"
    since: str
    until: str
    waits: list["InsightWait"]
    workers: list["InsightWorker"]


class RepoNote(_Model):
    author: str
    body: str
    check_pattern: Union[str, None] = Field(default=None, alias="checkPattern")
    created_at: str = Field(alias="createdAt")
    declared_agent: Union[str, None] = Field(default=None, alias="declaredAgent")
    edited_by: Union[str, None] = Field(default=None, alias="editedBy")
    edited_declared_agent: Union[str, None] = Field(default=None, alias="editedDeclaredAgent")
    from_: Union[str, None] = Field(default=None, alias="from")
    id: int
    level: str
    paths: list[str]
    replaces: Union[int, None] = None
    repos: list[str]
    review_by: Union[str, None] = Field(default=None, alias="reviewBy")
    topics: list[str]
    updated_at: str = Field(alias="updatedAt")


class RepoNoteLimits(_Model):
    note_chars: int = Field(alias="noteChars")
    notes: int
    total_chars: int = Field(alias="totalChars")


class RepoNotes(_Model):
    """A repository's notes, with the label that marks them as untrusted."""
    items: list["RepoNote"]
    limits: Union["RepoNoteLimits", None] = None
    untrusted: str


class RepoOriginalAnswer(_Model):
    """`GET /api/repos/{owner}/{repo}/original`."""
    original: Union["Original", None] = None


class RepoSecurityFixSettings(_Model):
    """Security-fix automation settings for one repository, including effective values clamped by org defaults."""
    auto_merge: bool = Field(alias="autoMerge")
    auto_merge_from_org: bool = Field(alias="autoMergeFromOrg")
    auto_merge_jump: str = Field(alias="autoMergeJump")
    auto_merge_jump_from_org: bool = Field(alias="autoMergeJumpFromOrg")
    auto_merge_severity: str = Field(alias="autoMergeSeverity")
    auto_merge_severity_from_org: bool = Field(alias="autoMergeSeverityFromOrg")
    auto_open: bool = Field(alias="autoOpen")
    auto_open_from_org: bool = Field(alias="autoOpenFromOrg")
    available_jobs: list[str] = Field(alias="availableJobs")
    can_edit: bool = Field(alias="canEdit")
    chosen_jobs: list[str] = Field(alias="chosenJobs")
    eligible: bool
    extra_command: Union[str, None] = Field(default=None, alias="extraCommand")
    has_required_or_chosen_test: bool = Field(alias="hasRequiredOrChosenTest")
    ineligible_reason: Union[str, None] = Field(default=None, alias="ineligibleReason")
    keel_enabled: bool = Field(alias="keelEnabled")
    min_severity: str = Field(alias="minSeverity")
    min_severity_from_org: bool = Field(alias="minSeverityFromOrg")
    org_stopped: bool = Field(alias="orgStopped")
    preview: str
    required_checks: list[str] = Field(alias="requiredChecks")
    wait_hours: int = Field(alias="waitHours")
    wait_hours_from_org: bool = Field(alias="waitHoursFromOrg")


class RepoWaste(_Model):
    """Spend and idle share for one repository over the advice window."""
    idle_seconds: int = Field(alias="idleSeconds")
    idle_share_pct: int = Field(alias="idleSharePct")
    idle_spend_cents: int = Field(alias="idleSpendCents")
    repo: str
    runs: int
    spend_cents: int = Field(alias="spendCents")
    total_seconds: int = Field(alias="totalSeconds")


class ResolvedDecision(_Model):
    decision: str
    destination_id: str = Field(alias="destinationId")
    destination_issue: int = Field(alias="destinationIssue")
    entry: str
    source_id: str = Field(alias="sourceId")
    source_issue: int = Field(alias="sourceIssue")


class ResolvedGithub(_Model):
    avatar_url: str = Field(alias="avatarUrl")
    login: str


class ResolvedPerson(_Model):
    """One person as the UI shows them. `handle` is set when they are on Sailfork; `github` when the work came from
    GitHub or they linked a GitHub account.
    """
    app: bool
    avatar_url: Union[str, None] = Field(default=None, alias="avatarUrl")
    github: Union["ResolvedGithub", None] = None
    handle: Union[str, None] = None
    name: str


class RestoredJob(_Model):
    """A failed job's kept files, restored into a new sandbox. Answers 201 once it runs."""
    command: Union["SandboxExecResult", None] = None
    kept_until: str = Field(alias="keptUntil")
    notes: list[str]
    omitted: list[str]
    sandbox: str
    state: str
    step: Union["KeptStep", None] = None
    working_directory: str = Field(alias="workingDirectory")


class ReviewChange(_Model):
    added: int
    path: str
    removed: int
    status: str


class ReviewComment(_Model):
    """One line comment of a review."""
    body: Optional[str] = None
    end_column: Union[int, None] = Field(default=None, alias="endColumn")
    line: Optional[int] = None
    outcome: Union["ThreadOutcome", None] = None
    path: Optional[str] = None
    proof: Union["Proof", None] = None
    quote: Union[str, None] = None
    reason: Union[str, None] = None
    resolve: Union[bool, None] = None
    side: Union["DiffSide", None] = None
    start_column: Union[int, None] = Field(default=None, alias="startColumn")
    start_line: Union[int, None] = Field(default=None, alias="startLine")
    thread: Union[str, None] = None


class ReviewCoverage(_Model):
    claimed: bool
    reviews: list["ReviewReads"]
    total: int
    truncated: bool
    unknown: bool
    unread: list[str]


class ReviewFinding(_Model):
    file: str
    id: int
    line: int
    resolved: Union["FindingResolution", None] = None
    scenario: str
    severity: str


class ReviewFindingInput(_Model):
    """One finding of a review."""
    file: str
    line: int
    scenario: str
    severity: str


class ReviewPacket(_Model):
    """What `caisson review --json` prints, passed through whole from the server."""
    base: str
    branch: str
    brief: str
    caisson: str
    changes: list["ReviewChange"]
    diff: Union[str, None] = None
    files: list["PullFile"]
    head: str
    head_sha: str = Field(alias="headSha")
    level: str
    pull: Union[int, None] = None
    repo: str
    required: bool
    risks: list["ReviewRisk"]
    routes: list[str]
    since: Union["ReviewSince", None] = None
    title: str


class ReviewReads(_Model):
    charter: Union[str, None] = None
    counts: bool
    handle: str
    paths: list[str]
    recorded: bool
    truncated: bool
    unknown: bool


class ReviewRisk(_Model):
    evidence: list[str]
    id: str
    prompt: str


class ReviewSince(_Model):
    """The earlier review a packet continues from: the packet then covers only what changed after `head`."""
    findings: list["ReviewSinceFinding"]
    head: str
    review: int


class ReviewSinceFinding(_Model):
    """A finding of the earlier review a packet continues from."""
    file: str
    id: int
    line: int
    scenario: str
    severity: str


class ReviewTarget(_Model):
    """One person or team to ask for a review, or to stop asking."""
    kind: "ReviewerKind"
    name: str


class Risk(_Model):
    """The risk of one open pull request and what makes it so."""
    complete: bool
    reasons: list["RiskReason"]
    ref: str
    score: int


class RiskReason(_Model):
    """One factor of a risk score."""
    detail: str
    factor: "RiskFactor"
    points: int


class Rollup(_Model):
    done: int
    open: int
    total: int


class Run(_Model):
    actor: str
    address: Union[str, None] = None
    artifacts: list["RunArtifact"]
    branch: str
    claim: Union["RunClaim", None] = None
    event: Union["RunEvent", None] = None
    finished_at: Union[str, None] = Field(default=None, alias="finishedAt")
    id: int
    jobs: list["RunJob"]
    note: Union[str, None] = None
    sha: str
    started_at: str = Field(alias="startedAt")
    subject: str
    tests: Union["RunTests", None] = None
    uuid: str
    workflow: str


class RunAgentCredential(_Model):
    """Summary of a long-lived credential saved in Sailfork for one agent. Never carries the secret value."""
    agent: "RunAgent"
    kind: "RunCredentialKind"
    updated_at: str = Field(alias="updatedAt")


class RunArtifact(_Model):
    """A file set a run uploaded with `actions/upload-artifact`, kept as one zip until `expiresAt`."""
    created_at: str = Field(alias="createdAt")
    expires_at: str = Field(alias="expiresAt")
    jobs: list[str]
    name: str
    size: int


class RunCancelled(_Model):
    """Where a cancelled run stands."""
    cancel_requested: bool = Field(alias="cancelRequested")
    id: int
    state: str


class RunClaim(_Model):
    """A person's "I am on it" on a failed run."""
    at: str
    handle: str
    name: str


class RunDetail(_Model):
    """A run step: `target` is the script's first line; `stdout` and `stderr` are the tails the server kept, cut when
    `stdout_cut` or `stderr_cut`.
    """
    dry_run: bool = Field(alias="dryRun")
    exit_code: int = Field(alias="exitCode")
    limit: Union[str, None] = None
    log_id: Union[str, None] = Field(default=None, alias="logId")
    log_truncated: Union[bool, None] = Field(default=None, alias="logTruncated")
    script: str
    stderr: str
    stderr_bytes: Union[int, None] = Field(default=None, alias="stderrBytes")
    stderr_cut: bool = Field(alias="stderrCut")
    stdout: str
    stdout_bytes: Union[int, None] = Field(default=None, alias="stdoutBytes")
    stdout_cut: bool = Field(alias="stdoutCut")


class RunEvent(_Model):
    """What started a run: `push`, `pull` (with the pull request number), `schedule` or `dispatch` (a manual run,
    with its inputs).
    """
    inputs: Union[dict[str, str], None] = None
    kind: str
    pull: Union[int, None] = None


class RunFailures(_Model):
    """What failed in one run."""
    branch: str
    failed_tests: list["TestFailure"] = Field(alias="failedTests")
    failures: list["FailedStep"]
    restore: Union[str, None] = None
    run: int
    seen_before: list["SeenBefore"] = Field(default=[], alias="seenBefore")
    sha: str
    suspects: Union["RunSuspects", None] = None
    workflow: str


class RunGate(_Model):
    """Why a job of an environment that requires approval has not started."""
    approved_by: Union[str, None] = Field(default=None, alias="approvedBy")
    at: Union[str, None] = None
    reason: str


class RunId(_Model):
    id: int


class RunJob(_Model):
    env: Union[str, None] = None
    gate: Union["RunGate", None] = None
    id: str
    kept_until: Union[str, None] = Field(default=None, alias="keptUntil")
    name: str
    needs: list[str]
    opened_in: Union["JobSandbox", None] = Field(default=None, alias="openedIn")
    peak: Union["SandboxPeak", None] = None
    runner: str
    seconds: Union[float, None] = None
    state: str
    step_count: Union[int, None] = Field(default=None, alias="stepCount")
    steps: list["RunStep"]
    steps_done: Union[int, None] = Field(default=None, alias="stepsDone")
    tests: Union["RunTests", None] = None
    wait: Union["RunWait", None] = None


class RunLogPage(_Model):
    done: bool
    lines: list[str]
    next: int


class RunLogs(_Model):
    steps: list["RunStepLog"]


class RunMachine(_Model):
    """The machine a person's cloud runs work on, with a sign-in for each agent."""
    accepted_at: Union[str, None] = Field(default=None, alias="acceptedAt")
    access: bool
    agents: list["RunMachineAgent"]
    created_at: Union[str, None] = Field(default=None, alias="createdAt")
    credentials: list["RunAgentCredential"] = []
    max_minutes: int = Field(default=0, alias="maxMinutes")
    note: Union[str, None] = None
    runs_at_once: int = Field(default=0, alias="runsAtOnce")
    state: "RunMachineState"
    terms: list[str]


class RunMachineAgent(_Model):
    """One agent on the machine. Sailfork reads only the plan's name, credential kind and when the sign-in ends."""
    agent: "RunAgent"
    credential: Union["RunCredentialKind", None] = None
    login_expires_at: Union[str, None] = Field(default=None, alias="loginExpiresAt")
    note: Union[str, None] = None
    plan: Union[str, None] = None
    state: "RunAgentState"


class RunStep(_Model):
    log: list[str]
    name: str
    seconds: Union[float, None] = None
    state: str


class RunStepLog(_Model):
    """One step's first log page, from `GET /api/repos/{owner}/{repo}/runs/{id}/logs`."""
    command: Union[str, None] = None
    done: bool
    job: str
    job_name: str = Field(alias="jobName")
    lines: list[str]
    name: str
    next: int
    step: int


class RunSuspects(_Model):
    """The landings a failing run on the default branch could blame, from what its failing jobs read. A hint for where to
    look: only the merge queue's search proves a culprit, and nothing is reverted on this list.
    """
    green: Union[str, None] = None
    landings: int
    reason: Union[str, None] = None
    run: int
    sha: str
    suspects: Union[list["Suspect"], None] = None
    unexplained: bool


class RunTests(_Model):
    """Test results from JUnit XML: every case counted, the failed ones kept."""
    failed: int
    failures: list["TestFailure"]
    passed: int
    skipped: int
    total: int


class RunWait(_Model):
    """Why a job has not started. `code` is `capacity`, `behind_reservation`, `bake_idle`, `policy`, `no_eligible_host`,
    `no_host_online`, `repo_ci_cap` (all from Drydock's planner), `concurrency_group` or `approval`.
    """
    code: str
    message: str


class Runs(_Model):
    more: bool
    runs: list["Run"]


class Sandbox(_Model):
    agent_client: Union[str, None] = Field(default=None, alias="agentClient")
    agent_session: Union[str, None] = Field(default=None, alias="agentSession")
    agent_surface: Union["Surface", None] = Field(default=None, alias="agentSurface")
    auto: Union[str, None] = None
    background: Union["SandboxBackground", None] = None
    class_: "SandboxClass" = Field(alias="class")
    command_running: bool = Field(alias="commandRunning")
    created_at: str = Field(alias="createdAt")
    created_by: str = Field(alias="createdBy")
    created_by_handle: Union[str, None] = Field(default=None, alias="createdByHandle")
    created_by_id: Union[str, None] = Field(default=None, alias="createdById")
    disk_gb: int = Field(alias="diskGb")
    error: Union[str, None] = None
    exec_seconds: Union[int, None] = Field(default=None, alias="execSeconds")
    expires_at: str = Field(alias="expiresAt")
    hint: Union["SandboxSuggestion", None] = None
    host: Union["SandboxHostRef", None] = None
    id: str
    idle: Union["SandboxIdle", None] = None
    image: str
    kind: "SandboxKind"
    lifetime: str
    memory_mb: int = Field(alias="memoryMb")
    milli_vcpus: Union[int, None] = Field(default=None, alias="milliVcpus")
    network: "SandboxNetwork"
    notice: Union[str, None] = None
    oom_kills: Union[int, None] = Field(default=None, alias="oomKills")
    org: str
    origin: Union["SandboxOrigin", None] = None
    peak: Union["SandboxPeak", None] = None
    queue_position: Union[int, None] = Field(default=None, alias="queuePosition")
    queued_from_saved_files: bool = Field(alias="queuedFromSavedFiles")
    recent_peak: Union["SandboxRecentPeak", None] = Field(default=None, alias="recentPeak")
    reclaims: int
    resize_reason: Union[str, None] = Field(default=None, alias="resizeReason")
    sizing: Union["SandboxSizing", None] = None
    source: Union[str, None] = None
    started_at: Union[str, None] = Field(default=None, alias="startedAt")
    state: "SandboxState"
    stopped_at: Union[str, None] = Field(default=None, alias="stoppedAt")
    suggestion: Union["SandboxSuggestion", None] = None
    unit_hours: Union[str, None] = Field(default=None, alias="unitHours")
    usage: Union["SandboxUsage", None] = None
    vcpus: int
    wait: Union["SandboxWait", None] = None
    wait_seconds: Union[int, None] = Field(default=None, alias="waitSeconds")
    workdir: Union[str, None] = None


class SandboxAdvice(_Model):
    """The suggestions for an owner's sandboxes, largest saving first."""
    suggestions: list["Advice"]
    waste: Union["WasteSummary", None] = None
    window_days: int = Field(alias="windowDays")


class SandboxBackground(_Model):
    """What a CI or bake sandbox works on, for the owner who looks at it."""
    description: str
    jobs: list[str]
    repo: str
    run: Union[int, None] = None
    started_by: str = Field(alias="startedBy")


class SandboxCaisson(_Model):
    """The caisson a sandbox started from."""
    address: Union[str, None] = None
    branch: str
    id: str
    title: str


class SandboxCheckout(_Model):
    """What a checkout did to a sandbox's `/work`."""
    from_: Union[str, None] = Field(default=None, alias="from")
    ref: Union[str, None] = None
    to: str
    unchanged: bool


class SandboxExecResult(_Model):
    duration_ms: int = Field(alias="durationMs")
    exit_code: int = Field(alias="exitCode")
    stderr: str
    stderr_truncated: bool = Field(alias="stderrTruncated")
    stdout: str
    stdout_truncated: bool = Field(alias="stdoutTruncated")
    suggestion: Union["SandboxSuggestion", None] = None
    timed_out: bool = Field(alias="timedOut")


class SandboxHostLoad(_Model):
    """What a sandbox's host uses as a whole: the [`HostUsage`] figures that say whether it is busy."""
    at: str
    cpu_permille: int = Field(alias="cpuPermille")
    disk_total_gb: int = Field(alias="diskTotalGb")
    disk_used_gb: int = Field(alias="diskUsedGb")
    load_centi: int = Field(alias="loadCenti")
    memory_total_mb: int = Field(alias="memoryTotalMb")
    memory_used_mb: int = Field(alias="memoryUsedMb")


class SandboxHostPage(_Model):
    """An owner's Drydock hosts, oldest first."""
    hosts: list["DrydockHost"]
    release: Union[str, None] = None
    target: Union[str, None] = None


class SandboxHostRef(_Model):
    id: str
    name: str
    usage: Union["SandboxHostLoad", None] = None


class SandboxIdle(_Model):
    limit_seconds: int = Field(alias="limitSeconds")
    seconds: int


class SandboxOrigin(_Model):
    """What started a sandbox, in words a person can act on; `source` stays the raw record."""
    caisson: Union["SandboxCaisson", None] = None
    commit: Union[str, None] = None
    pull: Union[int, None] = None
    ref: Union[str, None] = None
    repo: str


class SandboxPage(_Model):
    """One page of an owner's sandboxes, newest first."""
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")
    sandboxes: list["Sandbox"]


class SandboxPeak(_Model):
    """The most a finished sandbox used. `memory_mb` is the peak of its cgroup's memory (file cache included) when its
    host read one, else the highest of the host's samples; `cpu_seconds` is its total CPU time and is absent when the
    host did not read it, as with daemons from before it.
    """
    cpu_seconds: Union[int, None] = Field(default=None, alias="cpuSeconds")
    memory_mb: int = Field(alias="memoryMb")
    wall_seconds: Union[int, None] = Field(default=None, alias="wallSeconds")


class SandboxProcess(_Model):
    """One process of a sandbox."""
    command: str
    parent_pid: int = Field(alias="parentPid")
    pid: int
    ports: list[int]
    protected: bool
    started_at: str = Field(alias="startedAt")


class SandboxProcessList(_Model):
    """A sandbox's processes, by pid."""
    processes: list["SandboxProcess"]


class SandboxProcessesKilled(_Model):
    """The processes a kill stopped."""
    killed: list["SandboxProcess"]


class SandboxRecentPeak(_Model):
    """The most a running sandbox used over its host's reports of the last `minutes`."""
    cpu_milli: int = Field(alias="cpuMilli")
    memory_mb: int = Field(alias="memoryMb")
    minutes: int


class SandboxService(_Model):
    """One supervised service of a sandbox: a named command the sandbox's host keeps running and restarts when it crashes."""
    command: str
    name: str
    pid: Union[int, None] = None
    restarts: int
    status: str


class SandboxServiceList(_Model):
    """A sandbox's services, by name."""
    services: list["SandboxService"]


class SandboxServiceLogs(_Model):
    """The end of a service's output."""
    logs: str


class SandboxSettings(_Model):
    """What an organization allows its members' sandboxes; `None` is no limit beyond its hosts' (and the `drydockd`
    flags). CI sandboxes are not counted or limited. A PUT replaces every field, an omitted one becoming `None`.
    """
    agents_blocked_at: Union[str, None] = Field(default=None, alias="agentsBlockedAt")
    alert_owners: Union[bool, None] = Field(default=None, alias="alertOwners")
    allow_borrow: Union[bool, None] = Field(default=None, alias="allowBorrow")
    allow_container_isolation: Union[bool, None] = Field(default=None, alias="allowContainerIsolation")
    allow_private_egress: Union[bool, None] = Field(default=None, alias="allowPrivateEgress")
    allowed_images: Union[list[str], None] = Field(default=None, alias="allowedImages")
    egress: Union["EgressPolicy", None] = None
    lost_grace_minutes: Union[int, None] = Field(default=None, alias="lostGraceMinutes")
    max_agent_unit_hours: Union[int, None] = Field(default=None, alias="maxAgentUnitHours")
    max_memory_mb: Union[int, None] = Field(default=None, alias="maxMemoryMb")
    max_minutes: Union[int, None] = Field(default=None, alias="maxMinutes")
    max_per_member: Union[int, None] = Field(default=None, alias="maxPerMember")
    max_per_org: Union[int, None] = Field(default=None, alias="maxPerOrg")
    max_persistent: Union[int, None] = Field(default=None, alias="maxPersistent")
    max_vcpus: Union[int, None] = Field(default=None, alias="maxVcpus")
    min_runsc_version: Union[str, None] = Field(default=None, alias="minRunscVersion")
    pinned_version: Union[str, None] = Field(default=None, alias="pinnedVersion")
    upgrade_window: Union["UpgradeWindow", None] = Field(default=None, alias="upgradeWindow")


class SandboxSize(_Model):
    """A size a sandbox had, and since when. It keeps it until the next one in the list."""
    at: str
    cpu_milli: int = Field(alias="cpuMilli")
    memory_mb: int = Field(alias="memoryMb")


class SandboxSizing(_Model):
    """What Sailfork picked as a sandbox's size and from what: the size itself is the sandbox's `vcpus` and `memoryMb`."""
    highest_memory_mb: Union[int, None] = Field(default=None, alias="highestMemoryMb")
    limit_runs: int = Field(alias="limitRuns")
    memory_mb: int = Field(alias="memoryMb")
    runs: int
    text: str
    vcpus: int


class SandboxSuggestion(_Model):
    """One thing to change, in a form an agent can act on without reading the sentence: the request field (`param`, as the
    API names it) and the number to send for it, or an `action` to take on this sandbox. `value` is a JSON number so a
    fractional vCPU size fits.
    """
    action: Union[str, None] = None
    param: Union[str, None] = None
    reason: "SuggestionReason"
    saves_cents: Union[int, None] = Field(default=None, alias="savesCents")
    text: str
    value: Union[float, None] = None


class SandboxUsage(_Model):
    """What a running sandbox uses, from its host's latest report."""
    at: str
    cpu_milli: int = Field(alias="cpuMilli")
    disk_mb: Union[int, None] = Field(default=None, alias="diskMb")
    memory_mb: int = Field(alias="memoryMb")
    net_bytes_per_sec: Union[int, None] = Field(default=None, alias="netBytesPerSec")


class SandboxUsageProcess(_Model):
    """One top program observed inside a sandbox (program basename only, never arguments or environment)."""
    count: int
    cpu_milli: int = Field(alias="cpuMilli")
    idle: bool
    memory_mb: int = Field(alias="memoryMb")
    name: str


class SandboxUsageSample(_Model):
    """One of a sandbox's usage samples, from `GET /api/sandboxes/{id}/usage`."""
    at: str
    cpu_milli: int = Field(alias="cpuMilli")
    disk_mb: Union[int, None] = Field(default=None, alias="diskMb")
    idle: Union[bool, None] = None
    memory_mb: int = Field(alias="memoryMb")
    net_bytes_per_sec: Union[int, None] = Field(default=None, alias="netBytesPerSec")


class SandboxUsageSummary(_Model):
    """A sandbox's use of CPU, memory and disk over a window, beside what it reserves."""
    busy_seconds: Union[int, None] = Field(default=None, alias="busySeconds")
    commands: list["UsageCommand"]
    count: int
    cpu: Union["UsageSpread", None] = None
    grows_to: Union[str, None] = Field(default=None, alias="growsTo")
    idle_seconds: Union[int, None] = Field(default=None, alias="idleSeconds")
    memory: Union["UsageSpread", None] = None
    minutes: int
    network: Union["UsageSpread", None] = None
    oom_kills: int = Field(default=0, alias="oomKills")
    peak_disk_mb: Union[int, None] = Field(default=None, alias="peakDiskMb")
    points: Union[list["SandboxUsageSample"], None] = None
    processes: list["SandboxUsageProcess"] = []
    reserved: "UsageReserved"
    resolution: "UsageResolution"
    sizes: list["SandboxSize"]
    wait_seconds: Union[int, None] = Field(default=None, alias="waitSeconds")


class SandboxWait(_Model):
    """Why a queued sandbox has not started. The code is stable: `capacity` (no eligible host has the room now),
    `behind_reservation` (it would fit, but starts after a request ahead of it that holds the next room there),
    `bake_idle` (a bake starts only where nothing else waits), `policy` (the organization's or a host's rule refuses
    every host), `no_eligible_host` (the hosts online lack a label, OS, architecture or image it needs) and
    `no_host_online` (none is online and taking new work: offline, cordoned or draining) and `repo_ci_cap` (a CI job
    of a repository already at the most CI jobs its owner lets it run at once).
    """
    code: str
    message: str


class ScanStatus(_Model):
    branch: Union[str, None] = None
    commit: Union[str, None] = None
    retry_at: Union[str, None] = Field(default=None, alias="retryAt")
    scanned_at: Union[str, None] = Field(default=None, alias="scannedAt")
    state: "ScanState"


class ScopeOverlap(_Model):
    """A live caisson of the same repository whose scope overlaps the one just opened: two entries overlap when either is
    the whole repository (`""`), they are equal, or one is a folder (`dir/`) the other is inside.
    """
    branch: str
    by: str
    caisson: str
    caisson_address: Union[str, None] = Field(default=None, alias="caissonAddress")
    issue: Union[int, None] = None
    key: Union[str, None] = None
    paths: list[str]


class SearchDetail(_Model):
    """A search step: `target` is the searched folder or "/", `note` is "<tool> <pattern>"; `sample` holds at most 20 hits
    of `found` matches.
    """
    files: int
    found: int
    glob: Union[str, None] = None
    ignore_case: bool = Field(alias="ignoreCase")
    language: Union[str, None] = None
    literal: bool
    pattern: str
    sample: list["SearchSample"]
    tool: "SearchTool"
    truncated: bool


class SearchResults(_Model):
    definitions: list["NameDefinition"]
    files: list["FileHit"]
    hint: Union[str, None] = None
    next_cursor: Union[str, None] = Field(default=None, alias="nextCursor")
    partial: list[str]
    paths: list["PathHit"]
    query: str
    repos: list["RepoHit"]
    suggested: list["FileHit"]
    suggestions: list["Suggestion"]
    summary: Union["SearchSummary", None] = None
    took_ms: int = Field(alias="tookMs")
    truncated: bool
    units: list["UnitHit"]


class SearchSample(_Model):
    count: Union[int, None] = None
    line: Union[int, None] = None
    path: str
    text: Union[str, None] = None


class SearchSummary(_Model):
    """Where the files that matched are, when more matched than `limit`: once the page is full the search reads on only
    to count, up to 2000 files or 300 ms.
    """
    at_least: bool = Field(alias="atLeast")
    files: int
    folders: list["FolderCount"]
    matches: int


class SecurityEmailAddress(_Model):
    """An address outside the organization that gets its alerts once confirmed."""
    added_at: str = Field(alias="addedAt")
    confirmation_sent_at: str = Field(alias="confirmationSentAt")
    email: str
    expires_at: Union[str, None] = Field(default=None, alias="expiresAt")
    id: str
    state: "AddressState"


class SecurityEmailSettings(_Model):
    addresses: list["SecurityEmailAddress"]
    admins: bool
    enabled: bool
    fix_failed: bool = Field(alias="fixFailed")
    fix_merged: bool = Field(alias="fixMerged")
    max_addresses: int = Field(alias="maxAddresses")
    new_problem: bool = Field(alias="newProblem")
    owners: bool
    severity: str
    weekly: bool


class SecurityFixCheck(_Model):
    """One chosen workflow job or extra command check result recorded for a dependency fix pull request."""
    check_kind: str = Field(alias="checkKind")
    finished_at: Union[str, None] = Field(default=None, alias="finishedAt")
    keel_recorded: bool = Field(alias="keelRecorded")
    name: str
    output: Union[str, None] = None
    status: str
    summary: Union[str, None] = None


class SecurityFixCheckList(_Model):
    """Chosen security-fix test results for a pull request's current head commit."""
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    is_dependency_fix: bool = Field(alias="isDependencyFix")
    items: list["SecurityFixCheck"]


class SeenBefore(_Model):
    """An earlier run that failed with an error of this one."""
    at: str
    fixed_by_pulls: list[int] = Field(alias="fixedByPulls")
    fixed_by_run: Union[int, None] = Field(default=None, alias="fixedByRun")
    message: str
    run: int
    sha: str


class SeenFailure(_Model):
    """One past failure whose error matched."""
    at: str
    branch: str
    file: Union[str, None] = None
    fixed_by: Union["SeenFix", None] = Field(default=None, alias="fixedBy")
    job: str
    line: Union[int, None] = None
    message: str
    run: int
    sha: str
    step: Union[int, None] = None
    test: Union[str, None] = None
    workflow: str


class SeenFailures(_Model):
    """Past failures that match an error text."""
    failures: list["SeenFailure"]


class SeenFix(_Model):
    """The run that went green after a failure was seen, and what landed between them."""
    note: Union[str, None] = None
    pulls: list[int]
    run: int
    sha: str


class SemanticGates(_Model):
    anti_cheat: Union["PathRuleKind", None] = Field(default=None, alias="antiCheat")
    caller_paths: list["PathRule"] = Field(alias="callerPaths")
    public_signature: Union["PathRuleKind", None] = Field(default=None, alias="publicSignature")


class SemanticGatesInput(_Model):
    """Input shape for semantic edit gates on `CaissonPolicySet`."""
    anti_cheat: Union[str, None] = Field(default=None, alias="antiCheat")
    caller_paths: Optional[list["PathRule"]] = Field(default=None, alias="callerPaths")
    public_signature: Union[str, None] = Field(default=None, alias="publicSignature")


class SemanticIndex(_Model):
    """Where a repository's semantic index stands: its definitions embedded for search by meaning."""
    bytes: int
    enabled: bool
    error: Union[str, None] = None
    indexing: bool
    units: int


class SessionStep(_Model):
    at: str
    detail: Union["SessionDetail", None] = None
    kind: "SessionKind"
    note: Union[str, None] = None
    target: str


class SeverityCounts(_Model):
    """How many of a package's problems stand at each severity."""
    critical: int
    high: int
    low: int
    medium: int
    unrated: int


class Sides(_Model):
    """A value on the old and the new side of a diff."""
    new: Union[str, None] = None
    old: Union[str, None] = None


class Sides2(_Model):
    """A value on the old and the new side of a diff."""
    new: Union["Eol", None] = None
    old: Union["Eol", None] = None


class SimilarIssue(_Model):
    number: int
    score: float
    title: str


class SimilarIssues(_Model):
    items: list["SimilarIssue"]


class Site(_Model):
    """A definition on the default branch."""
    container: Union[str, None] = None
    kind: str
    line: int
    name: str
    path: str


class SkippedFile(_Model):
    path: str
    reason: "SkipReason"


class SkippedWorkflow(_Model):
    """A workflow a path filter left out of a pull request, from `GET pulls/{n}/checks`."""
    jobs: list[str]
    path: str
    workflow: str


class SshKey(_Model):
    """An SSH key on the caller's account."""
    added: str
    fingerprint: str
    id: str
    kind: "SshKeyKind"
    last_used: Union[str, None] = Field(default=None, alias="lastUsed")
    read_only: bool = Field(alias="readOnly")
    repos: Union[list[str], None] = None
    title: str
    verified: bool


class StackEntry(_Model):
    """One pull request of `GET pulls/{n}/stack`: the tree it belongs to, root first, depth first."""
    author: str
    base: str
    branch: str
    checks: "Checks"
    depth: int
    head_sha: Union[str, None] = Field(default=None, alias="headSha")
    merge_stops: Union[list[str], None] = Field(default=None, alias="mergeStops")
    needs_restack: bool = Field(default=False, alias="needsRestack")
    number: int
    parent: Union[int, None] = None
    review: "Review"
    state: "PullState"
    title: str


class StackReviewLevel(_Model):
    """Optional per-level head SHA expectation for `pulls.stack_review`."""
    commit: str
    number: int


class StackReviewResult(_Model):
    """Result of reviewing every open pull request in a stack up to `number` in one atomic transaction."""
    reviewed: list["StackReviewedPull"]


class StackReviewedPull(_Model):
    """Per-PR outcome of `pulls.stack_review`."""
    head: str
    number: int
    verdict: "Verdict"


class StackSubmitEntry(_Model):
    """One branch entry in an atomic stack submit request (ordered bottom-to-top)."""
    base: str
    body: Optional[list[str]] = None
    branch: str
    draft: Optional[bool] = None
    title: str


class StackSubmitOutcome(_Model):
    """Per-branch outcome of `pulls.stack_submit`."""
    base: str
    branch: str
    number: int
    outcome: "StackSubmitAction"
    pull: "Pull"
    title: str


class StackSubmitResult(_Model):
    """Result of submitting a stack of pull requests in one atomic server call."""
    entries: list["StackSubmitOutcome"]


class Steered(_Model):
    """An issue `issues.next` weighed whose likely paths (its context files, and the scope of the caissons that stopped
    on its branch) are inside the scope of a live caisson on other work.
    """
    branch: str
    caisson: str
    caisson_address: Union[str, None] = Field(default=None, alias="caissonAddress")
    issue: Union[int, None] = None
    number: int
    paths: list[str]
    reason: str


class SubIssue(_Model):
    assignee: Union[str, None] = None
    milestone: Union[str, None] = None
    number: int
    owner: Union[str, None] = None
    priority: "IssuePriority"
    stage: "IssueStage"
    state: "IssueState"
    status: "IssueStatus"
    title: str


class Suggestion(_Model):
    """Another query that finds files where the one asked for found none."""
    files: int
    query: str
    ref: Union[str, None] = None
    why: str


class Suspect(_Model):
    """A landing on the default branch that a red run could blame: it changed something a failing job read."""
    pull: Union[int, None] = None
    sha: str


class SymbolChanges(_Model):
    """The definitions one in-flight change adds, removes or changes."""
    files: list[str]
    head: str
    ref: str
    skipped: list["SkippedFile"]
    symbols: list["ChangedSymbol"]


class SymbolHit(_Model):
    """A definition `search symbols` and `repo refs` found."""
    container: Union[str, None] = None
    kind: str
    language: str
    line: int
    name: str
    path: str
    text: str
    uncommitted: bool


class SymbolHit2(_Model):
    container: Union[str, None] = None
    kind: str
    language: str
    line: int
    name: str
    path: str
    text: str
    uncommitted: bool


class SymbolResults(_Model):
    """What `search symbols --json` prints, passed through whole from the server."""
    indexing: bool
    query: str
    ref: str
    symbols: list["SymbolHit"]
    took_ms: int = Field(alias="tookMs")
    truncated: bool
    unindexed: list[str]


class SymbolResults2(_Model):
    indexing: bool
    query: str
    ref: str
    symbols: list["SymbolHit2"]
    took_ms: int = Field(alias="tookMs")
    truncated: bool
    unindexed: list[str]


class SymbolRisk(_Model):
    """How much production traffic a declared symbol carries, from the org's Wake signals of the last 7 days."""
    error_rate: float = Field(alias="errorRate")
    requests: int
    share: float
    symbol: str


class SyncProgress(_Model):
    bytes: int
    objects: int
    phase: "Phase"
    phase_at: str = Field(alias="phaseAt")
    refs_done: int = Field(default=0, alias="refsDone")
    refs_total: int = Field(default=0, alias="refsTotal")
    started_at: str = Field(alias="startedAt")
    updated_at: str = Field(alias="updatedAt")


class TestChange(_Model):
    """One test whose result differs from the base run's."""
    classname: str
    job: str
    name: str
    now: Union["TestOutcome", None] = None
    was: "TestOutcome"


class TestChanges(_Model):
    """The tests that changed one way: how many, and the first of them (at most `limit`)."""
    items: list["TestChange"]
    total: int


class TestDay(_Model):
    """What results older than 90 days are kept as: one row per day, for a year."""
    day: str
    failed: int
    flaky_commits: int = Field(alias="flakyCommits")
    millis: int
    passed: int
    skipped: int


class TestFailure(_Model):
    classname: Union[str, None] = None
    detail: Union[str, None] = None
    file: Union[str, None] = None
    job: str
    kind: "TestFailureKind"
    message: Union[str, None] = None
    name: str


class TestHistory(_Model):
    """One test's history."""
    classname: str
    days: list["TestDay"]
    flaky: bool
    flaky_commits: int = Field(alias="flakyCommits")
    name: str
    results: list["TestResult"]


class TestHit(_Model):
    """One test that exercises a symbol."""
    command: Union[str, None] = None
    container: Union[str, None] = None
    language: str
    line: int
    name: str
    path: str
    uses: list[int]


class TestJob(_Model):
    """A CI job whose recorded read set holds a file with a test."""
    files: int
    job: str
    name: str
    workflow: str


class TestPackage(_Model):
    """The command that runs every test of a package or folder that holds tests found."""
    command: str
    dir: str


class TestResult(_Model):
    """One result of a test in one job of one run."""
    at: str
    branch: str
    job: str
    millis: int
    outcome: "TestOutcome"
    run: int
    run_address: Union[str, None] = Field(default=None, alias="runAddress")
    sha: str


class TestResults(_Model):
    indexing: bool
    jobs: list["TestJob"]
    more: int
    more_jobs: int = Field(alias="moreJobs")
    more_packages: int = Field(alias="morePackages")
    name: str
    packages: list["TestPackage"]
    ref: str
    tests: list["TestHit"]
    took_ms: int = Field(alias="tookMs")
    truncated: bool


class TestRun(_Model):
    """A run a comparison names."""
    basis: Union[str, None] = None
    branch: str
    run: int
    sha: str


class TestsComparison(_Model):
    """A run's test results set against the base branch's."""
    added: int
    base: Union["TestRun", None] = None
    became_skipped: "TestChanges" = Field(alias="becameSkipped")
    disappeared: "TestChanges"
    jobs_without_results: list[str] = Field(alias="jobsWithoutResults")
    narrowed: bool
    not_run: int = Field(alias="notRun")
    packages: list[str]
    reason: Union[str, None] = None
    run: int
    started_failing: "TestChanges" = Field(alias="startedFailing")
    unknown: "TestChanges"
    workflow: str


class ThreadChange(_Model):
    sha: str
    url: str


class ThreadIssue(_Model):
    """The issue a review thread became."""
    created: bool
    number: int
    thread: str


class ThreadResolution(_Model):
    """How a thread was resolved. Reopening it drops this."""
    agent: bool
    at: str
    by: str
    charter: Union[str, None] = None
    commit: Union[str, None] = None
    outcome: Union["ThreadOutcome", None] = None
    reason: Union[str, None] = None


class ThreadsResolved(_Model):
    """Result of resolving review threads in bulk on a pull request."""
    count: int
    dry_run: bool = Field(alias="dryRun")
    number: int
    threads: list[str]


class Token(_Model):
    """An access token, without its secret."""
    agent_id: Union[str, None] = Field(default=None, alias="agentId")
    branches: Union[list[str], None] = None
    client_id: Union[str, None] = Field(default=None, alias="clientId")
    client_name: Union[str, None] = Field(default=None, alias="clientName")
    created_at: str = Field(alias="createdAt")
    expires: Union[str, None] = None
    id: str
    last_used: Union[str, None] = Field(default=None, alias="lastUsed")
    name: str
    oauth_scope: Union[str, None] = Field(default=None, alias="oauthScope")
    paths: Union[list[str], None] = None
    refresh_expires: Union[str, None] = Field(default=None, alias="refreshExpires")
    repos: Union[list[str], None] = None
    scopes: list[str]
    used_by: Union[str, None] = Field(default=None, alias="usedBy")


class TokenCreated(_Model):
    """A new token and its secret, shown once."""
    secret: str
    token: "Token"


class TotpSetup(_Model):
    """What the authenticator app needs to be added to a phone."""
    otpauth_url: str = Field(alias="otpauthUrl")
    qr_svg: str = Field(alias="qrSvg")
    secret: str


class Touching(_Model):
    """The in-flight changes that touch a symbol or its callers."""
    callers: list["Site"]
    changes: list["TouchingChange"]
    clones: list["TouchingClone"] = []
    definitions: list["Site"]
    name: str
    scan: "TouchingScan"


class TouchingChange(_Model):
    """One in-flight change that touches the symbol or its callers."""
    branch: str
    by_path: bool = Field(alias="byPath")
    caisson: Union[str, None] = None
    caisson_address: Union[str, None] = Field(default=None, alias="caissonAddress")
    callers: list["ChangedSymbol"]
    direct: list["ChangedSymbol"]
    holder: str
    kind: "ChangeSource"
    leases: list[str]
    paths: list[str]
    pull: Union[int, None] = None
    title: str


class TouchingClone(_Model):
    """A person working in their own attached clone on a file that holds the symbol. Its contents are theirs alone."""
    holder: str
    paths: list[str]
    saved_at: str = Field(alias="savedAt")


class TouchingScan(_Model):
    """What one answer looked at and left out."""
    caissons: int
    callers_truncated: bool = Field(alias="callersTruncated")
    indexing: bool
    more_in_flight: bool = Field(alias="moreInFlight")
    pulls: int
    unavailable: int


class TriedBefore(_Model):
    """What `GET .../issues/tried` answers: dead ends from other issues, newest first."""
    items: list["TriedHere"]
    untrusted: str


class TriedHere(_Model):
    """One dead end an earlier issue left on paths a brief is about."""
    at: str
    number: int
    text: str


class Turn(_Model):
    """Who a review thread waits on. `web/src/lib/thread-turn.ts` is the same rule for the page."""
    agent: bool
    charter: Union[str, None] = None
    handle: str


class UndoResult(_Model):
    action: "UserAction"
    dry_run: bool = Field(alias="dryRun")
    text: str
    undone: bool


class UnionPair(_Model):
    """A pair that failed together after the default branch and each member passed separately."""
    a: str
    b: str


class UnionResult(_Model):
    """Only worktree IDs and outcomes leave the verifier. Commands and logs can contain private data."""
    broken: list[str]
    conflicts: list["UnionPair"]
    diagnostic_runs: int = Field(alias="diagnosticRuns")
    exit_code: int = Field(alias="exitCode")
    included: list[str]
    inconclusive: bool
    passed: bool
    text_conflicts: list[str] = Field(alias="textConflicts")


class UnitHit(_Model):
    """A definition found by meaning."""
    container: Union[str, None] = None
    end_line: int = Field(alias="endLine")
    kind: str
    language: str
    name: str
    path: str
    repo: str
    score: float
    signature: str
    start_line: int = Field(alias="startLine")


class UnopenedFiles(_Model):
    """The changed files no job looked at: how many, and the first of them (at most `limit`), sorted."""
    items: list[str]
    total: int


class UnopenedJob(_Model):
    """A job whose read set was consulted."""
    job: str
    run: int
    set: "JobSet"
    workflow: str


class UnrunFile(_Model):
    """The changed lines of one file that the reports list as executable and that no report shows run."""
    count: int
    lines: list["LineRange"]
    path: str


class UnrunLines(_Model):
    """The changed executable lines no report shows run: how many lines in how many files, and the first files (at most
    `limit`), sorted by path.
    """
    files: int
    items: list["UnrunFile"]
    lines: int


class UnscannedLockfile(_Model):
    """A lockfile whose packages were not checked, so its repository is not known to be clean."""
    path: str
    reason: str
    status: str


class UpgradeWindow(_Model):
    """When an organization's hosts may restart into a new drydockd: on `days` (0 Sunday to 6 Saturday), from
    `start_hour` for `duration_hours`, in UTC. A window may run past midnight.
    """
    days: list[int]
    duration_hours: int = Field(alias="durationHours")
    start_hour: int = Field(alias="startHour")


class Uploaded(_Model):
    """A stored attachment."""
    content_type: str = Field(alias="contentType")
    id: str
    name: str
    size: int
    url: str


class UsageCommand(_Model):
    """A finished command and what the sandbox used while it ran."""
    alone: bool
    command: str
    cpu_ms: Union[int, None] = Field(default=None, alias="cpuMs")
    cpu_peak_milli: Union[int, None] = Field(default=None, alias="cpuPeakMilli")
    duration_ms: Union[int, None] = Field(default=None, alias="durationMs")
    memory_peak_mb: Union[int, None] = Field(default=None, alias="memoryPeakMb")
    started_at: str = Field(alias="startedAt")


class UsageReserved(_Model):
    """How much a sandbox reserves."""
    cpu_milli: int = Field(alias="cpuMilli")
    disk_mb: int = Field(alias="diskMb")
    memory_mb: int = Field(alias="memoryMb")


class UsageSpread(_Model):
    """The mean and the highest reading over the window."""
    avg: int
    peak: int


class UserAction(_Model):
    """One row of `GET /api/me/actions`: something the caller did that `sailfork undo` can take back."""
    at: str
    id: str
    kind: str
    reason: Union[str, None] = None
    repo: Union[str, None] = None
    text: str
    undoable: bool
    undone_at: Union[str, None] = Field(default=None, alias="undoneAt")


class WaitAnswer(_Model):
    """Where a wait stands."""
    baseline: Union[tuple[str, int], None] = None
    condition: str
    detail: str
    state: str
    value: Any = None


class WaitingOn(_Model):
    """A move that is waiting, not copying and not failing."""
    kind: "WaitKind"
    source: "Forge"
    until: str


class WasteSource(_Model):
    """One ranked source of compute waste, largest monthly saving first."""
    kind: "AdviceKind"
    label: str
    repo: Union[str, None] = None
    saves_cents: int = Field(alias="savesCents")
    summary: str


class WasteSummary(_Model):
    """Spend, idle share and largest sources of waste across visible runs over the advice window."""
    by_repo: list["RepoWaste"] = Field(alias="byRepo")
    idle_seconds: int = Field(alias="idleSeconds")
    idle_share_pct: int = Field(alias="idleSharePct")
    idle_spend_cents: int = Field(alias="idleSpendCents")
    immediate_savings_cents: int = Field(default=0, alias="immediateSavingsCents")
    potential_savings_cents: int = Field(alias="potentialSavingsCents")
    top_sources: list["WasteSource"] = Field(alias="topSources")
    total_seconds: int = Field(alias="totalSeconds")
    total_spend_cents: int = Field(alias="totalSpendCents")


class Weakness(_Model):
    """A weakness class (CWE) of an advisory."""
    id: str
    name: Union[str, None] = None


class WorkspaceUnread(_Model):
    following: int
    for_you: int = Field(alias="forYou")
    handle: str


AcceptanceAction: TypeAlias = dict[str, Any]
AcceptanceState: TypeAlias = Literal["pending", "accepted", "declined", "withdrawn", "expired", "superseded"]
AddressState: TypeAlias = Union[Literal["waiting"], Literal["confirmed"]]
AdviceKind: TypeAlias = Union[Literal["smaller_memory"], Literal["smaller_vcpu"], Literal["larger_memory"], Literal["stop_idle"], Literal["checkpoint_idle"], Literal["shorter_minutes"]]
AffectedMode: TypeAlias = Literal["selective", "everything", "nothing", "unknown"]
AlertState: TypeAlias = Union[Literal["open"], Literal["fixed"], Literal["dismissed"]]
AskKind: TypeAlias = Literal["single", "multi", "text"]
AskOptionInput: TypeAlias = Union[str, "AskOptionDraft"]
AuditKind: TypeAlias = Literal["org", "member", "invite", "remind", "access", "domain", "rule", "repo", "moderation", "unknown"]
BomChange: TypeAlias = Literal["added", "removed"]
CaissonAskAnswered: TypeAlias = Union["Caisson", bool]
CaissonAskView: TypeAlias = Union["CaissonAskStatus", "CaissonAskReview"]
CaissonDependencyAction: TypeAlias = Literal["follow", "pin", "adopt", "verify", "unfollow"]
CaissonDependencyMode: TypeAlias = Literal["pinned", "notify", "follow", "verified"]
CaissonFileRead: TypeAlias = dict[str, Any]
CaissonJobKind: TypeAlias = Literal["check", "test"]
CaissonJobStatus: TypeAlias = Literal["running", "succeeded", "failed"]
CaissonLspQuestion: TypeAlias = Union[Literal["status"], Literal["definition"], Literal["references"], Literal["hover"], Literal["diagnostics"]]
CaissonLspRenamed: TypeAlias = Union["CaissonBatchResult", "CaissonLspAnswer"]
CaissonShown: TypeAlias = Union[Literal["full"], Literal["notes"]]
CaissonState: TypeAlias = Literal["editing", "waiting", "review", "merged", "stopped", "unknown"]
ChangeKind: TypeAlias = Literal["pull", "caisson"]
ChangeSource: TypeAlias = Literal["pull", "caisson"]
CheckAnnotationLevel: TypeAlias = Literal["notice", "warning", "failure"]
CheckRunConclusion: TypeAlias = Literal["success", "failure", "neutral", "cancelled", "skipped", "timed_out", "action_required"]
CheckRunStatus: TypeAlias = Literal["queued", "in_progress", "completed"]
CheckSource: TypeAlias = Literal["ci", "app"]
CheckState: TypeAlias = Literal["pass", "fail", "pending", "skipped", "cancelled"]
Checks: TypeAlias = Union[Literal["passing", "failing", "running"], Literal["none"], Literal["cancelled"]]
ChecksState: TypeAlias = Union[Literal["pass", "fail", "pending", "none"], Literal["cancelled"]]
CleanCategory: TypeAlias = Union[Literal["workspaces", "git-mirrors", "pulled-images", "runner-images", "archives"], Literal["dependency-caches"], Literal["warm-images"]]
CleanupState: TypeAlias = Literal["running", "done", "failed"]
CloseReason: TypeAlias = Literal["done", "wontDo", "duplicate"]
CloudRunEventKind: TypeAlias = Union[Literal["message"], Literal["tool"], Literal["tool_result"], Literal["state"], Literal["note"]]
CloudRunFilter: TypeAlias = Literal["active", "queued", "running", "waiting", "done", "failed", "stopped"]
CloudRunState: TypeAlias = Union[Literal["queued"], Literal["running"], Literal["waiting"], Literal["done"], Literal["failed"], Literal["stopped"]]
CloudRunWait: TypeAlias = Union[Literal["answer"], Literal["sign_in"], Literal["usage_reset"]]
CollisionDirection: TypeAlias = Union[Literal["breaks"], Literal["broken_by"]]
CommentKind: TypeAlias = Union[Literal["comment"], Literal["update"]]
CommitLog: TypeAlias = Union[list["CommitRecord"], "CommitPage"]
CompareAnswer: TypeAlias = Union["CompareView", "CompareFiles"]
ConflictKind: TypeAlias = Literal["content", "binary", "deleted", "added", "mode", "other"]
ConflictTake: TypeAlias = Literal["head", "base"]
ContextEntryKind: TypeAlias = Literal["state", "decision", "tried", "next", "question", "verified"]
ContextVisibility: TypeAlias = Literal["private", "team", "repo"]
ContributorCountState: TypeAlias = Union[Literal["ready"], Literal["counting"]]
ContributorSort: TypeAlias = Union[Literal["commits"], Literal["recent"], Literal["name"]]
CoverageState: TypeAlias = Union[Literal["known"], Literal["unknown"], Literal["off"]]
DependencyFixState: TypeAlias = Literal["ready", "waiting", "running", "failed", "pull", "closed"]
DiffSide: TypeAlias = Literal["old", "new"]
EgressPolicy: TypeAlias = Literal["outbound", "none"]
Encoding: TypeAlias = Literal["utf-16le", "utf-16be", "windows-1252"]
EntryKind: TypeAlias = Literal["symlink", "submodule"]
Eol: TypeAlias = Literal["lf", "crlf", "mixed"]
ErrorCode: TypeAlias = Literal["invalid_request", "unauthenticated", "invalid_token", "insufficient_scope", "forbidden", "not_found", "conflict", "file_changed", "idempotency_in_progress", "precondition_failed", "payload_too_large", "unsupported_media_type", "rate_limited", "internal", "unavailable", "exec_lost", "busy", "agent_policy", "agent_change_cap", "plan_required", "held_declined", "bypass_needs_person", "suspended", "blocked", "private_fork_stays_private", "private_forks_off", "private_fork_outside_org", "sso_deactivated", "sso_invite", "sso_name_taken", "sso_account_linked", "sso_expired", "disabled", "region_blocked", "reauth_required", "scope_overlap", "agent_share", "commit_running", "formatted", "not_configured"]
FileStatus: TypeAlias = Literal["added", "deleted", "modified", "renamed"]
FirstPullState: TypeAlias = Union[Literal["syncing"], Literal["waiting"], Literal["failed"]]
Forge: TypeAlias = Literal["github", "gitlab"]
GithubPullLink: TypeAlias = Union[Literal["synced"], Literal["none"], Literal["queued"], Literal["blocked"], Literal["failed"]]
GithubPullState: TypeAlias = Literal["open", "closed", "merged"]
GrepMode: TypeAlias = Union[Literal["content"], Literal["files"], Literal["count"]]
HandoffKind: TypeAlias = Union[Literal["held"], Literal["review"], Literal["ask"]]
HeldRequestKind: TypeAlias = Literal["merge", "preview", "caissonwrite", "unknown"]
HeldVerb: TypeAlias = Literal["write", "delete", "unknown"]
HideReason: TypeAlias = Literal["spam", "abuse", "offTopic", "outdated", "resolved"]
Host: TypeAlias = Literal["github", "gitlab", "bitbucket", "codeberg", "git"]
HostIsolation: TypeAlias = Literal["gvisor", "container"]
InsightPeriod: TypeAlias = Union[Literal["24h", "7d", "30d"], Literal["last"]]
InsightResult: TypeAlias = Union[Literal["landed"], Literal["moving"], Literal["waiting"], Literal["dropped"]]
InsightSort: TypeAlias = Literal["newest", "slowest", "tries", "failed", "machine"]
InsightWaitKind: TypeAlias = Literal["question", "approval", "review"]
IssueEstimate: TypeAlias = Literal[1, 2, 3, 5, 8]
IssuePriority: TypeAlias = Literal["urgent", "high", "medium", "low", "none"]
IssueStage: TypeAlias = Literal["reported", "triaged", "fixing", "review"]
IssueState: TypeAlias = Literal["open", "closed"]
IssueStatus: TypeAlias = Literal["triage", "ready", "in_progress", "in_review", "done", "canceled", "duplicate"]
ItemRef: TypeAlias = Union[int, str]
JobSet: TypeAlias = Union[Literal["recorded"], Literal["running"], Literal["missing"], Literal["unreadable"], Literal["whole_tree"], Literal["older"]]
LeaseKind: TypeAlias = Union[Literal["leases"], Literal["changes"]]
LineKind: TypeAlias = Literal["add", "del", "ctx"]
LiveActivityTokenKind: TypeAlias = Union[Literal["push_to_start"], Literal["activity"]]
LookKind: TypeAlias = Union[Literal["read"], Literal["search"]]
MergeGateState: TypeAlias = Literal["ok", "wait", "block"]
MergeMethod: TypeAlias = Literal["merge", "squash", "rebase", "fast-forward"]
MergeMethodSetting: TypeAlias = Literal["merge", "squash", "rebase", "fast-forward", "default"]
MilestoneIssueState: TypeAlias = Union[Literal["ready"], Literal["blocked"], Literal["active"], Literal["done"], Literal["failed"], Literal["stopped"], Literal["skipped"], Literal["closed"]]
MilestonePause: TypeAlias = Union[Literal["person"], Literal["failures"], Literal["sign_in"], Literal["usage_reset"]]
MilestoneRunFilter: TypeAlias = Union[Literal["ended"], Literal["active"]]
MilestoneRunState: TypeAlias = Union[Literal["running"], Literal["paused"], Literal["done"], Literal["stopped"]]
MilestoneSkip: TypeAlias = Union[Literal["parent"], Literal["held"], Literal["has_pull"], Literal["blocker"], Literal["blocker_failed"], Literal["separate_pulls"], Literal["refused"]]
MilestoneState: TypeAlias = Literal["open", "closed"]
MyCaissonFilter: TypeAlias = Union[Literal["editing", "review", "merged", "stopped"], Literal["live"], Literal["finished"], Literal["waiting"]]
MyIssueFilter: TypeAlias = Union[Literal["assigned"], Literal["created"], Literal["mentioned"], Literal["involved"]]
MyPullFilter: TypeAlias = Union[Literal["review-requested"], Literal["authored"], Literal["assigned"], Literal["involved"]]
MyRunFilter: TypeAlias = Union[Literal["queued", "running", "waiting", "pass", "fail", "cancelled"], Literal["active"], Literal["finished"]]
MyRunState: TypeAlias = Literal["queued", "running", "waiting", "pass", "fail", "cancelled"]
MyRunTriggerKind: TypeAlias = Literal["push", "pull", "schedule", "dispatch"]
NeedsChecks: TypeAlias = Literal["none", "passing", "failing", "running", "cancelled"]
NeedsHeldKind: TypeAlias = Union[Literal["merge"], Literal["preview"], Literal["caisson"]]
NeedsKind: TypeAlias = Literal["held", "asks", "reviews", "failedRuns", "readyToMerge"]
NeedsReview: TypeAlias = Literal["none", "requested", "approved", "changes"]
NoContent: TypeAlias = None
Opener: TypeAlias = dict[str, Any]
OrgMovePhase: TypeAlias = Union[Literal["copy"], Literal["rehearse"], Literal["switched"], Literal["settled"]]
OrgMoveStage: TypeAlias = Union[Literal["scan"], Literal["plan"], Literal["copy"], Literal["ready"], Literal["switched"], Literal["settled"]]
OrgMoveState: TypeAlias = Union[Literal["done"], Literal["working"], Literal["retry"], Literal["human"]]
OriginalHow: TypeAlias = Union[Literal["mirror"], Literal["copy"], Literal["named"]]
OriginalState: TypeAlias = Union[Literal["following", "paused"], Literal["retrying"]]
OwnerKind: TypeAlias = Literal["user", "org"]
PatchRunState: TypeAlias = Literal["running", "done", "failed"]
PathRuleKind: TypeAlias = Literal["ask", "never", "unknown"]
Phase: TypeAlias = Literal["listing", "negotiating", "receiving", "indexing", "updating"]
PreviewAudience: TypeAlias = Literal["link", "unknown"]
ProofSource: TypeAlias = dict[str, Any]
ProofState: TypeAlias = Union[Literal["verified"], Literal["none"]]
PullPatchState: TypeAlias = Literal["open", "draft", "closed"]
PullState: TypeAlias = Union[Literal["open", "draft", "merged"], Literal["closed"]]
PushEnvironment: TypeAlias = Literal["sandbox", "production"]
RawBytes: TypeAlias = str
ReactionKind: TypeAlias = Literal["+1", "-1", "laugh", "hooray", "confused", "heart", "rocket", "eyes"]
RelatedKind: TypeAlias = Literal["issue", "pull"]
RepoAccess: TypeAlias = Literal["read", "write", "admin"]
RepoObjectFormat: TypeAlias = Literal["sha1", "sha256"]
RepoVisibility: TypeAlias = Literal["public", "private"]
Review: TypeAlias = Literal["none", "requested", "approved", "changes"]
ReviewRequirement: TypeAlias = Literal["off", "agent", "independent", "unknown"]
ReviewerKind: TypeAlias = Literal["user", "team"]
ReviewerState: TypeAlias = Union[Literal["approved", "changes"], Literal["requested"], Literal["commented"], Literal["stale"]]
RiskFactor: TypeAlias = Union[Literal["sensitive_paths"], Literal["symbol_churn"], Literal["collisions"], Literal["verified_rename"]]
RunAgent: TypeAlias = Literal["claude", "codex"]
RunAgentState: TypeAlias = Union[Literal["setting_up", "setup_failed", "ready"], Literal["needs_sign_in"], Literal["needs_trust"]]
RunCredentialKind: TypeAlias = Literal["api_key"]
RunMachineState: TypeAlias = Union[Literal["none"], Literal["starting"], Literal["running"], Literal["removing"]]
SandboxClass: TypeAlias = Union[Literal["guaranteed"], Literal["borrow"]]
SandboxKind: TypeAlias = Union[Literal["agent", "ci"], Literal["bake"]]
SandboxNetwork: TypeAlias = Literal["outbound", "none", "registry", "unknown"]
SandboxSizeMode: TypeAlias = Literal["auto"]
SandboxState: TypeAlias = Literal["queued", "leased", "starting", "running", "lost", "stopped", "failed", "unknown"]
SandboxTokenMode: TypeAlias = Union[Literal["inherit"], Literal["relay"]]
ScanState: TypeAlias = Union[Literal["pending"], Literal["scanned"], Literal["behind"], Literal["failed"]]
ScopeOverlapRule: TypeAlias = Literal["warn", "refuse", "unknown"]
SearchMode: TypeAlias = Union[Literal["name"], Literal["text"], Literal["semantic"], Literal["hybrid"]]
SearchTool: TypeAlias = Literal["grep", "glob", "ast-grep", "symbols", "references", "unknown"]
SessionDetail: TypeAlias = Union["RunDetail", "SearchDetail", "HeldDetail"]
SessionKind: TypeAlias = Literal["open", "read", "edit", "commit", "pull", "ask", "stop", "merge", "run", "search", "unknown"]
SideSet: TypeAlias = Literal["old", "new", "both"]
SignatureKind: TypeAlias = Literal["ssh", "gpg", "server"]
SinceState: TypeAlias = Union[Literal["compared"], Literal["not_reviewed"], Literal["gone"], Literal["too_large"]]
SkipReason: TypeAlias = Union[Literal["binary"], Literal["too_large"], Literal["too_many"], Literal["missing"]]
SshKeyKind: TypeAlias = Literal["auth", "signing"]
StackSubmitAction: TypeAlias = Literal["created", "updated", "unchanged"]
Standing: TypeAlias = Union[Literal["holds"], Literal["stale"], Literal["unknown"]]
StandingMerge: TypeAlias = Union[Literal["clean"], Literal["conflict"], Literal["landed"], Literal["unknown"]]
SuggestionReason: TypeAlias = Literal["out_of_memory", "out_of_memory_at_limit", "idle", "checkpoint_idle", "smaller_memory", "smaller_vcpu", "shorter_minutes"]
Surface: TypeAlias = Literal["cli", "mcp"]
SymbolChange: TypeAlias = Union[Literal["added"], Literal["removed"], Literal["changed"]]
TestFailureKind: TypeAlias = Literal["failure", "error", "unknown"]
TestOutcome: TypeAlias = Union[Literal["passed", "failed", "skipped"], Literal["errored"]]
ThreadOutcome: TypeAlias = Union[Literal["fixed"], Literal["not_a_bug"], Literal["wont_fix"]]
ThreadResolveFilter: TypeAlias = Union[Literal["all"], Literal["mine"]]
ThreadsShown: TypeAlias = Union[Literal["all"], Literal["index"]]
TouchingState: TypeAlias = Union[Literal["all"], Literal["open"], Literal["merged"]]
TransferStatus: TypeAlias = Literal["pending", "received", "stopped", "unresolved"]
UnopenedState: TypeAlias = Union[Literal["known"], Literal["unknown"], Literal["off"]]
UsageResolution: TypeAlias = Union[Literal["sample"], Literal["hour"]]
Verdict: TypeAlias = Literal["approve", "changes", "comment"]
VerificationState: TypeAlias = Literal["verified", "partially_verified", "unverified", "unsigned"]
Visibility: TypeAlias = Literal["public", "private"]
WaitKind: TypeAlias = Literal["rate-limit"]
WaitTarget: TypeAlias = dict[str, Any]


for _model in (AcceptanceChange, Advice, AdviceEvidence, AdvisoryDetail, AdvisoryReference, AffectedRange, AffectedStep, AgentTrackingState, Annotation, ApiError, Artifacts, AskOptionDraft, AttachedForked, AttachedWorktree, AttachedWorktrees, AttentionRow, Attestation, AttestationLog, AttestationSignature, AuditEvent, AuditPage, AutoConnectSettings, AutoMerge, AutoMergeProbe, AutoMergeProbeRun, AvatarSet, BatchItem, BranchRestoreOutcome, BranchRestoreSpec, BranchUpdated, BranchesRestored, BriefCode, BriefComment, BriefThread, Caisson, CaissonAffected, CaissonAsk, CaissonAskReview, CaissonAskStatus, CaissonAstMatch, CaissonAstMatches, CaissonBase, CaissonBashResult, CaissonBatchResult, CaissonCancelled, CaissonChange, CaissonChangeRequest, CaissonChanged, CaissonCheckStep, CaissonChecked, CaissonCommitted, CaissonCompared, CaissonDelta, CaissonDependenciesStatus, CaissonDependency, CaissonDependencyEvent, CaissonEdit, CaissonFilesRead, CaissonGlob, CaissonGrep, CaissonGrepCount, CaissonGrepLine, CaissonGrepMatch, CaissonIntended, CaissonJob, CaissonLocated, CaissonLooked, CaissonLspAnswer, CaissonLspPlace, CaissonLspProgress, CaissonLspStopped, CaissonNotes, CaissonOidEntry, CaissonOidsResult, CaissonPage, CaissonPolicy, CaissonPreviewed, CaissonPull, CaissonRefused, CaissonReview, CaissonReviewStatus, CaissonRow, CaissonSandbox, CaissonScoped, CaissonSeriesApplied, CaissonShipped, CaissonStats, CaissonTestOutputFile, CaissonTestOutputs, CaissonTested, CaissonUnsaved, CaissonUpstreamInput, Capacity, ChangedSymbol, Charter, CharterCreated, CharterEnded, Check, CheckAnnotation, CheckRun, CheckRunAction, CheckRunApp, CheckRunBody, CheckRunButton, CheckRunList, CheckRunText, CheckStanding, CheckStep, ChecksCoverage, ChecksTests, ChecksUnopened, Claim, CleanFailure, CleanedCategory, CloneDefaults, CloneDefaultsEdit, CloudRun, CloudRunBatchAnswer, CloudRunBatchError, CloudRunBatchItem, CloudRunBatchStarted, CloudRunEvent, CloudRunEvents, CloudRunPage, CodeLine, CodeSnippet, Collision, CollisionPeer, CollisionScan, Collisions, CommentProof, CommitContinues, CommitPage, CommitRecord, CommitSigner, CommitVerification, CommitView, CompareFiles, CompareView, ConflictFile, ConflictResolution, ConflictSide, ContextEntry, ContractBreak, Contributor, ContributorCount, ContributorPage, ContributorSource, CreatedIssue, Delegate, DelegateAsk, DelegateRequest, DelegatedRuntimeUsage, DelegatedSandbox, DeletionScheduled, DepChange, DependencyAlert, DependencyAlertPage, DependencyFix, DependencyFixPage, DependencyPackage, DependencyPackagePage, DependencyProblem, DependencyRescanStatus, DeployApproved, DeployRejected, DiffHunk, DiffLine, DiffTotals, DrydockHost, DrydockHostCleanup, DrydockHostSettings, DrydockHostUsage, EnvAuthorization, EnvAuthorizations, EnvChain, EnvChainEntry, EnvCloud, EnvDeviceRequest, EnvFile, EnvFileWrite, EnvFiles, EnvKeys, EnvKeysFile, EnvLog, EnvLogEntry, EnvPendingRemoval, EnvPerson, EnvRekeyFile, EnvRepo, EnvSigned, ErrorLocation, Event, EventPage, EventSubscription, FailedStep, FeedbackReceipt, FileDiff, FileHit, FindingResolution, FirstPull, FolderCount, GithubInstallUrl, GithubInstallation, GithubMark, GithubMarks, GithubPullSettings, GithubPullStatus, GithubRepo, GpgKey, GpgKeyEmail, HandedOver, HandedTo, Held, HeldCaisson, HeldDecided, HeldDetail, HeldListing, HeldPerson, HeldPreview, HeldRequest, Hidden, HitDefinition, HostFlags, HostPatches, Inbox, InboxCode, InboxCounts, InboxItem, InboxVia, InsightBefore, InsightCode, InsightConflict, InsightEffort, InsightFile, InsightFlaky, InsightFlow, InsightHeld, InsightOutcome, InsightRisk, InsightSlice, InsightStages, InsightTool, InsightWait, InsightWorker, Issue, IssueAcceptance, IssueAsk, IssueAskAnswer, IssueAskOption, IssueComment, IssueContext, IssueDetail, IssueEvent, IssueHandoff, IssueListItem, IssuePage, IssuePullSummary, IssueShipped, IssueStartRun, IssueStarted, ItemUpstream, JobSandbox, KeptStep, KeyProof, Label, LabelItem, LabelList, LeaseConflict, Ledger, LedgerCheck, LedgerIntent, LedgerOperation, LedgerProof, LedgerResidue, LfsObject, LineRange, LiveActivityToken, Look, MeAgent, MeUpdated, MeView, MergeAttention, MergeGateItem, Mergeable, Milestone, MilestoneBoard, MilestoneCounts, MilestoneHandoff, MilestoneIssue, MilestoneIssueRun, MilestoneItem, MilestoneList, MilestoneRun, MilestoneRunPage, Mute, MuteList, MyCaisson, MyCaissonCounts, MyCaissonPage, MyCaissonStep, MyIssue, MyIssuePage, MyIssuePageItem, MyIssues, MyPull, MyPullPage, MyRun, MyRunCount, MyRunCounts, MyRunFailedStep, MyRunGate, MyRunPage, MyRunProgress, MyRunTrigger, NameDefinition, NeedsAsk, NeedsHeld, NeedsHeldAgent, NeedsHeldWrite, NeedsLater, NeedsPull, NeedsPullStats, NeedsRun, NeedsYou, NeedsYouCounts, NextIssue, NotInReport, NotesEdit, NotesRun, OnboardFacts, OnboardInvite, OnboardMove, OnboardOrg, OnboardRepo, OpenedJob, OrgAttachedClone, OrgAttachedClones, OrgDependencyAlertPage, OrgMove, OrgMoveCounts, OrgMoveHandoff, OrgMoveInvites, OrgMoveLimits, OrgMoveList, OrgMovePerson, OrgMovePersonPage, OrgMoveQuestion, OrgMoveRehearsal, OrgMoveRepo, OrgMoveRepoPage, OrgMoveSentTo, OrgMoveSummary, OrgMoveSwitch, OrgMoveUnread, OrgMoveWaiting, OrgMoveWave, OrgSecurityFixBatch, OrgSecurityFixFailure, OrgSecurityFixItem, OrgSecurityFixRepo, OrgSecurityFixRepoList, OrgSecurityFixRepoResult, OrgSecurityFixSettings, OrgSecurityFixesResult, Original, Overlap, PairBreak, PairConflict, PairConflicts, PatchComponent, PatchRun, PathHit, PathOwners, PathRequirement, PathRule, Proof, Pull, PullApprovals, PullCaisson, PullChecks, PullComment, PullCommit, PullConflicts, PullCoverage, PullDetail, PullDiff, PullFeedback, PullFile, PullHeldWrite, PullItems, PullMerge, PullMigration, PullMissingApproval, PullOwner, PullPage, PullReviewer, PullRisk, PullRiskReason, PullSince, PullStanding, PullTeamReview, PullTests, PullThread, PullThreadCount, PullUnopened, PushDevice, PushSettings, QueueBatch, QueueBisect, QueueDropped, QueueEntry, QueueStatus, Reaction, RecoveryCodeList, RecoveryCost, RecoveryJob, RecoveryPlan, RecoveryStats, RecoveryTotals, RefHit, RefHit2, RefResults, RefResults2, RefSite, Regeneration, RelatedItem, RelatedLink, RelatedWork, ReleaseAsset, RepoHit, RepoIcon, RepoInfo, RepoInsightsAnswer, RepoNote, RepoNoteLimits, RepoNotes, RepoOriginalAnswer, RepoSecurityFixSettings, RepoWaste, ResolvedDecision, ResolvedGithub, ResolvedPerson, RestoredJob, ReviewChange, ReviewComment, ReviewCoverage, ReviewFinding, ReviewFindingInput, ReviewPacket, ReviewReads, ReviewRisk, ReviewSince, ReviewSinceFinding, ReviewTarget, Risk, RiskReason, Rollup, Run, RunAgentCredential, RunArtifact, RunCancelled, RunClaim, RunDetail, RunEvent, RunFailures, RunGate, RunId, RunJob, RunLogPage, RunLogs, RunMachine, RunMachineAgent, RunStep, RunStepLog, RunSuspects, RunTests, RunWait, Runs, Sandbox, SandboxAdvice, SandboxBackground, SandboxCaisson, SandboxCheckout, SandboxExecResult, SandboxHostLoad, SandboxHostPage, SandboxHostRef, SandboxIdle, SandboxOrigin, SandboxPage, SandboxPeak, SandboxProcess, SandboxProcessList, SandboxProcessesKilled, SandboxRecentPeak, SandboxService, SandboxServiceList, SandboxServiceLogs, SandboxSettings, SandboxSize, SandboxSizing, SandboxSuggestion, SandboxUsage, SandboxUsageProcess, SandboxUsageSample, SandboxUsageSummary, SandboxWait, ScanStatus, ScopeOverlap, SearchDetail, SearchResults, SearchSample, SearchSummary, SecurityEmailAddress, SecurityEmailSettings, SecurityFixCheck, SecurityFixCheckList, SeenBefore, SeenFailure, SeenFailures, SeenFix, SemanticGates, SemanticGatesInput, SemanticIndex, SessionStep, SeverityCounts, Sides, Sides2, SimilarIssue, SimilarIssues, Site, SkippedFile, SkippedWorkflow, SshKey, StackEntry, StackReviewLevel, StackReviewResult, StackReviewedPull, StackSubmitEntry, StackSubmitOutcome, StackSubmitResult, Steered, SubIssue, Suggestion, Suspect, SymbolChanges, SymbolHit, SymbolHit2, SymbolResults, SymbolResults2, SymbolRisk, SyncProgress, TestChange, TestChanges, TestDay, TestFailure, TestHistory, TestHit, TestJob, TestPackage, TestResult, TestResults, TestRun, TestsComparison, ThreadChange, ThreadIssue, ThreadResolution, ThreadsResolved, Token, TokenCreated, TotpSetup, Touching, TouchingChange, TouchingClone, TouchingScan, TriedBefore, TriedHere, Turn, UndoResult, UnionPair, UnionResult, UnitHit, UnopenedFiles, UnopenedJob, UnrunFile, UnrunLines, UnscannedLockfile, UpgradeWindow, Uploaded, UsageCommand, UsageReserved, UsageSpread, UserAction, WaitAnswer, WaitingOn, WasteSource, WasteSummary, Weakness, WorkspaceUnread,):
    _model.model_rebuild()
