from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.migration_agent_tool_call_arguments import MigrationAgentToolCallArguments


T = TypeVar("T", bound="MigrationAgentToolCall")


@_attrs_define
class MigrationAgentToolCall:
    """
    Attributes:
        name (str): The action, e.g. `migration_discover` or `migration_start`.
        ok (bool): Whether it succeeded.
        arguments (MigrationAgentToolCallArguments | Unset): What it was asked to act on. Never contains a credential.
        code (str | Unset): The refusal's machine code when `ok` is false, else empty.
        claimed_unconfirmed (bool | Unset): True when the assistant asserted an approval you had not given. The action
            did not run. Shown to you rather than only logged: it is your site, and the attempt is a fact you are entitled
            to see.
    """

    name: str
    ok: bool
    arguments: MigrationAgentToolCallArguments | Unset = UNSET
    code: str | Unset = UNSET
    claimed_unconfirmed: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        ok = self.ok

        arguments: dict[str, Any] | Unset = UNSET
        if not isinstance(self.arguments, Unset):
            arguments = self.arguments.to_dict()

        code = self.code

        claimed_unconfirmed = self.claimed_unconfirmed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "ok": ok,
            }
        )
        if arguments is not UNSET:
            field_dict["arguments"] = arguments
        if code is not UNSET:
            field_dict["code"] = code
        if claimed_unconfirmed is not UNSET:
            field_dict["claimed_unconfirmed"] = claimed_unconfirmed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_agent_tool_call_arguments import MigrationAgentToolCallArguments  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        ok = d.pop("ok")

        _arguments = d.pop("arguments", UNSET)
        arguments: MigrationAgentToolCallArguments | Unset
        if isinstance(_arguments, Unset):
            arguments = UNSET
        else:
            arguments = MigrationAgentToolCallArguments.from_dict(_arguments)

        code = d.pop("code", UNSET)

        claimed_unconfirmed = d.pop("claimed_unconfirmed", UNSET)

        migration_agent_tool_call = cls(
            name=name,
            ok=ok,
            arguments=arguments,
            code=code,
            claimed_unconfirmed=claimed_unconfirmed,
        )

        migration_agent_tool_call.additional_properties = d
        return migration_agent_tool_call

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
