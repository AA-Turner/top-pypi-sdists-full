from dataclasses import dataclass, field
from datetime import datetime
import re
from typing import Any, ClassVar, Dict, List, Optional, Union

from anyscale._private.models import ModelBase, ModelEnum


_NAME_PATTERN = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?")


_MAX_IDLE_TIMEOUT_S = 24 * 60 * 60
_MAX_HOST_AGE_S = 2**31 - 1


def validate_warm_pool_name(name: Any) -> None:
    if not isinstance(name, str):
        raise TypeError(
            f"Warm pool name {name!r} must be a string. In YAML, quote a name made of digits."
        )
    if not _NAME_PATTERN.fullmatch(name):
        raise ValueError(
            f"Invalid warm pool name {name!r}: a name is at most 63 lowercase letters, digits and "
            "hyphens, and starts and ends with a letter or digit."
        )


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


class WarmPoolMarket(ModelEnum):
    """Whether a warm pool's hosts are on-demand or spot instances."""

    ON_DEMAND = "ON_DEMAND"
    SPOT = "SPOT"
    UNKNOWN = "UNKNOWN"

    __docstrings__: ClassVar[Dict[str, str]] = {
        ON_DEMAND: "On-demand instances.",
        SPOT: "Spot instances. A head node can't use a spot warm pool.",
        UNKNOWN: "A market this version of the SDK doesn't know. Only reads return it.",
    }


@dataclass(frozen=True)
class WarmPoolConfig(ModelBase):
    """The settings of a warm pool. Only the idle timeout and max host age can change once the pool exists."""

    __doc_py_example__ = """\
import anyscale
from anyscale.warm_pool.models import WarmPoolConfig

anyscale.warm_pool.apply(
    WarmPoolConfig(
        name="gpu-pool",
        cloud="my-cloud",
        instance_type="g5.xlarge",
        idle_timeout_s=600,
    )
)
"""

    __doc_yaml_example__ = """\
name: gpu-pool
cloud: my-cloud
instance_type: g5.xlarge
market: ON_DEMAND
idle_timeout_s: 600
max_host_age_s: 86400
"""

    name: str = field(
        metadata={
            "docstring": "Name of the warm pool, unique among the cloud's pools: at most 63 lowercase "
            "letters, digits and hyphens. Node groups name the pool by it."
        }
    )

    def _validate_name(self, name: str):
        validate_warm_pool_name(name)

    instance_type: str = field(metadata={"docstring": "Instance type of the pool's hosts."})

    def _validate_instance_type(self, instance_type: str):
        if not isinstance(instance_type, str) or not instance_type:
            raise TypeError("instance_type must be a non-empty string.")

    cloud: Optional[str] = field(
        default=None,
        metadata={"docstring": "Name of the pool's cloud. Defaults to your default cloud."},
    )

    def _validate_cloud(self, cloud: Optional[str]):
        if cloud is not None and not isinstance(cloud, str):
            raise TypeError("cloud must be a string.")

    cloud_resource: Optional[str] = field(
        default=None,
        metadata={
            "docstring": "Name or ID of the cloud resource the hosts launch in. May be left out "
            "when only one of the cloud's cloud resources can hold a warm pool."
        },
    )

    def _validate_cloud_resource(self, cloud_resource: Optional[str]):
        if cloud_resource is not None and not isinstance(cloud_resource, str):
            raise TypeError("cloud_resource must be a string.")

    market: Union[str, WarmPoolMarket] = field(
        default=WarmPoolMarket.ON_DEMAND,
        metadata={"docstring": "Whether the hosts are on-demand or spot instances."},
    )

    def _validate_market(self, market: Union[str, WarmPoolMarket]) -> WarmPoolMarket:
        if isinstance(market, str):
            # Raises a ValueError for an unknown market.
            market = WarmPoolMarket(market)
        if not isinstance(market, WarmPoolMarket):
            raise TypeError("market must be a WarmPoolMarket.")
        if market == WarmPoolMarket.UNKNOWN:
            raise ValueError("market must be ON_DEMAND or SPOT.")
        return market

    zones: Optional[List[str]] = field(
        default=None,
        metadata={"docstring": "Zones the hosts may launch in. Left out, the scheduler picks."},
    )

    def _validate_zones(self, zones: Optional[List[str]]):
        if zones is not None and (
            not isinstance(zones, list) or not all(isinstance(zone, str) for zone in zones)
        ):
            raise TypeError("zones must be a list of strings.")

    advanced_instance_config: Optional[Dict[str, Any]] = field(
        default=None,
        metadata={
            "docstring": "Default cloud launch settings for the hosts, in the shape of a node "
            "group's advanced instance config, including a capacity reservation or capacity "
            "block. It can't set the instance type, market or zone."
        },
    )

    def _validate_advanced_instance_config(
        self, advanced_instance_config: Optional[Dict[str, Any]]
    ):
        if advanced_instance_config is not None and not isinstance(advanced_instance_config, dict):
            raise TypeError("advanced_instance_config must be a dictionary.")

    idle_timeout_s: int = field(
        default=600,
        metadata={
            "docstring": "How long, in seconds, a host may run no node before it is terminated. At most one day."
        },
    )

    def _validate_idle_timeout_s(self, idle_timeout_s: int):
        if not _is_int(idle_timeout_s):
            raise TypeError("idle_timeout_s must be an integer.")
        if not 0 <= idle_timeout_s <= _MAX_IDLE_TIMEOUT_S:
            raise ValueError(f"idle_timeout_s must be between 0 and {_MAX_IDLE_TIMEOUT_S}.")

    max_host_age_s: Optional[int] = field(
        default=None,
        metadata={
            "docstring": "A host older than this many seconds is terminated the next time it runs no node. "
            "No limit when left out."
        },
    )

    def _validate_max_host_age_s(self, max_host_age_s: Optional[int]):
        if max_host_age_s is None:
            return
        if not _is_int(max_host_age_s):
            raise TypeError("max_host_age_s must be an integer.")
        if not 0 < max_host_age_s <= _MAX_HOST_AGE_S:
            raise ValueError(f"max_host_age_s must be between 1 and {_MAX_HOST_AGE_S}.")


@dataclass(frozen=True)
class WarmPool(ModelBase):
    """A warm pool: host VMs of one instance type that stay up between clusters."""

    __doc_py_example__ = """\
import anyscale
from anyscale.warm_pool.models import WarmPool

warm_pool: WarmPool = anyscale.warm_pool.get(name="gpu-pool", cloud="my-cloud")
"""

    id: str = field(metadata={"docstring": "ID of the warm pool."})

    def _validate_id(self, id: str):  # noqa: A002
        if not isinstance(id, str):
            raise TypeError("id must be a string.")

    name: str = field(metadata={"docstring": "Name of the warm pool."})

    def _validate_name(self, name: str):
        if not isinstance(name, str):
            raise TypeError("name must be a string.")

    cloud_id: str = field(metadata={"docstring": "ID of the pool's cloud."})

    def _validate_cloud_id(self, cloud_id: str):
        if not isinstance(cloud_id, str):
            raise TypeError("cloud_id must be a string.")

    cloud_resource_id: str = field(metadata={"docstring": "ID of the pool's cloud resource."})

    def _validate_cloud_resource_id(self, cloud_resource_id: str):
        if not isinstance(cloud_resource_id, str):
            raise TypeError("cloud_resource_id must be a string.")

    instance_type: str = field(metadata={"docstring": "Instance type of the pool's hosts."})

    def _validate_instance_type(self, instance_type: str):
        if not isinstance(instance_type, str):
            raise TypeError("instance_type must be a string.")

    market: Union[str, WarmPoolMarket] = field(
        metadata={"docstring": "Whether the hosts are on-demand or spot instances."}
    )

    def _validate_market(self, market: Union[str, WarmPoolMarket]) -> WarmPoolMarket:
        try:
            return WarmPoolMarket(market)
        except ValueError:
            return WarmPoolMarket("UNKNOWN")

    idle_timeout_s: int = field(
        metadata={
            "docstring": "How long, in seconds, a host may run no node before it is terminated."
        }
    )

    def _validate_idle_timeout_s(self, idle_timeout_s: int):
        if not _is_int(idle_timeout_s):
            raise TypeError("idle_timeout_s must be an integer.")

    created_at: datetime = field(metadata={"docstring": "When the pool was created."})

    def _validate_created_at(self, created_at: datetime):
        if not isinstance(created_at, datetime):
            raise TypeError("created_at must be a datetime.")

    cloud_resource: Optional[str] = field(
        default=None, metadata={"docstring": "Name of the pool's cloud resource."}
    )

    def _validate_cloud_resource(self, cloud_resource: Optional[str]):
        if cloud_resource is not None and not isinstance(cloud_resource, str):
            raise TypeError("cloud_resource must be a string.")

    zones: List[str] = field(
        default_factory=list,
        metadata={"docstring": "Zones the hosts may launch in. Empty lets the scheduler pick."},
    )

    def _validate_zones(self, zones: List[str]):
        if not isinstance(zones, list):
            raise TypeError("zones must be a list of strings.")

    advanced_instance_config: Optional[Dict[str, Any]] = field(
        default=None, metadata={"docstring": "Default cloud launch settings for the hosts."}
    )

    def _validate_advanced_instance_config(
        self, advanced_instance_config: Optional[Dict[str, Any]]
    ):
        if advanced_instance_config is not None and not isinstance(advanced_instance_config, dict):
            raise TypeError("advanced_instance_config must be a dictionary.")

    max_host_age_s: Optional[int] = field(
        default=None,
        metadata={
            "docstring": "Age in seconds past which an idle host is terminated. No limit when unset."
        },
    )

    def _validate_max_host_age_s(self, max_host_age_s: Optional[int]):
        if max_host_age_s is not None and not _is_int(max_host_age_s):
            raise TypeError("max_host_age_s must be an integer.")


class WarmPoolHostState(ModelEnum):
    """What a warm pool host is doing."""

    STARTING = "STARTING"
    IDLE = "IDLE"
    IN_USE = "IN_USE"
    TERMINATING = "TERMINATING"
    UNKNOWN = "UNKNOWN"

    __docstrings__: ClassVar[Dict[str, str]] = {
        STARTING: "The VM is being created or is booting.",
        IDLE: "The host runs no node and waits for one.",
        IN_USE: "The host runs a node of a cluster.",
        TERMINATING: "The host is being terminated.",
        UNKNOWN: "A state this version of the SDK doesn't know.",
    }


@dataclass(frozen=True)
class WarmPoolHost(ModelBase):
    """A host VM of a warm pool."""

    __doc_py_example__ = """\
import anyscale
from anyscale.warm_pool.models import WarmPoolHost

hosts: list[WarmPoolHost] = anyscale.warm_pool.hosts(name="gpu-pool", cloud="my-cloud")
"""

    state: Union[str, WarmPoolHostState] = field(metadata={"docstring": "What the host is doing."})

    def _validate_state(self, state: Union[str, WarmPoolHostState]) -> WarmPoolHostState:
        try:
            return WarmPoolHostState(state)
        except ValueError:
            return WarmPoolHostState("UNKNOWN")

    launched_at: datetime = field(metadata={"docstring": "When the host's launch began."})

    def _validate_launched_at(self, launched_at: datetime):
        if not isinstance(launched_at, datetime):
            raise TypeError("launched_at must be a datetime.")

    instance_id: Optional[str] = field(
        default=None,
        metadata={"docstring": "The cloud's ID for the host's VM. Unset until the VM exists."},
    )

    def _validate_instance_id(self, instance_id: Optional[str]):
        if instance_id is not None and not isinstance(instance_id, str):
            raise TypeError("instance_id must be a string.")

    zone: Optional[str] = field(
        default=None, metadata={"docstring": "The zone the host runs in, once known."}
    )

    def _validate_zone(self, zone: Optional[str]):
        if zone is not None and not isinstance(zone, str):
            raise TypeError("zone must be a string.")

    cluster_id: Optional[str] = field(
        default=None,
        metadata={
            "docstring": "ID of the cluster whose node the host runs. Unset when it runs none."
        },
    )

    def _validate_cluster_id(self, cluster_id: Optional[str]):
        if cluster_id is not None and not isinstance(cluster_id, str):
            raise TypeError("cluster_id must be a string.")

    idle_since: Optional[datetime] = field(
        default=None,
        metadata={"docstring": "Since when the host has run no node. Set only while it is idle."},
    )

    def _validate_idle_since(self, idle_since: Optional[datetime]):
        if idle_since is not None and not isinstance(idle_since, datetime):
            raise TypeError("idle_since must be a datetime.")
