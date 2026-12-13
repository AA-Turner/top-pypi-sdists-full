from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.publisher_application_check_result import PublisherApplicationCheckResult

if TYPE_CHECKING:
    from ..models.publisher_application import PublisherApplication


T = TypeVar("T", bound="PublisherApplicationCheck")


@_attrs_define
class PublisherApplicationCheck:
    """
    Attributes:
        result (PublisherApplicationCheckResult):
        application (PublisherApplication):
    """

    result: PublisherApplicationCheckResult
    application: PublisherApplication
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        result = self.result.value

        application = self.application.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "result": result,
                "application": application,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.publisher_application import PublisherApplication  # noqa: PLC0415

        d = dict(src_dict)
        result = PublisherApplicationCheckResult(d.pop("result"))

        application = PublisherApplication.from_dict(d.pop("application"))

        publisher_application_check = cls(
            result=result,
            application=application,
        )

        publisher_application_check.additional_properties = d
        return publisher_application_check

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
