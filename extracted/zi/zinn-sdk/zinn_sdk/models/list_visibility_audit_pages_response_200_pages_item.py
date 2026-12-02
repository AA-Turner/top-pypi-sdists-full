from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListVisibilityAuditPagesResponse200PagesItem")


@_attrs_define
class ListVisibilityAuditPagesResponse200PagesItem:
    """
    Attributes:
        url (str):
        status_code (int | None): `null` for a URL the crawler found but did not fetch.
        issues (list[str]):
        broken_targets (list[str]): Links on this page whose target does not resolve.
        non_indexable_reason (str): `robots_txt`, `meta_tag`, `attribute`, ... or empty.
    """

    url: str
    status_code: int | None
    issues: list[str]
    broken_targets: list[str]
    non_indexable_reason: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        status_code: int | None
        status_code = self.status_code

        issues = self.issues

        broken_targets = self.broken_targets

        non_indexable_reason = self.non_indexable_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "status_code": status_code,
                "issues": issues,
                "broken_targets": broken_targets,
                "non_indexable_reason": non_indexable_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        def _parse_status_code(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        status_code = _parse_status_code(d.pop("status_code"))

        issues = cast(list[str], d.pop("issues"))

        broken_targets = cast(list[str], d.pop("broken_targets"))

        non_indexable_reason = d.pop("non_indexable_reason")

        list_visibility_audit_pages_response_200_pages_item = cls(
            url=url,
            status_code=status_code,
            issues=issues,
            broken_targets=broken_targets,
            non_indexable_reason=non_indexable_reason,
        )

        list_visibility_audit_pages_response_200_pages_item.additional_properties = d
        return list_visibility_audit_pages_response_200_pages_item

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
