from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="RescheduleSiteWordPressCronEventBody")


@_attrs_define
class RescheduleSiteWordPressCronEventBody:
    """
    Attributes:
        hook (str): The hook name, exactly as `listSiteWordPressCronEvents` reports it. Example: wp_scheduled_delete.
        recurrence (str): A schedule `name` from `listSiteWordPressCronSchedules`. Example: weekly.
    """

    hook: str
    recurrence: str

    def to_dict(self) -> dict[str, Any]:
        hook = self.hook

        recurrence = self.recurrence

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "hook": hook,
                "recurrence": recurrence,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hook = d.pop("hook")

        recurrence = d.pop("recurrence")

        reschedule_site_word_press_cron_event_body = cls(
            hook=hook,
            recurrence=recurrence,
        )

        return reschedule_site_word_press_cron_event_body
