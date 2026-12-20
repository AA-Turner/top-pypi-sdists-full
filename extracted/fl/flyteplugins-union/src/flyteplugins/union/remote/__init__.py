"""Union remote control plane objects.

This module provides remote object classes for Union-specific control plane
entities, following the same pattern as flyte.remote objects.

Example:
    from flyteplugins.union.remote import ApiKey

    # List all API keys
    keys = ApiKey.listall()
    for key in keys:
        print(key.client_id)

    # Create a new API key
    api_key = ApiKey.create(name="my-ci-key")
    print(api_key.client_secret)

    # Get a specific API key
    key = ApiKey.get(client_id="my-client-id")

    # Delete an API key
    ApiKey.delete(client_id="my-client-id")

    # Pod metrics of a run's task (root action, latest attempt) or of an app
    from flyteplugins.union.remote import Metrics

    for result in Metrics.get_for_action(run_name="my-run"):
        for series in result.series:
            print(result.name, series.labels, series.latest)

    Metrics.get_for_app(name="my-app", metrics=["app_requests"])
"""

from flyteplugins.union.remote._api_key import ApiKey
from flyteplugins.union.remote._assignment import Assignment
from flyteplugins.union.remote._cluster import Cluster
from flyteplugins.union.remote._cluster_config import ClusterConfig
from flyteplugins.union.remote._cluster_pool import ClusterPool
from flyteplugins.union.remote._environment import Environment, EnvironmentVersion
from flyteplugins.union.remote._member import Member
from flyteplugins.union.remote._metrics import MetricResult, Metrics, MetricSeries
from flyteplugins.union.remote._node_groups import NodeGroup, NodeGroups
from flyteplugins.union.remote._org import Org, OrgLimitRow
from flyteplugins.union.remote._policy import Policy
from flyteplugins.union.remote._queue import Queue
from flyteplugins.union.remote._role import Role
from flyteplugins.union.remote._sandbox import Sandbox, SandboxBaseDisk, SandboxRun
from flyteplugins.union.remote._sandbox_pool import (
    SandboxPool,
    SandboxPoolExistsError,
    SandboxPoolNotFoundError,
    SandboxTemplateMissingError,
    create_sandbox_template,
)
from flyteplugins.union.remote._ssh_debug import SSHDebug
from flyteplugins.union.remote._system_logs import SystemLogs
from flyteplugins.union.remote._user import User
from flyteplugins.union.remote._volume_explore import VolumeExplore, VolumeResolveError

__all__ = [
    "ApiKey",
    "Assignment",
    "Cluster",
    "ClusterConfig",
    "ClusterPool",
    "Environment",
    "EnvironmentVersion",
    "Member",
    "MetricResult",
    "MetricSeries",
    "Metrics",
    "NodeGroup",
    "NodeGroups",
    "Org",
    "OrgLimitRow",
    "Policy",
    "Queue",
    "Role",
    "SSHDebug",
    "Sandbox",
    "SandboxBaseDisk",
    "SandboxPool",
    "SandboxPoolExistsError",
    "SandboxPoolNotFoundError",
    "SandboxRun",
    "SandboxTemplateMissingError",
    "SystemLogs",
    "User",
    "VolumeExplore",
    "VolumeResolveError",
    "create_sandbox_template",
]
