from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeCreateClusterRequest")


@_attrs_define
class ComputeCreateClusterRequest:
    """
    Attributes:
        name (str):
        zone (str):
        plan_code (str):
        image (str):
        worker_count (int):
        install_argocd (bool | Unset):  Default: True.
        deploy_sample_app (bool | Unset): Deploy Argo CD's example application through Argo CD. Needs Argo CD. Default:
            False.
        ssh_keys (list[str] | Unset): The ids of the authorised keys every node gets, from `listComputeSshKeys`. Every
            id must be one of the ordering organisation's own registered keys (`listComputeSshKeys` for that org); any other
            id — another organisation's key, a key name, an unregistered vendor id — is refused `422`
            `refusal.compute.sshKeyNotYours` and nothing is built.
        org_id (None | Unset | UUID):
    """

    name: str
    zone: str
    plan_code: str
    image: str
    worker_count: int
    install_argocd: bool | Unset = True
    deploy_sample_app: bool | Unset = False
    ssh_keys: list[str] | Unset = UNSET
    org_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        zone = self.zone

        plan_code = self.plan_code

        image = self.image

        worker_count = self.worker_count

        install_argocd = self.install_argocd

        deploy_sample_app = self.deploy_sample_app

        ssh_keys: list[str] | Unset = UNSET
        if not isinstance(self.ssh_keys, Unset):
            ssh_keys = self.ssh_keys

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "zone": zone,
                "plan_code": plan_code,
                "image": image,
                "worker_count": worker_count,
            }
        )
        if install_argocd is not UNSET:
            field_dict["install_argocd"] = install_argocd
        if deploy_sample_app is not UNSET:
            field_dict["deploy_sample_app"] = deploy_sample_app
        if ssh_keys is not UNSET:
            field_dict["ssh_keys"] = ssh_keys
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        zone = d.pop("zone")

        plan_code = d.pop("plan_code")

        image = d.pop("image")

        worker_count = d.pop("worker_count")

        install_argocd = d.pop("install_argocd", UNSET)

        deploy_sample_app = d.pop("deploy_sample_app", UNSET)

        ssh_keys = cast(list[str], d.pop("ssh_keys", UNSET))

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        compute_create_cluster_request = cls(
            name=name,
            zone=zone,
            plan_code=plan_code,
            image=image,
            worker_count=worker_count,
            install_argocd=install_argocd,
            deploy_sample_app=deploy_sample_app,
            ssh_keys=ssh_keys,
            org_id=org_id,
        )

        return compute_create_cluster_request
