from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.workspace_roles_instance_hub_additional_property_type_0 import (
    WorkspaceRolesInstanceHubAdditionalPropertyType0,
)

if TYPE_CHECKING:
    from ..models.workspace_roles_instance_hub_additional_property_type_1 import (
        WorkspaceRolesInstanceHubAdditionalPropertyType1,
    )


T = TypeVar("T", bound="WorkspaceRolesInstanceHub")


@_attrs_define
class WorkspaceRolesInstanceHub:
    """The instance's own Hub setting of each role that has one. In `roles` a workspace override replaces it."""

    additional_properties: Dict[
        str, Union["WorkspaceRolesInstanceHubAdditionalPropertyType1", WorkspaceRolesInstanceHubAdditionalPropertyType0]
    ] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        pass

        field_dict: Dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            if isinstance(prop, WorkspaceRolesInstanceHubAdditionalPropertyType0):
                field_dict[prop_name] = prop.value

            else:
                field_dict[prop_name] = prop.to_dict()

        field_dict.update({})

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.workspace_roles_instance_hub_additional_property_type_1 import (
            WorkspaceRolesInstanceHubAdditionalPropertyType1,
        )

        d = src_dict.copy()
        workspace_roles_instance_hub = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():

            def _parse_additional_property(
                data: object,
            ) -> Union[
                "WorkspaceRolesInstanceHubAdditionalPropertyType1", WorkspaceRolesInstanceHubAdditionalPropertyType0
            ]:
                try:
                    if not isinstance(data, str):
                        raise TypeError()
                    additional_property_type_0 = WorkspaceRolesInstanceHubAdditionalPropertyType0(data)

                    return additional_property_type_0
                except:  # noqa: E722
                    pass
                if not isinstance(data, dict):
                    raise TypeError()
                additional_property_type_1 = WorkspaceRolesInstanceHubAdditionalPropertyType1.from_dict(data)

                return additional_property_type_1

            additional_property = _parse_additional_property(prop_dict)

            additional_properties[prop_name] = additional_property

        workspace_roles_instance_hub.additional_properties = additional_properties
        return workspace_roles_instance_hub

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(
        self, key: str
    ) -> Union["WorkspaceRolesInstanceHubAdditionalPropertyType1", WorkspaceRolesInstanceHubAdditionalPropertyType0]:
        return self.additional_properties[key]

    def __setitem__(
        self,
        key: str,
        value: Union[
            "WorkspaceRolesInstanceHubAdditionalPropertyType1", WorkspaceRolesInstanceHubAdditionalPropertyType0
        ],
    ) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
