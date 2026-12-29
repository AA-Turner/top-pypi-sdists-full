from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerReleaseOutcomePodsItem")


@_attrs_define
class ContainerReleaseOutcomePodsItem:
    """
    Attributes:
        pod (str):
        ready (bool):
        restarts (int):
        text (str): The last lines it printed (at most 40).
    """

    pod: str
    ready: bool
    restarts: int
    text: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pod = self.pod

        ready = self.ready

        restarts = self.restarts

        text = self.text

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pod": pod,
                "ready": ready,
                "restarts": restarts,
                "text": text,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        pod = d.pop("pod")

        ready = d.pop("ready")

        restarts = d.pop("restarts")

        text = d.pop("text")

        container_release_outcome_pods_item = cls(
            pod=pod,
            ready=ready,
            restarts=restarts,
            text=text,
        )

        container_release_outcome_pods_item.additional_properties = d
        return container_release_outcome_pods_item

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
