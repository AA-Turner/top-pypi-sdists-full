from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressCliResult")


@_attrs_define
class SiteWordPressCliResult:
    """One WP-CLI console invocation. ⛔ A non-zero `exit_code` is still a `200`.

    Attributes:
        argv (list[str]): What actually ran, after the allow-list normalised it — echoed back so `wp plugin list` and
            `plugin list` are visibly the same command.
        exit_code (int): WP-CLI's exit code. `0` is success. Example: 0.
        stdout (str): What WP-CLI printed, up to the console's cap.
        stderr (str): WP-CLI's diagnostics, carried **separately** and never merged into `stdout` — WP-CLI writes PHP
            notices here on runs that succeed, so folding them together would corrupt the JSON of every `--format=json`
            read.
        truncated (bool): True when `stdout` was cut at the cap. ⛔ Stated rather than hidden: a silently cut-off JSON
            document is worse than none, because it nearly parses.
    """

    argv: list[str]
    exit_code: int
    stdout: str
    stderr: str
    truncated: bool

    def to_dict(self) -> dict[str, Any]:
        argv = self.argv

        exit_code = self.exit_code

        stdout = self.stdout

        stderr = self.stderr

        truncated = self.truncated

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "argv": argv,
                "exit_code": exit_code,
                "stdout": stdout,
                "stderr": stderr,
                "truncated": truncated,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        argv = cast(list[str], d.pop("argv"))

        exit_code = d.pop("exit_code")

        stdout = d.pop("stdout")

        stderr = d.pop("stderr")

        truncated = d.pop("truncated")

        site_word_press_cli_result = cls(
            argv=argv,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr,
            truncated=truncated,
        )

        return site_word_press_cli_result
