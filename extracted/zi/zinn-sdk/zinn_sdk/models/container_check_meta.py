from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerCheckMeta")


@_attrs_define
class ContainerCheckMeta:
    """Counts and context. `dependencies`: `packages`, `advisories`, `bad`, `packages_affected`, `outdated`,
    `major_behind`, `not_published`, `lookalike`, `files`, `git_url`, `git_ref`, `reason`. `browser`: `url`, `pages`,
    `console_errors`, `page_errors`, `failed_requests`, `bad_status`, `not_rendered`, and `results[]` (one per page and
    screen: `path`, `viewport` phone|desktop, `status`, `console_errors[]`, `page_errors[]`, `failed_requests[]`,
    `error`, and a `screenshot` data URL kept only for a page with a problem). `speed`: `url`, `scores` (`performance`,
    `accessibility`, `best_practices`, 0-100 or null), `hints[]` (`id`, `savings_ms`, `savings_bytes`; ids are stable
    advice keys such as `renderBlocking`, `images`, `unusedJs`), `a11y[]` (advice keys such as `contrast`, `imageAlt`)
    and `reason` when the check could not run.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        container_check_meta = cls()

        container_check_meta.additional_properties = d
        return container_check_meta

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
