"""Machine names shared across Probe."""

from __future__ import annotations

from collections.abc import Mapping

from ...compat import StrEnum
from ..cluster.vocabulary import SchedulerKind


class InstallMode(StrEnum):
    """Where the daemon runs: a DaemonSet, a system service, or a wrapper inside a container."""

    CLUSTER = "cluster"
    HOST = "host"
    POD = "pod"
    #: A queue reader beside a scheduler (the SkyPilot API server's sidecar, T5): no GPUs, never a machine.
    QUEUE = "queue"


#: What a person reads for each.
INSTALL_MODE_LABELS: Mapping[InstallMode, str] = {
    InstallMode.CLUSTER: "Cluster",
    InstallMode.HOST: "Plain server",
    InstallMode.POD: "Container",
    InstallMode.QUEUE: "Queue reader",
}


class Capacity(StrEnum):
    """Reserved long-term machines, or rented ones billed by the hour."""

    OWNED = "owned"
    BURST = "burst"


class Pricing(StrEnum):
    ON_DEMAND = "on_demand"
    SPOT = "spot"
    RESERVED = "reserved"
    OWNED = "owned"


class MachineKeySource(StrEnum):
    """Which identity rule produced the machine key (spec: Identity)."""

    INSTANCE_ID = "instance_id"
    K8S_NODE = "k8s_node"
    MINTED = "minted"
    POD_UID = "pod_uid"


class MachineState(StrEnum):
    """Where a machine is. `silent` after missed reports; `released` on a goodbye or a provider answer;
    `uninstalling` once an admin asked to remove Probe from it (its report ack carries the order)."""

    ACTIVE = "active"
    SILENT = "silent"
    RELEASED = "released"
    BILLING_UNATTENDED = "billing_unattended"
    UNKNOWN = "unknown"
    RETIRED = "retired"
    UNINSTALLING = "uninstalling"


class MachineEventKind(StrEnum):
    """What happened. A fact, never a diagnosis (D8)."""

    GPU_LOST = "gpu_lost"
    XID = "xid"
    ECC_ERROR = "ecc_error"
    ROWS_REMAPPED = "rows_remapped"
    NVLINK_ERROR = "nvlink_error"
    PCIE_LINK_NARROW = "pcie_link_narrow"
    OOM_KILL = "oom_kill"
    DISK_LOW = "disk_low"
    DISK_ERROR = "disk_error"
    FILESYSTEM_READ_ONLY = "filesystem_read_only"
    MEMORY_HARDWARE_ERROR = "memory_hardware_error"
    NETWORK_LINK_DOWN = "network_link_down"
    NETWORK_ERRORS = "network_errors"
    CLOUD_NOTICE = "cloud_notice"
    NODE_CONDITION = "node_condition"
    # From the server only (SERVER_EVENT_KINDS).
    RESTARTED = "restarted"
    SILENT = "silent"
    STOPPED = "stopped"
    CLOCK_DRIFT = "clock_drift"


class StopKind(StrEnum):
    """What a goodbye says is stopping (`MachineReportIn.stop_kind`, and `stop_kind` in a `STOPPED` event's detail). Absent: the
    machine could not tell, or its probe-node is older."""

    MACHINE_SHUTDOWN = "machine_shutdown"
    MACHINE_REBOOT = "machine_reboot"
    #: probe-node alone (`systemctl restart`, an update): says nothing about the machine.
    SERVICE_STOP = "service_stop"


class EnrollmentTokenKind(StrEnum):
    """How often an enrollment token enrolls (control/099). Named at every mint: neither is a silent default."""

    #: One machine, at most 2 h, enrolls once; then only the machine it made may enroll again, with its credential.
    SINGLE_USE = "single_use"
    #: Many enrollments until it expires (a Helm DaemonSet, pod and container jobs, the SkyPilot reporters).
    REUSABLE = "reusable"


class ReportFeature(StrEnum):
    """The optional parts of a report. A machine sends one only while the last ack lists it (D36): this body forbids
    unknown fields, so an older or rolled-back server would refuse the whole report."""

    EVENTS = "events"
    JOBS = "jobs"
    #: The newer inventory fields (GpuInventory, MachineInventory). Never on an enrollment: no ack came before it.
    FACTS = "facts"
    #: `MachineReportIn.self_update`.
    SELF_UPDATE = "self_update"
    #: `MachineReportIn.stop_kind` and `stop_message`.
    STOP = "stop"
    #: `self_update` of a machine in a Kubernetes cluster, with `chart_version` and the block `cannot_run`.
    CLUSTER_SELF_UPDATE = "cluster_self_update"


class SelfUpdateBlock(StrEnum):
    """Why this install does not update itself. The first five last until its service or pod restarts."""

    PINNED = "pinned"
    OFF = "off"
    #: Nothing here can start a newer one: not the systemd service `probe-node install` wrote, or a chart older than its image.
    NO_SERVICE = "no_service"
    #: A development build.
    NO_RELEASE = "no_release"
    #: It cannot write its own file, the unit folder or its state.
    NOT_WRITABLE = "not_writable"
    DISK_FULL = "disk_full"
    DOWNLOAD_FAILED = "download_failed"
    WRONG_DIGEST = "wrong_digest"
    #: The version it runs now fails the same checks.
    MACHINE_CHECK_FAILED = "machine_check_failed"
    #: In a cluster: its folder refuses programs, or a newer version that worked here stopped working.
    CANNOT_RUN = "cannot_run"


class SelfUpdateFailure(StrEnum):
    """How a version failed on a machine. It stops that version for every team."""

    DID_NOT_START = "did_not_start"
    SELFTEST_FAILED = "selftest_failed"
    #: No report was accepted in time; the old file is back.
    NO_REPORT = "no_report"


class UninstallStatus(StrEnum):
    """Where a machine's uninstall stands: only what the protocol confirms (D12). There is no "reached": a
    report from an uninstalling machine bumps `last_report_at` before its ack, so it proves nothing."""

    #: Stored; the machine has not answered yet (it may be off).
    ORDERED = "ordered"
    #: The machine said it removed Probe.
    CONFIRMED = "confirmed"
    #: The machine said so, naming the parts it could not remove (`error`).
    CONFIRMED_WITH_ERRORS = "confirmed_with_errors"
    #: Retired by the request itself, with nothing to tell (a pod-mode job, or no credential reaches it).
    RETIRED_AT_ONCE = "retired_at_once"


class MachineSource(StrEnum):
    """Who listed a machine last: `probe compute connect`, or the queue reader of that scheduler."""

    CONNECT = "connect"
    KUBERNETES = "kubernetes"
    SLURM = "slurm"
    SKYPILOT = "skypilot"
    #: A Ray head's reader: the cluster's ALIVE GPU machines (0643).
    RAY = "ray"

    @classmethod
    def from_scheduler(cls, kind: SchedulerKind) -> MachineSource:
        return cls(kind.value)


class MachineStatus(StrEnum):
    """An expected machine now: its machine reports, it never reported, its machine stopped, or its scheduler
    no longer lists it."""

    REPORTING = "reporting"
    NEVER_REPORTED = "never_reported"
    STOPPED = "stopped"
    GONE = "gone"
