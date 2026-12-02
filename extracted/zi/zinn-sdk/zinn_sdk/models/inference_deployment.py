from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.inference_deployment_state import InferenceDeploymentState
from ..types import UNSET, Unset

T = TypeVar("T", bound="InferenceDeployment")


@_attrs_define
class InferenceDeployment:
    """
    Attributes:
        id (str): The provider's identifier. For Gcore this is the deployment **name**.
        name (str):
        state (InferenceDeploymentState):
        replicas (int): Replicas **requested**.
        model (str | Unset):
        flavour (str | Unset):
        ready_replicas (int | None | Unset): Replicas actually **serving**. ⛔ `null` when the provider reported no
            readiness at all, which is not the same as zero.
        endpoint_url (str | Unset):
        region (str | Unset):
    """

    id: str
    name: str
    state: InferenceDeploymentState
    replicas: int
    model: str | Unset = UNSET
    flavour: str | Unset = UNSET
    ready_replicas: int | None | Unset = UNSET
    endpoint_url: str | Unset = UNSET
    region: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        state = self.state.value

        replicas = self.replicas

        model = self.model

        flavour = self.flavour

        ready_replicas: int | None | Unset
        if isinstance(self.ready_replicas, Unset):
            ready_replicas = UNSET
        else:
            ready_replicas = self.ready_replicas

        endpoint_url = self.endpoint_url

        region = self.region

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "state": state,
                "replicas": replicas,
            }
        )
        if model is not UNSET:
            field_dict["model"] = model
        if flavour is not UNSET:
            field_dict["flavour"] = flavour
        if ready_replicas is not UNSET:
            field_dict["ready_replicas"] = ready_replicas
        if endpoint_url is not UNSET:
            field_dict["endpoint_url"] = endpoint_url
        if region is not UNSET:
            field_dict["region"] = region

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        state = InferenceDeploymentState(d.pop("state"))

        replicas = d.pop("replicas")

        model = d.pop("model", UNSET)

        flavour = d.pop("flavour", UNSET)

        def _parse_ready_replicas(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        ready_replicas = _parse_ready_replicas(d.pop("ready_replicas", UNSET))

        endpoint_url = d.pop("endpoint_url", UNSET)

        region = d.pop("region", UNSET)

        inference_deployment = cls(
            id=id,
            name=name,
            state=state,
            replicas=replicas,
            model=model,
            flavour=flavour,
            ready_replicas=ready_replicas,
            endpoint_url=endpoint_url,
            region=region,
        )

        inference_deployment.additional_properties = d
        return inference_deployment

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
