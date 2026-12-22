from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_default_schedule_handlers_response_200_success_success_handler_extra_args import (
        GetDefaultScheduleHandlersResponse200SuccessSuccessHandlerExtraArgs,
    )


T = TypeVar("T", bound="GetDefaultScheduleHandlersResponse200Success")


@_attrs_define
class GetDefaultScheduleHandlersResponse200Success:
    """
    Attributes:
        success_handler_path (Union[Unset, str]):
        success_handler_extra_args (Union[Unset, None,
            GetDefaultScheduleHandlersResponse200SuccessSuccessHandlerExtraArgs]):
    """

    success_handler_path: Union[Unset, str] = UNSET
    success_handler_extra_args: Union[
        Unset, None, "GetDefaultScheduleHandlersResponse200SuccessSuccessHandlerExtraArgs"
    ] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        success_handler_path = self.success_handler_path
        success_handler_extra_args: Union[Unset, None, Dict[str, Any]] = UNSET
        if not isinstance(self.success_handler_extra_args, Unset):
            success_handler_extra_args = (
                self.success_handler_extra_args.to_dict() if self.success_handler_extra_args else None
            )

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if success_handler_path is not UNSET:
            field_dict["successHandlerPath"] = success_handler_path
        if success_handler_extra_args is not UNSET:
            field_dict["successHandlerExtraArgs"] = success_handler_extra_args

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_default_schedule_handlers_response_200_success_success_handler_extra_args import (
            GetDefaultScheduleHandlersResponse200SuccessSuccessHandlerExtraArgs,
        )

        d = src_dict.copy()
        success_handler_path = d.pop("successHandlerPath", UNSET)

        _success_handler_extra_args = d.pop("successHandlerExtraArgs", UNSET)
        success_handler_extra_args: Union[
            Unset, None, GetDefaultScheduleHandlersResponse200SuccessSuccessHandlerExtraArgs
        ]
        if _success_handler_extra_args is None:
            success_handler_extra_args = None
        elif isinstance(_success_handler_extra_args, Unset):
            success_handler_extra_args = UNSET
        else:
            success_handler_extra_args = GetDefaultScheduleHandlersResponse200SuccessSuccessHandlerExtraArgs.from_dict(
                _success_handler_extra_args
            )

        get_default_schedule_handlers_response_200_success = cls(
            success_handler_path=success_handler_path,
            success_handler_extra_args=success_handler_extra_args,
        )

        get_default_schedule_handlers_response_200_success.additional_properties = d
        return get_default_schedule_handlers_response_200_success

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
