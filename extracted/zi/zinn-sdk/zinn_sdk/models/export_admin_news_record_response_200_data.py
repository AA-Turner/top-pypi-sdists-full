from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_news_subscriber import AdminNewsSubscriber
    from ..models.export_admin_news_record_response_200_data_suppression_type_0 import (
        ExportAdminNewsRecordResponse200DataSuppressionType0,
    )


T = TypeVar("T", bound="ExportAdminNewsRecordResponse200Data")


@_attrs_define
class ExportAdminNewsRecordResponse200Data:
    """
    Attributes:
        email (str):
        subscriber (AdminNewsSubscriber | None):
        suppression (ExportAdminNewsRecordResponse200DataSuppressionType0 | None):
    """

    email: str
    subscriber: AdminNewsSubscriber | None
    suppression: ExportAdminNewsRecordResponse200DataSuppressionType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_news_subscriber import AdminNewsSubscriber  # noqa: PLC0415
        from ..models.export_admin_news_record_response_200_data_suppression_type_0 import (
            ExportAdminNewsRecordResponse200DataSuppressionType0,  # noqa: PLC0415
        )

        email = self.email

        subscriber: dict[str, Any] | None
        if isinstance(self.subscriber, AdminNewsSubscriber):
            subscriber = self.subscriber.to_dict()
        else:
            subscriber = self.subscriber

        suppression: dict[str, Any] | None
        if isinstance(self.suppression, ExportAdminNewsRecordResponse200DataSuppressionType0):
            suppression = self.suppression.to_dict()
        else:
            suppression = self.suppression

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "subscriber": subscriber,
                "suppression": suppression,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_news_subscriber import AdminNewsSubscriber  # noqa: PLC0415
        from ..models.export_admin_news_record_response_200_data_suppression_type_0 import (
            ExportAdminNewsRecordResponse200DataSuppressionType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        email = d.pop("email")

        def _parse_subscriber(data: object) -> AdminNewsSubscriber | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                subscriber_type_1 = AdminNewsSubscriber.from_dict(data)

                return subscriber_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminNewsSubscriber | None, data)

        subscriber = _parse_subscriber(d.pop("subscriber"))

        def _parse_suppression(data: object) -> ExportAdminNewsRecordResponse200DataSuppressionType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                suppression_type_0 = ExportAdminNewsRecordResponse200DataSuppressionType0.from_dict(data)

                return suppression_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExportAdminNewsRecordResponse200DataSuppressionType0 | None, data)

        suppression = _parse_suppression(d.pop("suppression"))

        export_admin_news_record_response_200_data = cls(
            email=email,
            subscriber=subscriber,
            suppression=suppression,
        )

        export_admin_news_record_response_200_data.additional_properties = d
        return export_admin_news_record_response_200_data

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
