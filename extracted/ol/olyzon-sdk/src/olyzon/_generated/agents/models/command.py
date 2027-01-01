from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.command_kind import CommandKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="Command")


@_attrs_define
class Command:
    """A command a person may type as a message, `/name arguments`: a system
    command (docs/adr/0015), or a prompt or a skill of a service of the
    conversation's mode (docs/adr/0030).

        Attributes:
            kind (CommandKind): What a command is (docs/adr/0030): `system`, the service's own, handled
                by it (docs/adr/0015); `prompt`, a service's prompt, its template filled
                with the arguments, by position; `skill`, a service's skill, its
                instructions given to the agent with the arguments.
            name (str):
            description (str):
            service (str | Unset): The service whose prompt or skill it is, by the SDK's name.
            argument_hint (str | Unset): What to type after the name, for screens' autocomplete.
    """

    kind: CommandKind
    name: str
    description: str
    service: str | Unset = UNSET
    argument_hint: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        name = self.name

        description = self.description

        service = self.service

        argument_hint = self.argument_hint

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "name": name,
                "description": description,
            }
        )
        if service is not UNSET:
            field_dict["service"] = service
        if argument_hint is not UNSET:
            field_dict["argumentHint"] = argument_hint

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = CommandKind(d.pop("kind"))

        name = d.pop("name")

        description = d.pop("description")

        service = d.pop("service", UNSET)

        argument_hint = d.pop("argumentHint", UNSET)

        command = cls(
            kind=kind,
            name=name,
            description=description,
            service=service,
            argument_hint=argument_hint,
        )

        command.additional_properties = d
        return command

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
