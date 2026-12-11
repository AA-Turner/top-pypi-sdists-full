from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.test_autoscaling_json_body_integration_type import TestAutoscalingJsonBodyIntegrationType
from ..types import UNSET, Unset

T = TypeVar("T", bound="TestAutoscalingJsonBodyIntegration")


@_attrs_define
class TestAutoscalingJsonBodyIntegration:
    """The integration to run, as in the worker group's autoscaling config

    Attributes:
        type (TestAutoscalingJsonBodyIntegrationType):
        path (Union[Unset, str]):
        tag (Union[Unset, str]):
        namespace (Union[Unset, str]): kubernetes only, defaults to the server's own namespace
        deployment (Union[Unset, str]): kubernetes only, defaults to windmill-workers-<worker group>
    """

    type: TestAutoscalingJsonBodyIntegrationType
    path: Union[Unset, str] = UNSET
    tag: Union[Unset, str] = UNSET
    namespace: Union[Unset, str] = UNSET
    deployment: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        type = self.type.value

        path = self.path
        tag = self.tag
        namespace = self.namespace
        deployment = self.deployment

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type,
            }
        )
        if path is not UNSET:
            field_dict["path"] = path
        if tag is not UNSET:
            field_dict["tag"] = tag
        if namespace is not UNSET:
            field_dict["namespace"] = namespace
        if deployment is not UNSET:
            field_dict["deployment"] = deployment

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        type = TestAutoscalingJsonBodyIntegrationType(d.pop("type"))

        path = d.pop("path", UNSET)

        tag = d.pop("tag", UNSET)

        namespace = d.pop("namespace", UNSET)

        deployment = d.pop("deployment", UNSET)

        test_autoscaling_json_body_integration = cls(
            type=type,
            path=path,
            tag=tag,
            namespace=namespace,
            deployment=deployment,
        )

        test_autoscaling_json_body_integration.additional_properties = d
        return test_autoscaling_json_body_integration

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
