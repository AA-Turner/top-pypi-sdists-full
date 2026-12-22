from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_default_schedule_handlers_response_200_recovery_recovery_handler_extra_args import (
        GetDefaultScheduleHandlersResponse200RecoveryRecoveryHandlerExtraArgs,
    )


T = TypeVar("T", bound="GetDefaultScheduleHandlersResponse200Recovery")


@_attrs_define
class GetDefaultScheduleHandlersResponse200Recovery:
    """
    Attributes:
        recovery_handler_path (Union[Unset, str]):
        recovery_handler_extra_args (Union[Unset, None,
            GetDefaultScheduleHandlersResponse200RecoveryRecoveryHandlerExtraArgs]):
        recovered_times (Union[Unset, None, int]):
    """

    recovery_handler_path: Union[Unset, str] = UNSET
    recovery_handler_extra_args: Union[
        Unset, None, "GetDefaultScheduleHandlersResponse200RecoveryRecoveryHandlerExtraArgs"
    ] = UNSET
    recovered_times: Union[Unset, None, int] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        recovery_handler_path = self.recovery_handler_path
        recovery_handler_extra_args: Union[Unset, None, Dict[str, Any]] = UNSET
        if not isinstance(self.recovery_handler_extra_args, Unset):
            recovery_handler_extra_args = (
                self.recovery_handler_extra_args.to_dict() if self.recovery_handler_extra_args else None
            )

        recovered_times = self.recovered_times

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if recovery_handler_path is not UNSET:
            field_dict["recoveryHandlerPath"] = recovery_handler_path
        if recovery_handler_extra_args is not UNSET:
            field_dict["recoveryHandlerExtraArgs"] = recovery_handler_extra_args
        if recovered_times is not UNSET:
            field_dict["recoveredTimes"] = recovered_times

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_default_schedule_handlers_response_200_recovery_recovery_handler_extra_args import (
            GetDefaultScheduleHandlersResponse200RecoveryRecoveryHandlerExtraArgs,
        )

        d = src_dict.copy()
        recovery_handler_path = d.pop("recoveryHandlerPath", UNSET)

        _recovery_handler_extra_args = d.pop("recoveryHandlerExtraArgs", UNSET)
        recovery_handler_extra_args: Union[
            Unset, None, GetDefaultScheduleHandlersResponse200RecoveryRecoveryHandlerExtraArgs
        ]
        if _recovery_handler_extra_args is None:
            recovery_handler_extra_args = None
        elif isinstance(_recovery_handler_extra_args, Unset):
            recovery_handler_extra_args = UNSET
        else:
            recovery_handler_extra_args = (
                GetDefaultScheduleHandlersResponse200RecoveryRecoveryHandlerExtraArgs.from_dict(
                    _recovery_handler_extra_args
                )
            )

        recovered_times = d.pop("recoveredTimes", UNSET)

        get_default_schedule_handlers_response_200_recovery = cls(
            recovery_handler_path=recovery_handler_path,
            recovery_handler_extra_args=recovery_handler_extra_args,
            recovered_times=recovered_times,
        )

        get_default_schedule_handlers_response_200_recovery.additional_properties = d
        return get_default_schedule_handlers_response_200_recovery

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
