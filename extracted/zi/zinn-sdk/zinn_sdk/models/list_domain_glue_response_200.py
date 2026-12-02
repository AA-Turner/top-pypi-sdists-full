from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.glue_record import GlueRecord


T = TypeVar("T", bound="ListDomainGlueResponse200")


@_attrs_define
class ListDomainGlueResponse200:
    """
    Attributes:
        glue (list[GlueRecord]):
    """

    glue: list[GlueRecord]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        glue = []
        for glue_item_data in self.glue:
            glue_item = glue_item_data.to_dict()
            glue.append(glue_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "glue": glue,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.glue_record import GlueRecord  # noqa: PLC0415

        d = dict(src_dict)
        glue = []
        _glue = d.pop("glue")
        for glue_item_data in _glue:
            glue_item = GlueRecord.from_dict(glue_item_data)

            glue.append(glue_item)

        list_domain_glue_response_200 = cls(
            glue=glue,
        )

        list_domain_glue_response_200.additional_properties = d
        return list_domain_glue_response_200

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
