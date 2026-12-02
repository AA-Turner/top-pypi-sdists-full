from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_cluster_status import ComputeClusterStatus

if TYPE_CHECKING:
    from ..models.compute_server import ComputeServer


T = TypeVar("T", bound="ComputeCluster")


@_attrs_define
class ComputeCluster:
    """A k3s cluster on the organisation's own pay-by-the-hour machines (W43-49, `docs/689`). Every version and health
    figure is the cluster's own answer, read from it.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            name (str):
            deploy_target (str):
            zone (str):
            plan_code (str):
            image (str):
            worker_count (int):
            install_argocd (bool):
            deploy_sample_app (bool):
            status (ComputeClusterStatus):
            message (str):
            kubernetes_version (str):
            argocd_version (str):
            ready_nodes (int):
            sample_app_health (str): Argo CD's `sync/health` for the sample application, e.g. `Synced/Healthy`.
            api_address (str): The Kubernetes API's public address (port 6443).
            network_id (str):
            nodes (list[ComputeServer]):
            created_at (datetime.datetime):
            ready_at (datetime.datetime | None):
    """

    id: UUID
    name: str
    deploy_target: str
    zone: str
    plan_code: str
    image: str
    worker_count: int
    install_argocd: bool
    deploy_sample_app: bool
    status: ComputeClusterStatus
    message: str
    kubernetes_version: str
    argocd_version: str
    ready_nodes: int
    sample_app_health: str
    api_address: str
    network_id: str
    nodes: list[ComputeServer]
    created_at: datetime.datetime
    ready_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        deploy_target = self.deploy_target

        zone = self.zone

        plan_code = self.plan_code

        image = self.image

        worker_count = self.worker_count

        install_argocd = self.install_argocd

        deploy_sample_app = self.deploy_sample_app

        status = self.status.value

        message = self.message

        kubernetes_version = self.kubernetes_version

        argocd_version = self.argocd_version

        ready_nodes = self.ready_nodes

        sample_app_health = self.sample_app_health

        api_address = self.api_address

        network_id = self.network_id

        nodes = []
        for nodes_item_data in self.nodes:
            nodes_item = nodes_item_data.to_dict()
            nodes.append(nodes_item)

        created_at = self.created_at.isoformat()

        ready_at: None | str
        if isinstance(self.ready_at, datetime.datetime):
            ready_at = self.ready_at.isoformat()
        else:
            ready_at = self.ready_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "deploy_target": deploy_target,
                "zone": zone,
                "plan_code": plan_code,
                "image": image,
                "worker_count": worker_count,
                "install_argocd": install_argocd,
                "deploy_sample_app": deploy_sample_app,
                "status": status,
                "message": message,
                "kubernetes_version": kubernetes_version,
                "argocd_version": argocd_version,
                "ready_nodes": ready_nodes,
                "sample_app_health": sample_app_health,
                "api_address": api_address,
                "network_id": network_id,
                "nodes": nodes,
                "created_at": created_at,
                "ready_at": ready_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server import ComputeServer  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        deploy_target = d.pop("deploy_target")

        zone = d.pop("zone")

        plan_code = d.pop("plan_code")

        image = d.pop("image")

        worker_count = d.pop("worker_count")

        install_argocd = d.pop("install_argocd")

        deploy_sample_app = d.pop("deploy_sample_app")

        status = ComputeClusterStatus(d.pop("status"))

        message = d.pop("message")

        kubernetes_version = d.pop("kubernetes_version")

        argocd_version = d.pop("argocd_version")

        ready_nodes = d.pop("ready_nodes")

        sample_app_health = d.pop("sample_app_health")

        api_address = d.pop("api_address")

        network_id = d.pop("network_id")

        nodes = []
        _nodes = d.pop("nodes")
        for nodes_item_data in _nodes:
            nodes_item = ComputeServer.from_dict(nodes_item_data)

            nodes.append(nodes_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_ready_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ready_at_type_0 = datetime.datetime.fromisoformat(data)

                return ready_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ready_at = _parse_ready_at(d.pop("ready_at"))

        compute_cluster = cls(
            id=id,
            name=name,
            deploy_target=deploy_target,
            zone=zone,
            plan_code=plan_code,
            image=image,
            worker_count=worker_count,
            install_argocd=install_argocd,
            deploy_sample_app=deploy_sample_app,
            status=status,
            message=message,
            kubernetes_version=kubernetes_version,
            argocd_version=argocd_version,
            ready_nodes=ready_nodes,
            sample_app_health=sample_app_health,
            api_address=api_address,
            network_id=network_id,
            nodes=nodes,
            created_at=created_at,
            ready_at=ready_at,
        )

        return compute_cluster
