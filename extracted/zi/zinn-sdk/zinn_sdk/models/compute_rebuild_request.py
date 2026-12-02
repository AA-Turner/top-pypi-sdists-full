from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeRebuildRequest")


@_attrs_define
class ComputeRebuildRequest:
    """⛔ **Destructive.** `confirm` must be the server's exact name. It is checked server-side, not merely in a dialog: a
    confirmation a client alone enforces is a confirmation an API caller skips, and this one reinstalls the operating
    system over everything on the disk.

        Attributes:
            operating_system (str): Which image to install, as the provider names it. ⛔ Never a string a screen or a
                customer composed — an OS token we guessed would wipe the machine and reinstall the wrong thing, which is why no
                adapter advertises rebuild until the provider's own list is read.
            confirm (str): The server's `name`, typed by the customer. Compared **case-sensitively** after surrounding
                whitespace and nothing else, so a client that forgave more would enable the button on input the engine then
                refuses.
    """

    operating_system: str
    confirm: str

    def to_dict(self) -> dict[str, Any]:
        operating_system = self.operating_system

        confirm = self.confirm

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "operating_system": operating_system,
                "confirm": confirm,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        operating_system = d.pop("operating_system")

        confirm = d.pop("confirm")

        compute_rebuild_request = cls(
            operating_system=operating_system,
            confirm=confirm,
        )

        return compute_rebuild_request
