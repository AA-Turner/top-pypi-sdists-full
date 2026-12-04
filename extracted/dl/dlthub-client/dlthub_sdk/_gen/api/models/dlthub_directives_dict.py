from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.dlthub_directives_dict_env import DlthubDirectivesDictEnv


T = TypeVar("T", bound="DlthubDirectivesDict")


@_attrs_define
class DlthubDirectivesDict:
    """
    Attributes:
        drop_privileges (bool):
        env (DlthubDirectivesDictEnv):
        port (int | Unset):
    """

    drop_privileges: bool
    env: DlthubDirectivesDictEnv
    port: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        drop_privileges = self.drop_privileges

        env = self.env.to_dict()

        port = self.port

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "drop_privileges": drop_privileges,
                "env": env,
            }
        )
        if port is not UNSET:
            field_dict["port"] = port

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.dlthub_directives_dict_env import (
            DlthubDirectivesDictEnv,  # noqa: PLC0415
        )

        d = dict(src_dict)
        drop_privileges = d.pop("drop_privileges")

        env = DlthubDirectivesDictEnv.from_dict(d.pop("env"))

        port = d.pop("port", UNSET)

        dlthub_directives_dict = cls(
            drop_privileges=drop_privileges,
            env=env,
            port=port,
        )

        dlthub_directives_dict.additional_properties = d
        return dlthub_directives_dict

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
