from __future__ import annotations

from dataclasses import dataclass

from flyte._initialize import ensure_client, get_client
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify

from flyteplugins.union.internal.support.payload_pb2 import GetClusterConfigRequest, GetClusterConfigResponse
from flyteplugins.union.remote._cluster_aware_support import support_service_for


@dataclass
class ClusterConfig(ToJSONMixin):
    """The tracked ConfigMaps of a single cluster.

    The control plane serves the ConfigMap ``.data`` maps verbatim — any YAML
    nested inside a value is left as a raw string for the caller to parse.
    """

    cluster_name: str
    pb2: GetClusterConfigResponse

    @property
    def config_maps(self) -> dict[str, dict[str, str]]:
        """ConfigMap name -> its ``.data`` key/value pairs."""
        return {name: dict(cm.data) for name, cm in self.pb2.config_maps.items()}

    @property
    def names(self) -> list[str]:
        """Sorted names of the ConfigMaps the cluster reported."""
        return sorted(self.pb2.config_maps)

    @property
    def omitted(self) -> dict[str, str]:
        """ConfigMap name -> why the cluster did not return it.

        A tracked ConfigMap the cluster could not collect is reported here rather
        than being silently absent, so "the component is not installed" is
        distinguishable from "the dataplane was not permitted to read it".
        """
        return dict(self.pb2.omitted)

    def data(self, config_map: str) -> dict[str, str]:
        """The ``.data`` of a single ConfigMap.

        Raises:
            KeyError: if the cluster did not report a ConfigMap with that name.
                When the cluster explained the omission, the reason is included.
        """
        if config_map not in self.pb2.config_maps:
            reason = self.pb2.omitted.get(config_map)
            if reason:
                raise KeyError(f"{config_map}: {reason}")
            raise KeyError(config_map)
        return dict(self.pb2.config_maps[config_map].data)

    def __rich_repr__(self):
        yield "cluster", self.cluster_name
        yield "config maps", ", ".join(self.names) or "—"
        # Surfaced alongside the collected names: a short list is otherwise
        # indistinguishable from a cluster that reported everything it has.
        if self.pb2.omitted:
            yield "omitted", ", ".join(f"{name} ({reason})" for name, reason in sorted(self.omitted.items()))

    @syncify
    @classmethod
    async def get(cls, cluster_name: str) -> ClusterConfig:
        """Get the tracked ConfigMaps for a cluster.

        The read is routed to the named cluster's dataplane directly when the org
        runs zero trust, and over the control-plane tunnel otherwise.

        Args:
            cluster_name: Name of the cluster to read config from.
        """
        ensure_client()
        svc = support_service_for(get_client())

        response = await svc.get_cluster_config(GetClusterConfigRequest(cluster_name=cluster_name))
        return cls(cluster_name=cluster_name, pb2=response)
