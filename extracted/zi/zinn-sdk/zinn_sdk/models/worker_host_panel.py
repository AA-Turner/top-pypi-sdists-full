from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.worker_host_panel_status import WorkerHostPanelStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="WorkerHostPanel")


@_attrs_define
class WorkerHostPanel:
    """
    Attributes:
        kind (str):
        status (WorkerHostPanelStatus):
        vault_pointer (str | Unset): A Vault **path**, never a credential (§2.4).
        url (str | Unset):
    """

    kind: str
    status: WorkerHostPanelStatus
    vault_pointer: str | Unset = UNSET
    url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        status = self.status.value

        vault_pointer = self.vault_pointer

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "status": status,
            }
        )
        if vault_pointer is not UNSET:
            field_dict["vault_pointer"] = vault_pointer
        if url is not UNSET:
            field_dict["url"] = url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        status = WorkerHostPanelStatus(d.pop("status"))

        vault_pointer = d.pop("vault_pointer", UNSET)

        url = d.pop("url", UNSET)

        worker_host_panel = cls(
            kind=kind,
            status=status,
            vault_pointer=vault_pointer,
            url=url,
        )

        worker_host_panel.additional_properties = d
        return worker_host_panel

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
