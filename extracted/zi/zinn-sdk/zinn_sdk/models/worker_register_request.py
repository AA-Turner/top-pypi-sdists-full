from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="WorkerRegisterRequest")


@_attrs_define
class WorkerRegisterRequest:
    """
    Attributes:
        instance_id (str): This **process's** identity (machine/container name) — not the host's. The host's name is
            read off the credential and is not accepted from the caller.
        agent_version (str | Unset):
        python_version (str | Unset):
        platform (str | Unset):
        boot_id (str | Unset): `/proc/sys/kernel/random/boot_id`. Distinguishes "the agent restarted" from "the box
            rebooted" — a crash loop from a kernel panic.
        observed_address (str | Unset): The address this box believes it answers on. **Advisory only**: recorded on the
            registration audit row so an operator can compare it with the operator-set origin address, and never written to
            it. That column decides what a customer's DNS publishes, so a box must not be able to redirect its own traffic.
    """

    instance_id: str
    agent_version: str | Unset = UNSET
    python_version: str | Unset = UNSET
    platform: str | Unset = UNSET
    boot_id: str | Unset = UNSET
    observed_address: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        instance_id = self.instance_id

        agent_version = self.agent_version

        python_version = self.python_version

        platform = self.platform

        boot_id = self.boot_id

        observed_address = self.observed_address

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "instance_id": instance_id,
            }
        )
        if agent_version is not UNSET:
            field_dict["agent_version"] = agent_version
        if python_version is not UNSET:
            field_dict["python_version"] = python_version
        if platform is not UNSET:
            field_dict["platform"] = platform
        if boot_id is not UNSET:
            field_dict["boot_id"] = boot_id
        if observed_address is not UNSET:
            field_dict["observed_address"] = observed_address

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        instance_id = d.pop("instance_id")

        agent_version = d.pop("agent_version", UNSET)

        python_version = d.pop("python_version", UNSET)

        platform = d.pop("platform", UNSET)

        boot_id = d.pop("boot_id", UNSET)

        observed_address = d.pop("observed_address", UNSET)

        worker_register_request = cls(
            instance_id=instance_id,
            agent_version=agent_version,
            python_version=python_version,
            platform=platform,
            boot_id=boot_id,
            observed_address=observed_address,
        )

        worker_register_request.additional_properties = d
        return worker_register_request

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
