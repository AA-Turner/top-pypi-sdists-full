from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.visibility_audit import VisibilityAudit
    from ..models.visibility_target import VisibilityTarget


T = TypeVar("T", bound="VisibilityAuditList")


@_attrs_define
class VisibilityAuditList:
    """
    Attributes:
        audits (list[VisibilityAudit]):
        count (int):
        target (VisibilityTarget | Unset): A domain this organisation is watching, and how.
    """

    audits: list[VisibilityAudit]
    count: int
    target: VisibilityTarget | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        audits = []
        for audits_item_data in self.audits:
            audits_item = audits_item_data.to_dict()
            audits.append(audits_item)

        count = self.count

        target: dict[str, Any] | Unset = UNSET
        if not isinstance(self.target, Unset):
            target = self.target.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "audits": audits,
                "count": count,
            }
        )
        if target is not UNSET:
            field_dict["target"] = target

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visibility_audit import VisibilityAudit  # noqa: PLC0415
        from ..models.visibility_target import VisibilityTarget  # noqa: PLC0415

        d = dict(src_dict)
        audits = []
        _audits = d.pop("audits")
        for audits_item_data in _audits:
            audits_item = VisibilityAudit.from_dict(audits_item_data)

            audits.append(audits_item)

        count = d.pop("count")

        _target = d.pop("target", UNSET)
        target: VisibilityTarget | Unset
        if isinstance(_target, Unset):
            target = UNSET
        else:
            target = VisibilityTarget.from_dict(_target)

        visibility_audit_list = cls(
            audits=audits,
            count=count,
            target=target,
        )

        visibility_audit_list.additional_properties = d
        return visibility_audit_list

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
