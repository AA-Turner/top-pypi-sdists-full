from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_logs_cause_cause import ContainerLogsCauseCause

T = TypeVar("T", bound="ContainerLogsCause")


@_attrs_define
class ContainerLogsCause:
    """The common failure the app's own output names, read from the first pod whose output matches; when none does and the
    last crash is a failed health check, why nothing answered it (`slow_start`, `wrong_port`, `binds_localhost`,
    `health_check_failing`). `cause` is empty when none matches: the dashboard then offers a support ticket, never a
    guess.

        Attributes:
            cause (ContainerLogsCauseCause):
            name (str): The thing named (a variable, host:port or module); may be empty.
    """

    cause: ContainerLogsCauseCause
    name: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cause = self.cause.value

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cause": cause,
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cause = ContainerLogsCauseCause(d.pop("cause"))

        name = d.pop("name")

        container_logs_cause = cls(
            cause=cause,
            name=name,
        )

        container_logs_cause.additional_properties = d
        return container_logs_cause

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
