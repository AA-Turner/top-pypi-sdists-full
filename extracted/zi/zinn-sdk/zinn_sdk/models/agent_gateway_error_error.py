from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agent_gateway_error_error_zinn_failure import AgentGatewayErrorErrorZinnFailure


T = TypeVar("T", bound="AgentGatewayErrorError")


@_attrs_define
class AgentGatewayErrorError:
    """
    Attributes:
        message (str):
        type_ (str):
        code (str):
        zinn_failure (AgentGatewayErrorErrorZinnFailure | Unset):
    """

    message: str
    type_: str
    code: str
    zinn_failure: AgentGatewayErrorErrorZinnFailure | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        type_ = self.type_

        code = self.code

        zinn_failure: dict[str, Any] | Unset = UNSET
        if not isinstance(self.zinn_failure, Unset):
            zinn_failure = self.zinn_failure.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "message": message,
                "type": type_,
                "code": code,
            }
        )
        if zinn_failure is not UNSET:
            field_dict["zinn_failure"] = zinn_failure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_gateway_error_error_zinn_failure import AgentGatewayErrorErrorZinnFailure  # noqa: PLC0415

        d = dict(src_dict)
        message = d.pop("message")

        type_ = d.pop("type")

        code = d.pop("code")

        _zinn_failure = d.pop("zinn_failure", UNSET)
        zinn_failure: AgentGatewayErrorErrorZinnFailure | Unset
        if isinstance(_zinn_failure, Unset):
            zinn_failure = UNSET
        else:
            zinn_failure = AgentGatewayErrorErrorZinnFailure.from_dict(_zinn_failure)

        agent_gateway_error_error = cls(
            message=message,
            type_=type_,
            code=code,
            zinn_failure=zinn_failure,
        )

        agent_gateway_error_error.additional_properties = d
        return agent_gateway_error_error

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
