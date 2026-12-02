from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.domain_vet_reason_params import DomainVetReasonParams


T = TypeVar("T", bound="DomainVetReason")


@_attrs_define
class DomainVetReason:
    """
    Attributes:
        code (str): A stable reason code; the screen renders `domainVetting.reason.<code>`.
        weight (int): Points this reason took off (negative) or added (positive).
        area (str):
        params (DomainVetReasonParams):
    """

    code: str
    weight: int
    area: str
    params: DomainVetReasonParams
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        weight = self.weight

        area = self.area

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "weight": weight,
                "area": area,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.domain_vet_reason_params import DomainVetReasonParams  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        weight = d.pop("weight")

        area = d.pop("area")

        params = DomainVetReasonParams.from_dict(d.pop("params"))

        domain_vet_reason = cls(
            code=code,
            weight=weight,
            area=area,
            params=params,
        )

        domain_vet_reason.additional_properties = d
        return domain_vet_reason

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
