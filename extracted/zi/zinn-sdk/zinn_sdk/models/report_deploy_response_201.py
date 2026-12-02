from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.deploy import Deploy


T = TypeVar("T", bound="ReportDeployResponse201")


@_attrs_define
class ReportDeployResponse201:
    """
    Attributes:
        data (Deploy): One commit that reached `deploy/**` on the default branch - that is, one deploy. Carries no
            secrets, no kubeconfig, no rendered manifests and no customer hostnames (docs/68 section 1).
    """

    data: Deploy
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.deploy import Deploy  # noqa: PLC0415

        d = dict(src_dict)
        data = Deploy.from_dict(d.pop("data"))

        report_deploy_response_201 = cls(
            data=data,
        )

        report_deploy_response_201.additional_properties = d
        return report_deploy_response_201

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
