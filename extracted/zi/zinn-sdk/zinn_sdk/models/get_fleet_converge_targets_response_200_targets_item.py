from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_fleet_converge_targets_response_200_targets_item_source import (
    GetFleetConvergeTargetsResponse200TargetsItemSource,
)
from ..models.get_fleet_converge_targets_response_200_targets_item_stack import (
    GetFleetConvergeTargetsResponse200TargetsItemStack,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="GetFleetConvergeTargetsResponse200TargetsItem")


@_attrs_define
class GetFleetConvergeTargetsResponse200TargetsItem:
    """
    Attributes:
        hostname (str):
        address (str):
        source (GetFleetConvergeTargetsResponse200TargetsItemSource): Whether the address came from the cloud provider
            or from the worker's own recorded value.
        status (str | Unset): The worker's engine status. The converge workflow orders a box that is being retired
            (`draining`, `down`) after every serving box, so a failure specific to it cannot halt the healthy fleet.
        web_server (str | Unset): s1014 VPS-RANGES r15. The box's web server. `openlitespeed` is a customer's own server
            on the standard, no-licence stack: the converge runs it with `ZINN_STANDARD_STACK=true`. `litespeed` on a
            customer's own server (`stack: standard`) is LiteSpeed Enterprise on the standard stack (no CloudLinux, Imunify
            or KernelCare).
        stack (GetFleetConvergeTargetsResponse200TargetsItemStack | Unset): s1014 CLOUDPANEL r9. `standard` for every
            customer's own server and every OpenLiteSpeed box: the converge runs `ZINN_STANDARD_STACK=true` with
            `ZINN_WEB_SERVER` = `web_server`, so a customer box never gets the fleet's licensed products or an OS
            conversion. Empty for a fleet box (the fleet stack).
        converge_user (str | Unset): s1014 VPS-RANGES r16. The account the converge signs in as: `root` on every fleet
            box; a passwordless-sudo user on a supplier whose images refuse root over SSH (Google Compute Engine: `zinn`),
            with the play run through `become`. Root SSH is never enabled for it.
    """

    hostname: str
    address: str
    source: GetFleetConvergeTargetsResponse200TargetsItemSource
    status: str | Unset = UNSET
    web_server: str | Unset = UNSET
    stack: GetFleetConvergeTargetsResponse200TargetsItemStack | Unset = UNSET
    converge_user: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        address = self.address

        source = self.source.value

        status = self.status

        web_server = self.web_server

        stack: str | Unset = UNSET
        if not isinstance(self.stack, Unset):
            stack = self.stack.value

        converge_user = self.converge_user

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "address": address,
                "source": source,
            }
        )
        if status is not UNSET:
            field_dict["status"] = status
        if web_server is not UNSET:
            field_dict["web_server"] = web_server
        if stack is not UNSET:
            field_dict["stack"] = stack
        if converge_user is not UNSET:
            field_dict["converge_user"] = converge_user

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hostname = d.pop("hostname")

        address = d.pop("address")

        source = GetFleetConvergeTargetsResponse200TargetsItemSource(d.pop("source"))

        status = d.pop("status", UNSET)

        web_server = d.pop("web_server", UNSET)

        _stack = d.pop("stack", UNSET)
        stack: GetFleetConvergeTargetsResponse200TargetsItemStack | Unset
        if isinstance(_stack, Unset):
            stack = UNSET
        else:
            stack = GetFleetConvergeTargetsResponse200TargetsItemStack(_stack)

        converge_user = d.pop("converge_user", UNSET)

        get_fleet_converge_targets_response_200_targets_item = cls(
            hostname=hostname,
            address=address,
            source=source,
            status=status,
            web_server=web_server,
            stack=stack,
            converge_user=converge_user,
        )

        get_fleet_converge_targets_response_200_targets_item.additional_properties = d
        return get_fleet_converge_targets_response_200_targets_item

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
