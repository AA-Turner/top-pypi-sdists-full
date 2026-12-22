from typing import TYPE_CHECKING, Any, Dict, List, Optional, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_default_schedule_handlers_response_200_error import GetDefaultScheduleHandlersResponse200Error
    from ..models.get_default_schedule_handlers_response_200_recovery import (
        GetDefaultScheduleHandlersResponse200Recovery,
    )
    from ..models.get_default_schedule_handlers_response_200_success import GetDefaultScheduleHandlersResponse200Success


T = TypeVar("T", bound="GetDefaultScheduleHandlersResponse200")


@_attrs_define
class GetDefaultScheduleHandlersResponse200:
    """
    Attributes:
        error (Optional[GetDefaultScheduleHandlersResponse200Error]):
        recovery (Optional[GetDefaultScheduleHandlersResponse200Recovery]):
        success (Optional[GetDefaultScheduleHandlersResponse200Success]):
    """

    error: Optional["GetDefaultScheduleHandlersResponse200Error"]
    recovery: Optional["GetDefaultScheduleHandlersResponse200Recovery"]
    success: Optional["GetDefaultScheduleHandlersResponse200Success"]
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        error = self.error.to_dict() if self.error else None

        recovery = self.recovery.to_dict() if self.recovery else None

        success = self.success.to_dict() if self.success else None

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "error": error,
                "recovery": recovery,
                "success": success,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_default_schedule_handlers_response_200_error import GetDefaultScheduleHandlersResponse200Error
        from ..models.get_default_schedule_handlers_response_200_recovery import (
            GetDefaultScheduleHandlersResponse200Recovery,
        )
        from ..models.get_default_schedule_handlers_response_200_success import (
            GetDefaultScheduleHandlersResponse200Success,
        )

        d = src_dict.copy()
        _error = d.pop("error")
        error: Optional[GetDefaultScheduleHandlersResponse200Error]
        if _error is None:
            error = None
        else:
            error = GetDefaultScheduleHandlersResponse200Error.from_dict(_error)

        _recovery = d.pop("recovery")
        recovery: Optional[GetDefaultScheduleHandlersResponse200Recovery]
        if _recovery is None:
            recovery = None
        else:
            recovery = GetDefaultScheduleHandlersResponse200Recovery.from_dict(_recovery)

        _success = d.pop("success")
        success: Optional[GetDefaultScheduleHandlersResponse200Success]
        if _success is None:
            success = None
        else:
            success = GetDefaultScheduleHandlersResponse200Success.from_dict(_success)

        get_default_schedule_handlers_response_200 = cls(
            error=error,
            recovery=recovery,
            success=success,
        )

        get_default_schedule_handlers_response_200.additional_properties = d
        return get_default_schedule_handlers_response_200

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
