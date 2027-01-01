"""Cluster names shared across Probe."""

from __future__ import annotations

from ...compat import StrEnum


class ClusterKind(StrEnum):
    KUBERNETES = "kubernetes"
    SLURM = "slurm"
    POOL = "pool"


class SchedulerKind(StrEnum):
    """The scheduler whose queue a report reads."""

    SLURM = "slurm"
    KUBERNETES = "kubernetes"
    SKYPILOT = "skypilot"
    #: A Ray cluster's job list, read from its head node's dashboard API (Jobs API and state API).
    RAY = "ray"


class QueueAuthMode(StrEnum):
    """How people sign in to a cluster's scheduler server (T7, D5)."""

    #: Through the team's OIDC provider (SkyPilot's `auth.oauth`).
    OIDC = "oidc"
    #: With a SkyPilot service-account token each person makes in its dashboard.
    SERVICE_ACCOUNT = "service_account"
    #: No address for people: only a port-forward or ssh tunnel reaches it, which arrives as the server itself and
    #: skips its sign-in, so whoever can open one is an admin.
    TUNNEL = "tunnel"
