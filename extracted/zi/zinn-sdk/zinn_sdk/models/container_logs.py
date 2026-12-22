from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_logs_cause import ContainerLogsCause
    from ..models.container_logs_pods_item import ContainerLogsPodsItem


T = TypeVar("T", bound="ContainerLogs")


@_attrs_define
class ContainerLogs:
    """
    Attributes:
        lines (int): The lines read per pod after clamping.
        cause (ContainerLogsCause): The common failure the app's own output names, read from the first pod whose output
            matches; when none does and the last crash is a failed health check, why nothing answered it (`slow_start`,
            `wrong_port`, `binds_localhost`, `health_check_failing`). `cause` is empty when none matches: the dashboard then
            offers a support ticket, never a guess.
        previous (bool): True when this is each pod's last crashed run.
        pods (list[ContainerLogsPodsItem]):
    """

    lines: int
    cause: ContainerLogsCause
    previous: bool
    pods: list[ContainerLogsPodsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        lines = self.lines

        cause = self.cause.to_dict()

        previous = self.previous

        pods = []
        for pods_item_data in self.pods:
            pods_item = pods_item_data.to_dict()
            pods.append(pods_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "lines": lines,
                "cause": cause,
                "previous": previous,
                "pods": pods,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_logs_cause import ContainerLogsCause  # noqa: PLC0415
        from ..models.container_logs_pods_item import ContainerLogsPodsItem  # noqa: PLC0415

        d = dict(src_dict)
        lines = d.pop("lines")

        cause = ContainerLogsCause.from_dict(d.pop("cause"))

        previous = d.pop("previous")

        pods = []
        _pods = d.pop("pods")
        for pods_item_data in _pods:
            pods_item = ContainerLogsPodsItem.from_dict(pods_item_data)

            pods.append(pods_item)

        container_logs = cls(
            lines=lines,
            cause=cause,
            previous=previous,
            pods=pods,
        )

        container_logs.additional_properties = d
        return container_logs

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
