from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cms_target_probe_result_suitability import CmsTargetProbeResultSuitability

T = TypeVar("T", bound="CmsTargetProbeResult")


@_attrs_define
class CmsTargetProbeResult:
    """What a Test-connection press found. ⛔ A failure is a 200 carrying `reachable: false` and a reason, not an error
    status — "we could not reach it" is the answer to the question that was asked.

        Attributes:
            site_id (UUID):
            reachable (bool):
            identity (str):
            code (str):
            detail (str):
            suitability (CmsTargetProbeResultSuitability):
    """

    site_id: UUID
    reachable: bool
    identity: str
    code: str
    detail: str
    suitability: CmsTargetProbeResultSuitability
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        reachable = self.reachable

        identity = self.identity

        code = self.code

        detail = self.detail

        suitability = self.suitability.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "reachable": reachable,
                "identity": identity,
                "code": code,
                "detail": detail,
                "suitability": suitability,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        reachable = d.pop("reachable")

        identity = d.pop("identity")

        code = d.pop("code")

        detail = d.pop("detail")

        suitability = CmsTargetProbeResultSuitability(d.pop("suitability"))

        cms_target_probe_result = cls(
            site_id=site_id,
            reachable=reachable,
            identity=identity,
            code=code,
            detail=detail,
            suitability=suitability,
        )

        cms_target_probe_result.additional_properties = d
        return cms_target_probe_result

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
