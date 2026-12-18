"""Queue report: the jobs a node daemon sees in its cluster's scheduler queue (D23 Pending)."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from ..compat import StrEnum
from .compute import ENV_ALLOWLIST
from .enrollment import ClusterEvidence, check_ip_address

#: A queue report names at most this many jobs; only jobs carrying an allowlisted run key are sent.
MAX_QUEUED_JOBS = 1_000
#: How often a daemon reads its queue and sends what it saw.
QUEUE_INTERVAL_SECONDS = 30
#: A machine list (T7) names at most this many machines, this many per page: a page of the longest allowed
#: fields stays under MAX_REPORT_BYTES. A daemon resends its scheduler's list this often.
MAX_LISTED_MACHINES = 10_000
MACHINES_PER_PAGE = 100
MAX_MACHINE_PAGES = MAX_LISTED_MACHINES // MACHINES_PER_PAGE
MACHINE_LIST_INTERVAL_SECONDS = 600
#: `QueuedJob.assigned_to` is at most this long (a Kubernetes node name's limit).
MAX_ASSIGNED_TO_CHARS = 253
#: A job's scheduler words (task name, user, infra, schedule state) are at most this long; the reader cuts longer.
MAX_JOB_DETAIL_CHARS = 256
#: SkyPilot's job priority range (`sky.skylet.constants` MIN_PRIORITY / MAX_PRIORITY, 0.14.3).
MIN_JOB_PRIORITY = -1000
MAX_JOB_PRIORITY = 1000
#: A machine hold's who (a person, a Slurm `user@host`) and why, at most this many characters; the reader cuts
#: longer. Small enough that a page of them all JSON-escaped (`&` is 6 bytes in Go) stays under MAX_REPORT_BYTES.
MAX_HOLD_BY_CHARS = 128
MAX_HOLD_REASON_CHARS = 128
#: A reader's scope names at most this many workspaces or namespaces.
MAX_SCOPE_NAMES = 256

#: A Kubernetes namespace and pod name are at most this long (a DNS label, a DNS subdomain).
MAX_NAMESPACE_CHARS = 63
MAX_POD_NAME_CHARS = 253
#: An ended job's exit code: a process's own (0-255; 128+N is signal N).
MAX_EXIT_CODE = 255
#: `QueuedJob.process_job_id` is at most this long (Ray's hex job id is 8 characters).
MAX_PROCESS_JOB_ID_CHARS = 64

#: Recoveries and accelerator counts stop here (stored as Postgres INTEGER / JSON numbers).
MAX_JOB_COUNT = 1_000_000


def _check_no_nul(value: str) -> str:
    # Postgres TEXT and JSONB cannot hold NUL: one would fail the whole report's write, not just this field.
    if "\x00" in value:
        raise ValueError("NUL is not allowed")
    return value


_NoNul = AfterValidator(_check_no_nul)
_DetailText = Annotated[str, StringConstraints(max_length=MAX_JOB_DETAIL_CHARS), _NoNul]
_WordText = Annotated[str, StringConstraints(max_length=64), _NoNul]
_AcceleratorName = Annotated[str, StringConstraints(min_length=1, max_length=64), _NoNul]
#: Finite only: the store writes it as JSON.
_AcceleratorCount = Annotated[float, Field(ge=0, le=MAX_JOB_COUNT, allow_inf_nan=False)]
_ScopeName = Annotated[str, StringConstraints(min_length=1, max_length=253), _NoNul]


class SchedulerKind(StrEnum):
    """The scheduler whose queue a report reads. Each has one variant in `app/compute/queues/schedulers/`."""

    SLURM = "slurm"
    KUBERNETES = "kubernetes"
    SKYPILOT = "skypilot"
    #: A Ray cluster's job list, read from its head node's dashboard API (Jobs API and state API).
    RAY = "ray"


class QueuedJob(BaseModel):
    """One job as its scheduler lists it. `state` is the scheduler's own word (`PENDING`, `Pending`,
    `CANCELLED`); the server's variant for that scheduler reads it, so a new word needs no daemon release."""

    model_config = ConfigDict(extra="forbid")

    job_id: str = Field(min_length=1, max_length=128)
    state: str = Field(min_length=1, max_length=64)
    #: Why it waits, as the scheduler says (`Resources`, `Priority`, `Unschedulable`).
    reason: str | None = Field(default=None, max_length=256)
    submitted_at: datetime | None = None
    #: The job's launch environment, allowlisted keys only: `PROBE_RUN_ID` names its run.
    env: dict[str, str] = Field(default_factory=dict)
    #: The machine the scheduler says a still-waiting job is bound to, in its own words (Kubernetes
    #: `spec.nodeName`, a Slurm hostlist like `gpu[01-04]`); the reader cuts longer ones. None: it named none.
    assigned_to: str | None = Field(default=None, max_length=MAX_ASSIGNED_TO_CHARS)
    #: The job's task, for a scheduler whose job holds several (a SkyPilot pipeline or job group: one run per
    #: task, D1). None: a single-task job, or a reader older than tasks.
    task_id: int | None = Field(default=None, ge=0, le=MAX_JOB_COUNT)
    #: The scheduler's details, each None when it gave none (Slurm and Kubernetes give none today; SkyPilot's
    #: managed-job record names each). Shown as the scheduler words them.
    task_name: _DetailText | None = None
    user_name: _DetailText | None = None
    #: Where it runs, in the scheduler's words (`Kubernetes/my-ctx`, `GCP/us-central1`).
    infra: _DetailText | None = None
    #: Accelerator name -> count asked for; SkyPilot allows fractions (`{"L4": 0.5}`).
    accelerators: dict[_AcceleratorName, _AcceleratorCount] | None = Field(
        default=None, max_length=16
    )
    #: Times the scheduler moved it to new machines (a spot preemption, a controller restart), and the last.
    recovery_count: int | None = Field(default=None, ge=0, le=MAX_JOB_COUNT)
    last_recovered_at: datetime | None = None
    #: When the scheduler says it ended.
    end_at: datetime | None = None
    #: The scheduler's own placement word (SkyPilot `ManagedJobScheduleState`: `WAITING`, `LAUNCHING`, `ALIVE`).
    schedule_state: _WordText | None = None
    priority: int | None = Field(default=None, ge=MIN_JOB_PRIORITY, le=MAX_JOB_PRIORITY)
    #: How the job's work ended, as the scheduler saw it (D10; Kubernetes: a terminated pod's container state, its
    #: finish in `end_at`). `exit_reason` is the scheduler's word (`OOMKilled`, `Error`, `Evicted`); each None
    #: when it gave none. Its run's exit, `source: cluster`, once the queue ends the silent run (`ends.py`).
    exit_code: int | None = Field(default=None, ge=0, le=MAX_EXIT_CODE)
    exit_reason: _WordText | None = None
    #: The pod, for a job sent without a run id (D10): the server finds its run by the pod its writer beat named
    #: (`run_writers` pod_uid = `job_id`, else namespace and name). None: not a Kubernetes pod.
    k8s_namespace: Annotated[str, StringConstraints(max_length=MAX_NAMESPACE_CHARS), _NoNul] | None = None
    pod_name: Annotated[str, StringConstraints(max_length=MAX_POD_NAME_CHARS), _NoNul] | None = None
    #: The id the job's own processes carry when `job_id` is another one (Ray: the hex job id its workers see as
    #: `RAY_JOB_ID`, beside `job_id` = its submission id). The occupancy join ties a GPU process to the job by it
    #: (`MatchRule.RAY`). None: the scheduler names none, or the job has not started a process yet.
    process_job_id: (
        Annotated[str, StringConstraints(min_length=1, max_length=MAX_PROCESS_JOB_ID_CHARS), _NoNul] | None
    ) = None

    @field_validator("env")
    @classmethod
    def check_env_allowlisted(cls, value: dict[str, str]) -> dict[str, str]:
        unknown = sorted(set(value) - ENV_ALLOWLIST)
        if unknown:
            raise ValueError(f"environment keys outside the allowlist: {unknown}")
        return value


class MachineHold(BaseModel):
    """Why the scheduler keeps new work off a machine, as it says itself: Probe's own taint
    `probe.ai/disabled=<by>:NoSchedule` or Slurm drain reason (`is_probe`), or anyone else's hold (a plain
    cordon, a taint that keeps work off, a Slurm drain or down). The scheduler is the one owner; Probe keeps
    no hold of its own (app/compute/DESIGN.md "Holds")."""

    model_config = ConfigDict(extra="forbid")

    #: Who held it, in the scheduler's words. None: it names no one (a plain cordon).
    by: Annotated[str, StringConstraints(max_length=MAX_HOLD_BY_CHARS), _NoNul] | None = None
    #: Why (a Slurm reason, a taint's key and value). None: it gives none.
    reason: Annotated[str, StringConstraints(max_length=MAX_HOLD_REASON_CHARS), _NoNul] | None = None
    #: Since when, if the scheduler says (a taint's `timeAdded`, Slurm's reason time), with its offset.
    since: AwareDatetime | None = None
    #: True only for Probe's own taint or drain reason: `probe compute enable` lifts only those.
    is_probe: bool


class ListedMachine(BaseModel):
    """One machine as its scheduler lists it (a Kubernetes node, a Slurm node): a machine Probe expects
    before probe-node reports from it. Spot and burst machines are never listed."""

    model_config = ConfigDict(extra="forbid")

    #: The scheduler's name for it (the Kubernetes node name, the Slurm NodeName).
    name: str = Field(min_length=1, max_length=253)
    #: The provider's instance id when the scheduler knows it (the last part of a Kubernetes providerID).
    instance_id: str | None = Field(default=None, max_length=128)
    gpu_count: int | None = Field(default=None, ge=0, le=1024)
    gpu_model: str | None = Field(default=None, max_length=128)
    #: The scheduler keeps new work off it. None: it does not, or the reader predates holds (the server stores
    #: what each listing says, so None clears an earlier hold).
    held: MachineHold | None = None
    #: The address the scheduler knows it by, when that is how it names machines (Ray's `node_ip`): the node whose
    #: `NodeInventory.ip_addresses` alone holds it is the machine's.
    ip_address: str | None = None

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, value: str | None) -> str | None:
        return None if value is None else check_ip_address(value)


class EndedMachine(BaseModel):
    """A machine the scheduler lists as ended (Ray: a node `DEAD` in its state API), with the scheduler's own word
    for why (Ray's `NodeDeathInfo.Reason`). The server's scheduler variant reads which words are a release on purpose
    (an autoscaler scale-down, a drain): such a machine's node reads `released` when it goes quiet, not `silent`."""

    model_config = ConfigDict(extra="forbid")

    #: The scheduler's name for it, as in `ListedMachine.name`.
    name: str = Field(min_length=1, max_length=253)
    ip_address: str | None = None
    #: Why it ended, in the scheduler's word (`EXPECTED_TERMINATION`, `AUTOSCALER_DRAIN_IDLE`, ...).
    reason: Annotated[_WordText, StringConstraints(min_length=1)]
    #: When it ended, by the scheduler's clock.
    ended_at: AwareDatetime

    @field_validator("ip_address")
    @classmethod
    def check_ip(cls, value: str | None) -> str | None:
        return None if value is None else check_ip_address(value)


class MachineList(BaseModel):
    """One page of a scheduler's whole machine list (T7). The pages of one listing share `listing_id`; once
    every page has landed, the cluster's machines the listing did not name are marked gone (never deleted)."""

    model_config = ConfigDict(extra="forbid")

    listing_id: str = Field(min_length=1, max_length=64)
    page: int = Field(ge=0)
    page_count: int = Field(ge=1, le=MAX_MACHINE_PAGES)
    #: Machines in the whole listing, every page together.
    total: int = Field(ge=0, le=MAX_LISTED_MACHINES)
    machines: list[ListedMachine] = Field(default_factory=list, max_length=MACHINES_PER_PAGE)
    #: Whose machines these are. None on a queue report: the reporting node's own cluster. `probe compute
    #: connect` always names it; SkyPilot's reader (T5) names each SkyPilot cluster it started here.
    cluster: ClusterEvidence | None = None
    #: Machines the scheduler lists as ended lately (Ray's reader: nodes dead within the last hour, on the first
    #: page). Not part of the listing (`total` never counts them). Empty: none, or a reader that sends none.
    ended: list[EndedMachine] = Field(default_factory=list, max_length=MACHINES_PER_PAGE)

    @model_validator(mode="after")
    def check_page_in_range(self) -> MachineList:
        if self.page >= self.page_count:
            raise ValueError("page must be below page_count")
        return self


class ReaderScope(BaseModel):
    """What a reader can see of its scheduler (D6), so an empty queue reads as empty only where it looked. A
    list None: the scheduler has no such part, or the reader sees all of it (a cluster-wide Kubernetes reader)."""

    model_config = ConfigDict(extra="forbid")

    #: SkyPilot workspaces the reader's identity lists jobs of.
    workspaces: list[_ScopeName] | None = Field(default=None, max_length=MAX_SCOPE_NAMES)
    #: Kubernetes namespaces it reads (`queue.namespaces`).
    namespaces: list[_ScopeName] | None = Field(default=None, max_length=MAX_SCOPE_NAMES)


class PolicyHealth(BaseModel):
    """The SkyPilot admin policy's latest link outcome (D7), from the status file it writes beside the API
    server. `outcome` is the policy's own word (`linked`, `no_project`, `unknown_project`, `foreign_run`,
    `probe_unreachable`, `key_refused`), shown as it says it, so a new word needs no daemon or server release."""

    model_config = ConfigDict(extra="forbid")

    outcome: Annotated[_WordText, StringConstraints(min_length=1)]
    #: When the policy last wrote it. With its zone: it is stored as JSON and read back as written.
    outcome_at: AwareDatetime | None = None
    #: The policy's one-line why (the HTTP status Probe answered, the project it could not find).
    detail: _DetailText | None = None


class QueueReportIn(BaseModel):
    """`POST /v1/nodes/{node_id}/queue`, by the node credential: every job of one scheduler that names a
    run, waiting or just ended. A job absent from a report is not evidence of anything. A daemon that can
    list its scheduler's machines sends them as `machine_list` pages (with no jobs) every
    MACHINE_LIST_INTERVAL_SECONDS."""

    model_config = ConfigDict(extra="forbid")

    scheduler: SchedulerKind
    sent_at: datetime
    jobs: list[QueuedJob] = Field(default_factory=list, max_length=MAX_QUEUED_JOBS)
    machine_list: MachineList | None = None
    #: The daemon left jobs out (the MAX_QUEUED_JOBS cap, or to fit MAX_REPORT_BYTES): this read is incomplete.
    truncated: bool = False
    #: What the reader can see (D6). None: it did not say (a daemon older than scope).
    scope: ReaderScope | None = None
    #: Jobs the reader saw that it left out of `jobs` because they name no run (no run key in their environment).
    #: The server adds the jobs it sent that link no run of this team. None: not counted (an older daemon).
    unlinked: int | None = Field(default=None, ge=0, le=MAX_JOB_COUNT)
    #: The SkyPilot policy's latest link outcome (D7). None: no policy beside this reader, or an older daemon.
    policy_health: PolicyHealth | None = None

    @model_validator(mode="after")
    def check_page_has_no_jobs(self) -> QueueReportIn:
        # probe-node sends a machine-list page with `"jobs": []` only; jobs beside one would read as a queue read.
        if self.machine_list is not None and self.jobs:
            raise ValueError("a machine_list page carries no jobs")
        return self


class SubmittedJobIn(BaseModel):
    """`POST /v1/runs/{run_ref}/queue-jobs`, by a SkyPilot API server's `runs:submit` key or the run's own token
    (its plugin's `managed_job_submitted` hook, T4): the queue job id a run's job was given, recorded waiting."""

    model_config = ConfigDict(extra="forbid")

    scheduler: SchedulerKind
    job_id: str = Field(min_length=1, max_length=128)
    #: The job's task this run is (D1: a pipeline's tasks share one job id, each its own run). None: the whole
    #: job (a single task, or a plugin older than tasks).
    task_id: int | None = Field(default=None, ge=0, le=MAX_JOB_COUNT)


class QueueReportAck(BaseModel):
    model_config = ConfigDict(extra="forbid")

    #: Jobs whose run this team has (the rest named no run, or one the server does not know).
    linked: int
    #: Runs this report made `pending`, and runs it ended `canceled`.
    pending: int
    canceled: int
    #: Runs it ended `failed`: their job failed in the queue before the run attached (A17, T5).
    failed: int = 0
    #: Jobs the server could not read (an over-long id, an env key outside the allowlist) and left out; the
    #: rest of the report still counts.
    skipped: int = 0
    #: Machines this report's `machine_list` page saved, and expected machines it marked gone.
    machines_listed: int = 0
    machines_gone: int = 0


class QueueAuthMode(StrEnum):
    """How people sign in to a cluster's scheduler server (T7, D5)."""

    #: Through the team's OIDC provider (SkyPilot's `auth.oauth`).
    OIDC = "oidc"
    #: With a SkyPilot service-account token each person makes in its dashboard.
    SERVICE_ACCOUNT = "service_account"
    #: No address for people: only a port-forward or ssh tunnel reaches it, which arrives as the server itself and
    #: skips its sign-in, so whoever can open one is an admin.
    TUNNEL = "tunnel"


class QueueAccessIn(BaseModel):
    """`PUT /v1/compute/clusters/queue-access`, by `probe compute connect` once it installed or updated a
    scheduler's server: where people reach it and how they sign in. Never a credential: `endpoint` is an https URL
    with no user or password (SkyPilot copies it into every job's env)."""

    model_config = ConfigDict(extra="forbid")

    cluster: ClusterEvidence
    #: None (with no endpoint and no auth_mode): `probe compute disconnect` took the server away; the record clears.
    scheduler: SchedulerKind | None
    endpoint: str | None = Field(default=None, max_length=512)
    auth_mode: QueueAuthMode | None

    @field_validator("endpoint")
    @classmethod
    def check_endpoint_carries_no_credential(cls, value: str | None) -> str | None:
        if value is None:
            return None
        from urllib.parse import urlsplit

        parts = urlsplit(value)
        if parts.scheme != "https" or not parts.hostname:
            raise ValueError("endpoint must be an https URL")
        if parts.username or parts.password or parts.query or parts.fragment or parts.path.strip("/"):
            raise ValueError("endpoint must be a bare https origin: no user, password, path, query or fragment")
        return value.rstrip("/")

    @model_validator(mode="after")
    def check_endpoint_matches_mode(self) -> QueueAccessIn:
        if self.scheduler is None or self.auth_mode is None:
            if (self.scheduler, self.auth_mode, self.endpoint) != (None, None, None):
                raise ValueError("clearing the record (no scheduler) carries no endpoint or auth_mode")
        elif (self.endpoint is None) != (self.auth_mode is QueueAuthMode.TUNNEL):
            raise ValueError("an endpoint goes with oidc or service_account sign-in, none with tunnel")
        return self
