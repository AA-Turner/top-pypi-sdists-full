from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComposerRun")


@_attrs_define
class ComposerRun:
    """
    Attributes:
        argv (list[str]): The arguments Composer ran with (after the panel added `--no-scripts`).
        write (bool):
        exit_code (int):
        output (str): The end of what Composer printed (60,000 characters at most).
        truncated (bool):
    """

    argv: list[str]
    write: bool
    exit_code: int
    output: str
    truncated: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        argv = self.argv

        write = self.write

        exit_code = self.exit_code

        output = self.output

        truncated = self.truncated

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "argv": argv,
                "write": write,
                "exit_code": exit_code,
                "output": output,
                "truncated": truncated,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        argv = cast(list[str], d.pop("argv"))

        write = d.pop("write")

        exit_code = d.pop("exit_code")

        output = d.pop("output")

        truncated = d.pop("truncated")

        composer_run = cls(
            argv=argv,
            write=write,
            exit_code=exit_code,
            output=output,
            truncated=truncated,
        )

        composer_run.additional_properties = d
        return composer_run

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
