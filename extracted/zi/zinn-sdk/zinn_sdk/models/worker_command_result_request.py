from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.worker_command_result_request_inventory_type_0 import WorkerCommandResultRequestInventoryType0


T = TypeVar("T", bound="WorkerCommandResultRequest")


@_attrs_define
class WorkerCommandResultRequest:
    """
    Attributes:
        ok (bool):
        result (str | Unset): One redacted line, never raw command output. Truncated keeping BOTH ENDS: a traceback puts
            its exception on the last line, so a head-only cut discards exactly the words that say what went wrong (docs/72
            D13255).
        exit_code (int | None | Unset): The process exit status, when a process ran, and the field that separates a
            VERDICT from a CRASH. `lsws_suexec.py check` exits 3 when it has looked and found a broken per-site isolation
            boundary, and something else when it could not look at all; collapsing both into `ok: false` made a Python
            traceback indistinguishable from a cross-tenant exposure and fired a CRITICAL for 27 hours on a box with no
            tenants (docs/72 D13252). Omit it when no process ran (an unknown action, a file the agent could not write) — an
            absent value is recorded as UNKNOWN, a third state, and is never backfilled with 0.
        inventory (None | Unset | WorkerCommandResultRequestInventoryType0): The document a read-only command produced:
            the software inventory for `software_inventory`, the pending updates for `update_check`, and the local site
            liveness results for `site_liveness`. A DOCUMENT rather than a result line, because `result` is capped at 255
            characters on purpose — routing forty components through it would either truncate the estate's only version
            record or repeal that cap for every action. Ignored for any other action: a document attached to a restart is a
            box volunteering something nobody asked for.
    """

    ok: bool
    result: str | Unset = UNSET
    exit_code: int | None | Unset = UNSET
    inventory: None | Unset | WorkerCommandResultRequestInventoryType0 = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.worker_command_result_request_inventory_type_0 import WorkerCommandResultRequestInventoryType0  # noqa: PLC0415

        ok = self.ok

        result = self.result

        exit_code: int | None | Unset
        if isinstance(self.exit_code, Unset):
            exit_code = UNSET
        else:
            exit_code = self.exit_code

        inventory: dict[str, Any] | None | Unset
        if isinstance(self.inventory, Unset):
            inventory = UNSET
        elif isinstance(self.inventory, WorkerCommandResultRequestInventoryType0):
            inventory = self.inventory.to_dict()
        else:
            inventory = self.inventory

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
            }
        )
        if result is not UNSET:
            field_dict["result"] = result
        if exit_code is not UNSET:
            field_dict["exit_code"] = exit_code
        if inventory is not UNSET:
            field_dict["inventory"] = inventory

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.worker_command_result_request_inventory_type_0 import WorkerCommandResultRequestInventoryType0  # noqa: PLC0415

        d = dict(src_dict)
        ok = d.pop("ok")

        result = d.pop("result", UNSET)

        def _parse_exit_code(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        exit_code = _parse_exit_code(d.pop("exit_code", UNSET))

        def _parse_inventory(data: object) -> None | Unset | WorkerCommandResultRequestInventoryType0:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                inventory_type_0 = WorkerCommandResultRequestInventoryType0.from_dict(data)

                return inventory_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | WorkerCommandResultRequestInventoryType0, data)

        inventory = _parse_inventory(d.pop("inventory", UNSET))

        worker_command_result_request = cls(
            ok=ok,
            result=result,
            exit_code=exit_code,
            inventory=inventory,
        )

        worker_command_result_request.additional_properties = d
        return worker_command_result_request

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
