from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.blueprint_version_create_spec import BlueprintVersionCreateSpec


T = TypeVar("T", bound="BlueprintVersionCreate")


@_attrs_define
class BlueprintVersionCreate:
    """
    Attributes:
        spec (BlueprintVersionCreateSpec): The **complete** spec for the new version — the screen sends back what it
            loaded, edited. `plugins.must_use` entries must be plain wp.org slugs.
    """

    spec: BlueprintVersionCreateSpec
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        spec = self.spec.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "spec": spec,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.blueprint_version_create_spec import BlueprintVersionCreateSpec  # noqa: PLC0415

        d = dict(src_dict)
        spec = BlueprintVersionCreateSpec.from_dict(d.pop("spec"))

        blueprint_version_create = cls(
            spec=spec,
        )

        blueprint_version_create.additional_properties = d
        return blueprint_version_create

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
