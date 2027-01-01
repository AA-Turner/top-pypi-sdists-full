from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="BashResult")


@_attrs_define
class BashResult:
    """
    Attributes:
        ok (bool):
        exit_code (int | None): `null` when killed at its timeout, or stopped (`stopCommand`).
        stdout (str): At most 1 MiB, as stderr. Past it, a command with an `id` keeps its start
            and its end, a line between them saying how much is left out, as
            `notice` does; one without is killed (`output_too_large`).
        stderr (str):
        timed_out (bool):
        notice (str | Unset): What the caller should know of the run: that it had no access to the platform's APIs, or
            that the middle of its output is left out.
    """

    ok: bool
    exit_code: int | None
    stdout: str
    stderr: str
    timed_out: bool
    notice: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        exit_code: int | None
        exit_code = self.exit_code

        stdout = self.stdout

        stderr = self.stderr

        timed_out = self.timed_out

        notice = self.notice

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "exitCode": exit_code,
                "stdout": stdout,
                "stderr": stderr,
                "timedOut": timed_out,
            }
        )
        if notice is not UNSET:
            field_dict["notice"] = notice

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        def _parse_exit_code(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        exit_code = _parse_exit_code(d.pop("exitCode"))

        stdout = d.pop("stdout")

        stderr = d.pop("stderr")

        timed_out = d.pop("timedOut")

        notice = d.pop("notice", UNSET)

        bash_result = cls(
            ok=ok,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            timed_out=timed_out,
            notice=notice,
        )

        bash_result.additional_properties = d
        return bash_result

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
