from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.abuse_report_detail import AbuseReportDetail
    from ..models.site_serving_operation import SiteServingOperation


T = TypeVar("T", bound="AbuseSuspendResult")


@_attrs_define
class AbuseSuspendResult:
    """
    Attributes:
        data (AbuseReportDetail):
        operation (None | SiteServingOperation): The queued server change to poll, or `null` when none was needed.
    """

    data: AbuseReportDetail
    operation: None | SiteServingOperation
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_serving_operation import SiteServingOperation  # noqa: PLC0415

        data = self.data.to_dict()

        operation: dict[str, Any] | None
        if isinstance(self.operation, SiteServingOperation):
            operation = self.operation.to_dict()
        else:
            operation = self.operation

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "operation": operation,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.abuse_report_detail import AbuseReportDetail  # noqa: PLC0415
        from ..models.site_serving_operation import SiteServingOperation  # noqa: PLC0415

        d = dict(src_dict)
        data = AbuseReportDetail.from_dict(d.pop("data"))

        def _parse_operation(data: object) -> None | SiteServingOperation:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                operation_type_0 = SiteServingOperation.from_dict(data)

                return operation_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteServingOperation, data)

        operation = _parse_operation(d.pop("operation"))

        abuse_suspend_result = cls(
            data=data,
            operation=operation,
        )

        abuse_suspend_result.additional_properties = d
        return abuse_suspend_result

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
