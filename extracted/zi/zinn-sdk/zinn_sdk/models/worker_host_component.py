from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.worker_host_component_status import WorkerHostComponentStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="WorkerHostComponent")


@_attrs_define
class WorkerHostComponent:
    """
    Attributes:
        kind (str):
        status (WorkerHostComponentStatus):
        detail (str | Unset):
        license_expires_at (None | str | Unset):
        licence_probe (str | Unset):
        licence_detail (str | Unset):
        licence_grace_note (str | Unset):
        product (str | Unset): Which build of the component this is, when the kind alone does not say. Today only
            `imunifyav` on an `imunify` row (the free scan-only ImunifyAV on a standard-stack own server): it carries no
            licence, so its licence state is `none`, and the box gets the ImunifyAV scanner rather than Imunify360. Absent
            on every other row.
    """

    kind: str
    status: WorkerHostComponentStatus
    detail: str | Unset = UNSET
    license_expires_at: None | str | Unset = UNSET
    licence_probe: str | Unset = UNSET
    licence_detail: str | Unset = UNSET
    licence_grace_note: str | Unset = UNSET
    product: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        status = self.status.value

        detail = self.detail

        license_expires_at: None | str | Unset
        if isinstance(self.license_expires_at, Unset):
            license_expires_at = UNSET
        else:
            license_expires_at = self.license_expires_at

        licence_probe = self.licence_probe

        licence_detail = self.licence_detail

        licence_grace_note = self.licence_grace_note

        product = self.product

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "status": status,
            }
        )
        if detail is not UNSET:
            field_dict["detail"] = detail
        if license_expires_at is not UNSET:
            field_dict["license_expires_at"] = license_expires_at
        if licence_probe is not UNSET:
            field_dict["licence_probe"] = licence_probe
        if licence_detail is not UNSET:
            field_dict["licence_detail"] = licence_detail
        if licence_grace_note is not UNSET:
            field_dict["licence_grace_note"] = licence_grace_note
        if product is not UNSET:
            field_dict["product"] = product

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        status = WorkerHostComponentStatus(d.pop("status"))

        detail = d.pop("detail", UNSET)

        def _parse_license_expires_at(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        license_expires_at = _parse_license_expires_at(d.pop("license_expires_at", UNSET))

        licence_probe = d.pop("licence_probe", UNSET)

        licence_detail = d.pop("licence_detail", UNSET)

        licence_grace_note = d.pop("licence_grace_note", UNSET)

        product = d.pop("product", UNSET)

        worker_host_component = cls(
            kind=kind,
            status=status,
            detail=detail,
            license_expires_at=license_expires_at,
            licence_probe=licence_probe,
            licence_detail=licence_detail,
            licence_grace_note=licence_grace_note,
            product=product,
        )

        worker_host_component.additional_properties = d
        return worker_host_component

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
