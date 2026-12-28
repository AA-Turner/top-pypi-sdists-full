from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_app import ContainerApp
    from ..models.start_container_domain_one_step_response_200_record import (
        StartContainerDomainOneStepResponse200Record,
    )


T = TypeVar("T", bound="StartContainerDomainOneStepResponse200")


@_attrs_define
class StartContainerDomainOneStepResponse200:
    """
    Attributes:
        hostname (str):
        one_step (bool):
        provider (str): The DNS host's name, empty when not known.
        apply_url (str): The signed address at the DNS host, empty when `one_step` is false.
        control_panel_url (str): Where the DNS host edits records by hand, empty when not known.
        record (StartContainerDomainOneStepResponse200Record):
        app (ContainerApp):
    """

    hostname: str
    one_step: bool
    provider: str
    apply_url: str
    control_panel_url: str
    record: StartContainerDomainOneStepResponse200Record
    app: ContainerApp
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        one_step = self.one_step

        provider = self.provider

        apply_url = self.apply_url

        control_panel_url = self.control_panel_url

        record = self.record.to_dict()

        app = self.app.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "one_step": one_step,
                "provider": provider,
                "apply_url": apply_url,
                "control_panel_url": control_panel_url,
                "record": record,
                "app": app,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app import ContainerApp  # noqa: PLC0415
        from ..models.start_container_domain_one_step_response_200_record import (
            StartContainerDomainOneStepResponse200Record,  # noqa: PLC0415
        )

        d = dict(src_dict)
        hostname = d.pop("hostname")

        one_step = d.pop("one_step")

        provider = d.pop("provider")

        apply_url = d.pop("apply_url")

        control_panel_url = d.pop("control_panel_url")

        record = StartContainerDomainOneStepResponse200Record.from_dict(d.pop("record"))

        app = ContainerApp.from_dict(d.pop("app"))

        start_container_domain_one_step_response_200 = cls(
            hostname=hostname,
            one_step=one_step,
            provider=provider,
            apply_url=apply_url,
            control_panel_url=control_panel_url,
            record=record,
            app=app,
        )

        start_container_domain_one_step_response_200.additional_properties = d
        return start_container_domain_one_step_response_200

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
