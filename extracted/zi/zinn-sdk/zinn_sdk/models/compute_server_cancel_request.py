from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeServerCancelRequest")


@_attrs_define
class ComputeServerCancelRequest:
    """P3-003. `confirm` is the server's exact `name`, checked server-side. Required only while live sites are on the
    server; without it (or with a different name) the cancel is refused with 422
    `refusal.compute.cancelServerWithSites`.

        Attributes:
            confirm (str | Unset): The server's `name`, typed by the customer. Compared case-sensitively after trimming
                surrounding whitespace.
    """

    confirm: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        confirm = self.confirm

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if confirm is not UNSET:
            field_dict["confirm"] = confirm

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        confirm = d.pop("confirm", UNSET)

        compute_server_cancel_request = cls(
            confirm=confirm,
        )

        return compute_server_cancel_request
