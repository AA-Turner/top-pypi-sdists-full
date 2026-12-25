from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ContainerAppPreviewType1")


@_attrs_define
class ContainerAppPreviewType1:
    """
    Attributes:
        of (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        pr (int):
        repo (str):  Example: acme/shop.
        sha (str):
    """

    of: UUID
    pr: int
    repo: str
    sha: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        of = str(self.of)

        pr = self.pr

        repo = self.repo

        sha = self.sha

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "of": of,
                "pr": pr,
                "repo": repo,
                "sha": sha,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        of = UUID(d.pop("of"))

        pr = d.pop("pr")

        repo = d.pop("repo")

        sha = d.pop("sha")

        container_app_preview_type_1 = cls(
            of=of,
            pr=pr,
            repo=repo,
            sha=sha,
        )

        container_app_preview_type_1.additional_properties = d
        return container_app_preview_type_1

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
