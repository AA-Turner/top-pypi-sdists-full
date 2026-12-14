from typing import List, Optional

from anyscale._private.sdk.base_sdk import BaseSDK
from anyscale.client.openapi_client.models import (
    WarmPool as WarmPoolModel,
    WarmPoolHost as WarmPoolHostModel,
    WarmPoolSettings as WarmPoolSettingsModel,
)
from anyscale.warm_pool.models import (
    validate_warm_pool_name,
    WarmPool,
    WarmPoolConfig,
    WarmPoolHost,
)


def _to_warm_pool(model: WarmPoolModel) -> WarmPool:
    return WarmPool(
        id=model.id,
        name=model.name,
        cloud_id=model.cloud_id,
        cloud_resource_id=model.cloud_resource_id,
        cloud_resource=model.cloud_resource_name,
        instance_type=model.instance_type,
        market=str(model.market),
        zones=list(model.zones or []),
        advanced_instance_config=model.advanced_instance_config,
        idle_timeout_s=model.idle_timeout_seconds,
        max_host_age_s=model.max_host_age_seconds,
        created_at=model.created_at,
    )


def _to_warm_pool_host(model: WarmPoolHostModel) -> WarmPoolHost:
    return WarmPoolHost(
        state=str(model.state),
        launched_at=model.launched_at,
        instance_id=model.instance_id,
        zone=model.zone,
        cluster_id=model.cluster_id,
        idle_since=model.idle_since,
    )


class PrivateWarmPoolSDK(BaseSDK):
    def _cloud_id(self, cloud: Optional[str]) -> str:
        return self.client.get_cloud_id(cloud_name=cloud, compute_config_id=None)

    def apply(self, config: WarmPoolConfig) -> WarmPool:
        settings = WarmPoolSettingsModel(
            cloud_resource=config.cloud_resource,
            instance_type=config.instance_type,
            market=str(config.market),
            zones=config.zones or [],
            advanced_instance_config=config.advanced_instance_config,
            idle_timeout_seconds=config.idle_timeout_s,
            max_host_age_seconds=config.max_host_age_s,
        )
        return _to_warm_pool(
            self.client.apply_warm_pool(
                cloud_id=self._cloud_id(config.cloud), name=config.name, settings=settings
            )
        )

    def get(self, name: str, cloud: Optional[str] = None) -> WarmPool:
        validate_warm_pool_name(name)
        return _to_warm_pool(self.client.get_warm_pool(cloud_id=self._cloud_id(cloud), name=name))

    def list(self, cloud: Optional[str] = None) -> List[WarmPool]:
        return [
            _to_warm_pool(pool)
            for pool in self.client.list_warm_pools(cloud_id=self._cloud_id(cloud))
        ]

    def hosts(self, name: str, cloud: Optional[str] = None) -> List[WarmPoolHost]:
        validate_warm_pool_name(name)
        hosts = self.client.list_warm_pool_hosts(cloud_id=self._cloud_id(cloud), name=name)
        if not hosts.available:
            raise RuntimeError(
                f"Could not read the hosts of warm pool '{name}': the cloud's instance manager "
                "did not answer. The cloud may be hibernated."
            )
        return [_to_warm_pool_host(host) for host in hosts.hosts or []]

    def delete(self, name: str, cloud: Optional[str] = None) -> None:
        validate_warm_pool_name(name)
        self.client.delete_warm_pool(cloud_id=self._cloud_id(cloud), name=name)
