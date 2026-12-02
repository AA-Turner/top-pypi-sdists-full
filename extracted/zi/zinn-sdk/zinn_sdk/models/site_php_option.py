from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePhpOption")


@_attrs_define
class SitePhpOption:
    """One `php.ini` setting, described by the machine so a client can render the right control and validate against what
    will actually be accepted.

        Attributes:
            name (str):  Example: memory_limit.
            kind (str): The machine's own vocabulary for how to render it — `bool`, `list` (choose from `choices`) or
                `value` (free text). Example: list.
            default (str): What the machine uses when the site sets nothing. Example: 128M.
            value (None | str): The site's override, or `null` when it is **inheriting** the default. Not flattened to the
                default's text: setting `128M` and inheriting `128M` are different facts, and only the first survives a change
                of the platform default. Example: 256M.
            choices (list[str]): The legal values when `kind` is `list`; empty otherwise. Example: ['64M', '128M', '192M',
                '256M', '368M', '512M'].
            description (str): The machine's own sentence explaining the setting.
    """

    name: str
    kind: str
    default: str
    value: None | str
    choices: list[str]
    description: str

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        kind = self.kind

        default = self.default

        value: None | str
        value = self.value

        choices = self.choices

        description = self.description

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "kind": kind,
                "default": default,
                "value": value,
                "choices": choices,
                "description": description,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        kind = d.pop("kind")

        default = d.pop("default")

        def _parse_value(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        value = _parse_value(d.pop("value"))

        choices = cast(list[str], d.pop("choices"))

        description = d.pop("description")

        site_php_option = cls(
            name=name,
            kind=kind,
            default=default,
            value=value,
            choices=choices,
            description=description,
        )

        return site_php_option
