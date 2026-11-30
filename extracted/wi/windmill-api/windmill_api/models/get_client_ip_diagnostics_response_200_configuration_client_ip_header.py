from typing import Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetClientIpDiagnosticsResponse200ConfigurationClientIpHeader")


@_attrs_define
class GetClientIpDiagnosticsResponse200ConfigurationClientIpHeader:
    """
    Attributes:
        from_env (bool):
        value (Union[Unset, None, str]):
    """

    from_env: bool
    value: Union[Unset, None, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        from_env = self.from_env
        value = self.value

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "from_env": from_env,
            }
        )
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        from_env = d.pop("from_env")

        value = d.pop("value", UNSET)

        get_client_ip_diagnostics_response_200_configuration_client_ip_header = cls(
            from_env=from_env,
            value=value,
        )

        get_client_ip_diagnostics_response_200_configuration_client_ip_header.additional_properties = d
        return get_client_ip_diagnostics_response_200_configuration_client_ip_header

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
