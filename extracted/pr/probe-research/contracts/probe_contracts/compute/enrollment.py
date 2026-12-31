"""Enrollment: a node joins with an enrollment token and leaves with its own node credential."""

from __future__ import annotations

from datetime import datetime
from ipaddress import ip_address
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..compat import StrEnum
from ..units import SECONDS_PER_DAY
from .compute import (
    MAX_GPUS_PER_NODE,
    MAX_LABELS,
    Capacity,
    ClusterKind,
    InstallMode,
    NodeKeySource,
    Pricing,
)
from .text import NoNul

#: `NodeInventory.ip_addresses` names at most this many addresses.
MAX_NODE_IP_ADDRESSES = 32
MAX_NODE_DISKS = 16
MAX_GPU_CAPABILITIES = 32
MAX_MISSING_RIGHTS = 16

#: A short name in a facts list (a capability, a missing right).
FactName = Annotated[str, Field(min_length=1, max_length=64), NoNul]


def check_ip_address(value: str) -> str:
    """An IPv4 or IPv6 address, written as Python writes it (an IPv6 one compressed, lower case): two writers of one
    address store one string."""
    return str(ip_address(value.strip()))


class EnrollmentTokenKind(StrEnum):
    """How often an enrollment token enrolls (control/099). Named at every mint: neither is a silent default."""

    #: One machine, at most 2 h, enrolls once; then only the node it made may enroll again, with its credential.
    SINGLE_USE = "single_use"
    #: Many enrollments until it expires (a Helm DaemonSet, pod and container jobs, the SkyPilot reporters).
    REUSABLE = "reusable"


class ClusterEvidence(BaseModel):
    """What the machine knows about the cluster it belongs to (kube-system UID, SLURM ClusterName, a pool label)."""

    model_config = ConfigDict(extra="forbid")

    key: str = Field(min_length=1, max_length=256)
    kind: ClusterKind
    name: str | None = Field(default=None, max_length=256)


class GpuInventory(BaseModel):
    """One physical GPU or MIG slice, keyed by its UUID (globally unique, burned into the hardware)."""

    model_config = ConfigDict(extra="forbid")

    uuid: str = Field(min_length=4, max_length=128)
    index: int = Field(ge=0)
    model: str = Field(max_length=128)
    memory_bytes: int = Field(ge=0)
    mig_parent_uuid: str | None = Field(default=None, max_length=128)
    mig_profile: str | None = Field(default=None, max_length=64)
    #: NVML family name: ampere, hopper, blackwell, rubin; "arch-<n>" for values newer than the daemon knows.
    architecture: str | None = Field(default=None, max_length=32)
    #: The NVLink domain (NVML GPU fabric info). On GB200/GB300 NVL72 it spans the nodes of one rack.
    fabric_cluster_uuid: str | None = Field(default=None, max_length=64)
    #: NVML's clique id is a uint32, so it can exceed a signed 32-bit integer.
    fabric_clique_id: int | None = Field(default=None, ge=0, le=2**32 - 1)
    # The facts below are sent only to a server whose ack lists `facts` (ReportFeature).
    power_limit_watts: float | None = Field(default=None, ge=0)
    pcie_max_generation: int | None = Field(default=None, ge=0)
    pcie_max_width: int | None = Field(default=None, ge=0)
    #: Which optional readings this GPU answers.
    capabilities: list[FactName] = Field(default_factory=list, max_length=MAX_GPU_CAPABILITIES)


class DiskFact(BaseModel):
    """One real disk of the machine. The mount path is shown to its own team only (D34)."""

    model_config = ConfigDict(extra="forbid")

    mount: Annotated[str, Field(min_length=1, max_length=64), NoNul]
    device: Annotated[str, Field(max_length=128), NoNul] | None = None
    filesystem: Annotated[str, Field(max_length=32), NoNul] | None = None
    size_bytes: int | None = Field(default=None, ge=0)


class NodeInventory(BaseModel):
    """Machine facts that change rarely; resent only when they change."""

    model_config = ConfigDict(extra="forbid")

    driver_version: str | None = None
    cuda_driver_version: str | None = None
    cpu_count: int | None = None
    memory_bytes: int | None = None
    os: str | None = None
    kernel: str | None = None
    #: GPU UUID pairs joined by NVLink, as "uuidA|uuidB".
    nvlink_pairs: list[str] = Field(default_factory=list)
    #: The machine's own addresses (up interfaces; no loopback or link-local), as the OS lists them. A scheduler
    #: that names a machine by its address (Ray's `node_ip`) is matched to its node through them. Empty: an older
    #: daemon, or none read.
    ip_addresses: list[str] = Field(default_factory=list, max_length=MAX_NODE_IP_ADDRESSES)
    # The facts below are sent only to a server whose ack lists `facts` (ReportFeature).
    swap_bytes: int | None = Field(default=None, ge=0)
    disks: list[DiskFact] = Field(default_factory=list, max_length=MAX_NODE_DISKS)
    #: Rights this install lacks (an older chart), so the page can say why a reading is missing.
    missing_rights: list[FactName] = Field(default_factory=list, max_length=MAX_MISSING_RIGHTS)

    @field_validator("ip_addresses")
    @classmethod
    def check_ip_addresses(cls, values: list[str]) -> list[str]:
        return [check_ip_address(value) for value in values]


class EnrollIn(BaseModel):
    """`POST /v1/nodes/enroll`, authorized by an enrollment token (Authorization: Bearer probe_nodeenroll_...)."""

    model_config = ConfigDict(extra="forbid")

    node_key: str = Field(min_length=1, max_length=256)
    node_key_source: NodeKeySource
    install_mode: InstallMode
    hostname: str = Field(max_length=255)
    daemon_version: str = Field(max_length=64)
    capacity: Capacity | None = None
    provider: str | None = Field(default=None, max_length=64)
    instance_id: str | None = Field(default=None, max_length=128)
    instance_type: str | None = Field(default=None, max_length=128)
    region: str | None = Field(default=None, max_length=64)
    zone: str | None = Field(default=None, max_length=64)
    pricing: Pricing | None = None
    cluster: ClusterEvidence | None = None
    gpus: list[GpuInventory] = Field(default_factory=list, max_length=MAX_GPUS_PER_NODE)
    inventory: NodeInventory = Field(default_factory=NodeInventory)
    #: Hashed with the team salt on the machine: system UUID, InfiniBand GUIDs, NIC MACs, GPU serials.
    identity_evidence: dict[str, str] = Field(default_factory=dict)
    labels: dict[str, str] = Field(default_factory=dict, max_length=MAX_LABELS)


class EnrollOut(BaseModel):
    """The node's id and its own credential (shown once), plus what the server expects of it."""

    model_config = ConfigDict(extra="forbid")

    node_id: UUID
    node_credential: str
    report_interval_seconds: int
    min_daemon_version: str
    server_time: datetime
    #: The team salt for hashing identity evidence on this machine.
    evidence_salt: str


#: probe-node renews its install's reusable token this long before it expires (D16).
RENEW_BEFORE_SECONDS = 30 * SECONDS_PER_DAY


class EnrollmentTokenStatus(BaseModel):
    """`GET /v1/nodes/enrollment-token`: the enrollment token in the Authorization header, never its secret."""

    model_config = ConfigDict(extra="forbid")

    id: UUID
    token_prefix: str
    kind: EnrollmentTokenKind
    expires_at: datetime


class EnrollmentTokenRenewed(EnrollmentTokenStatus):
    """`POST /v1/nodes/enrollment-token/renew`: the install's next token (the secret shown once). The old one is
    revoked once a node enrolls with this one."""

    token: str
    renewed_from_id: UUID
