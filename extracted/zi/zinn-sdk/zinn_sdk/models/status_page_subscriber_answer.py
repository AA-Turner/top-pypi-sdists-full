from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_page_subscriber_answer_status import StatusPageSubscriberAnswerStatus

if TYPE_CHECKING:
    from ..models.status_page_subscriber_answer_page import StatusPageSubscriberAnswerPage


T = TypeVar("T", bound="StatusPageSubscriberAnswer")


@_attrs_define
class StatusPageSubscriberAnswer:
    """
    Attributes:
        status (StatusPageSubscriberAnswerStatus):
        page (StatusPageSubscriberAnswerPage):
    """

    status: StatusPageSubscriberAnswerStatus
    page: StatusPageSubscriberAnswerPage
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        page = self.page.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "page": page,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.status_page_subscriber_answer_page import StatusPageSubscriberAnswerPage  # noqa: PLC0415

        d = dict(src_dict)
        status = StatusPageSubscriberAnswerStatus(d.pop("status"))

        page = StatusPageSubscriberAnswerPage.from_dict(d.pop("page"))

        status_page_subscriber_answer = cls(
            status=status,
            page=page,
        )

        status_page_subscriber_answer.additional_properties = d
        return status_page_subscriber_answer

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
