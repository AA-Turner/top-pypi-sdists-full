from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_default_schedule_handlers_response_200_error_error_handler_extra_args import (
        GetDefaultScheduleHandlersResponse200ErrorErrorHandlerExtraArgs,
    )


T = TypeVar("T", bound="GetDefaultScheduleHandlersResponse200Error")


@_attrs_define
class GetDefaultScheduleHandlersResponse200Error:
    """
    Attributes:
        ws_error_handler_muted (Union[Unset, None, bool]):
        error_handler_path (Union[Unset, str]):
        error_handler_extra_args (Union[Unset, None, GetDefaultScheduleHandlersResponse200ErrorErrorHandlerExtraArgs]):
        failed_times (Union[Unset, None, int]):
        failed_exact (Union[Unset, None, bool]):
    """

    ws_error_handler_muted: Union[Unset, None, bool] = UNSET
    error_handler_path: Union[Unset, str] = UNSET
    error_handler_extra_args: Union[
        Unset, None, "GetDefaultScheduleHandlersResponse200ErrorErrorHandlerExtraArgs"
    ] = UNSET
    failed_times: Union[Unset, None, int] = UNSET
    failed_exact: Union[Unset, None, bool] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        ws_error_handler_muted = self.ws_error_handler_muted
        error_handler_path = self.error_handler_path
        error_handler_extra_args: Union[Unset, None, Dict[str, Any]] = UNSET
        if not isinstance(self.error_handler_extra_args, Unset):
            error_handler_extra_args = (
                self.error_handler_extra_args.to_dict() if self.error_handler_extra_args else None
            )

        failed_times = self.failed_times
        failed_exact = self.failed_exact

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if ws_error_handler_muted is not UNSET:
            field_dict["wsErrorHandlerMuted"] = ws_error_handler_muted
        if error_handler_path is not UNSET:
            field_dict["errorHandlerPath"] = error_handler_path
        if error_handler_extra_args is not UNSET:
            field_dict["errorHandlerExtraArgs"] = error_handler_extra_args
        if failed_times is not UNSET:
            field_dict["failedTimes"] = failed_times
        if failed_exact is not UNSET:
            field_dict["failedExact"] = failed_exact

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_default_schedule_handlers_response_200_error_error_handler_extra_args import (
            GetDefaultScheduleHandlersResponse200ErrorErrorHandlerExtraArgs,
        )

        d = src_dict.copy()
        ws_error_handler_muted = d.pop("wsErrorHandlerMuted", UNSET)

        error_handler_path = d.pop("errorHandlerPath", UNSET)

        _error_handler_extra_args = d.pop("errorHandlerExtraArgs", UNSET)
        error_handler_extra_args: Union[Unset, None, GetDefaultScheduleHandlersResponse200ErrorErrorHandlerExtraArgs]
        if _error_handler_extra_args is None:
            error_handler_extra_args = None
        elif isinstance(_error_handler_extra_args, Unset):
            error_handler_extra_args = UNSET
        else:
            error_handler_extra_args = GetDefaultScheduleHandlersResponse200ErrorErrorHandlerExtraArgs.from_dict(
                _error_handler_extra_args
            )

        failed_times = d.pop("failedTimes", UNSET)

        failed_exact = d.pop("failedExact", UNSET)

        get_default_schedule_handlers_response_200_error = cls(
            ws_error_handler_muted=ws_error_handler_muted,
            error_handler_path=error_handler_path,
            error_handler_extra_args=error_handler_extra_args,
            failed_times=failed_times,
            failed_exact=failed_exact,
        )

        get_default_schedule_handlers_response_200_error.additional_properties = d
        return get_default_schedule_handlers_response_200_error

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
