from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="DeleteSiteWordPressCronEventBody")


@_attrs_define
class DeleteSiteWordPressCronEventBody:
    """
    Attributes:
        hook (str): The hook name, exactly as `listSiteWordPressCronEvents` reports it. Example: wp_scheduled_delete.
    """

    hook: str

    def to_dict(self) -> dict[str, Any]:
        hook = self.hook

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "hook": hook,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hook = d.pop("hook")

        delete_site_word_press_cron_event_body = cls(
            hook=hook,
        )

        return delete_site_word_press_cron_event_body
