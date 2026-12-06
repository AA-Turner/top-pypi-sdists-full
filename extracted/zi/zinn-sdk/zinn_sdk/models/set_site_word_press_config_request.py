from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.set_site_word_press_config_request_memory_limit import SetSiteWordPressConfigRequestMemoryLimit

T = TypeVar("T", bound="SetSiteWordPressConfigRequest")


@_attrs_define
class SetSiteWordPressConfigRequest:
    """
    Attributes:
        memory_limit (SetSiteWordPressConfigRequestMemoryLimit): The new `WP_MEMORY_LIMIT`; `""` removes it (WordPress's
            default).
    """

    memory_limit: SetSiteWordPressConfigRequestMemoryLimit

    def to_dict(self) -> dict[str, Any]:
        memory_limit = self.memory_limit.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "memory_limit": memory_limit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        memory_limit = SetSiteWordPressConfigRequestMemoryLimit(d.pop("memory_limit"))

        set_site_word_press_config_request = cls(
            memory_limit=memory_limit,
        )

        return set_site_word_press_config_request
