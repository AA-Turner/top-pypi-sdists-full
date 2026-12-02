from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.admin_compute_server_add_on_type_0_state import AdminComputeServerAddOnType0State

T = TypeVar("T", bound="AdminComputeServerAddOnType0")


@_attrs_define
class AdminComputeServerAddOnType0:
    """The machine's NEWEST add-on attempt, in any state (`docs/1104` §7), or `null` when it never had one. List only. ⭐
    Shown so staff see a `failed` install and its reason, which the customer read as a bare machine until 2026-10-21.
    Never licence key material or a credential path.

        Attributes:
            code (str):
            state (AdminComputeServerAddOnType0State):
            install_step (str):
            message (str):
    """

    code: str
    state: AdminComputeServerAddOnType0State
    install_step: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        state = self.state.value

        install_step = self.install_step

        message = self.message

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "state": state,
                "install_step": install_step,
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        state = AdminComputeServerAddOnType0State(d.pop("state"))

        install_step = d.pop("install_step")

        message = d.pop("message")

        admin_compute_server_add_on_type_0 = cls(
            code=code,
            state=state,
            install_step=install_step,
            message=message,
        )

        return admin_compute_server_add_on_type_0
