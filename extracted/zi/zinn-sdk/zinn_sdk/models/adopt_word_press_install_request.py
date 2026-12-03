from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdoptWordPressInstallRequest")


@_attrs_define
class AdoptWordPressInstallRequest:
    """
    Attributes:
        path (str): The folder from the scan, relative to the document root. Example: blog.
        consent (bool): Must be `true`: the customer agrees the panel may add its management plugin to that WordPress
            copy.
    """

    path: str
    consent: bool

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        consent = self.consent

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "path": path,
                "consent": consent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        consent = d.pop("consent")

        adopt_word_press_install_request = cls(
            path=path,
            consent=consent,
        )

        return adopt_word_press_install_request
