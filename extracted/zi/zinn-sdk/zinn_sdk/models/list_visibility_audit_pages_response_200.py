from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_visibility_audit_pages_response_200_issue_counts import (
        ListVisibilityAuditPagesResponse200IssueCounts,
    )
    from ..models.list_visibility_audit_pages_response_200_pages_item import (
        ListVisibilityAuditPagesResponse200PagesItem,
    )


T = TypeVar("T", bound="ListVisibilityAuditPagesResponse200")


@_attrs_define
class ListVisibilityAuditPagesResponse200:
    """
    Attributes:
        audit_id (UUID):
        issue (str): The `issue` filter applied, or empty.
        count (int): Pages in `pages`.
        issue_counts (ListVisibilityAuditPagesResponse200IssueCounts): Pages per fault code, over every affected page.
        pages (list[ListVisibilityAuditPagesResponse200PagesItem]):
    """

    audit_id: UUID
    issue: str
    count: int
    issue_counts: ListVisibilityAuditPagesResponse200IssueCounts
    pages: list[ListVisibilityAuditPagesResponse200PagesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        audit_id = str(self.audit_id)

        issue = self.issue

        count = self.count

        issue_counts = self.issue_counts.to_dict()

        pages = []
        for pages_item_data in self.pages:
            pages_item = pages_item_data.to_dict()
            pages.append(pages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "audit_id": audit_id,
                "issue": issue,
                "count": count,
                "issue_counts": issue_counts,
                "pages": pages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_visibility_audit_pages_response_200_issue_counts import (
            ListVisibilityAuditPagesResponse200IssueCounts,  # noqa: PLC0415
        )
        from ..models.list_visibility_audit_pages_response_200_pages_item import (
            ListVisibilityAuditPagesResponse200PagesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        audit_id = UUID(d.pop("audit_id"))

        issue = d.pop("issue")

        count = d.pop("count")

        issue_counts = ListVisibilityAuditPagesResponse200IssueCounts.from_dict(d.pop("issue_counts"))

        pages = []
        _pages = d.pop("pages")
        for pages_item_data in _pages:
            pages_item = ListVisibilityAuditPagesResponse200PagesItem.from_dict(pages_item_data)

            pages.append(pages_item)

        list_visibility_audit_pages_response_200 = cls(
            audit_id=audit_id,
            issue=issue,
            count=count,
            issue_counts=issue_counts,
            pages=pages,
        )

        list_visibility_audit_pages_response_200.additional_properties = d
        return list_visibility_audit_pages_response_200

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
