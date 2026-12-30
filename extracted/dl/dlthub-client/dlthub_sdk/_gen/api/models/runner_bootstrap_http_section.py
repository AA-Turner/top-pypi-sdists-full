from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, Self, TypeVar

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

if TYPE_CHECKING:
    from ..models.runner_bootstrap_http_section_headers import (
        RunnerBootstrapHttpSectionHeaders,
    )


T = TypeVar("T", bound="RunnerBootstrapHttpSection")


@_attrs_define
class RunnerBootstrapHttpSection:
    """
    Attributes:
        headers (RunnerBootstrapHttpSectionHeaders): HTTP headers (e.g. Authorization bearer token)
        url (str): Absolute URL for this section
    """

    headers: RunnerBootstrapHttpSectionHeaders
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        headers = self.headers.to_dict()

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "headers": headers,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        from ..models.runner_bootstrap_http_section_headers import (
            RunnerBootstrapHttpSectionHeaders,
        )

        d = dict(src_dict)
        headers = RunnerBootstrapHttpSectionHeaders.from_dict(d.pop("headers"))

        url = d.pop("url")

        runner_bootstrap_http_section = cls(
            headers=headers,
            url=url,
        )

        runner_bootstrap_http_section.additional_properties = d
        return runner_bootstrap_http_section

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
