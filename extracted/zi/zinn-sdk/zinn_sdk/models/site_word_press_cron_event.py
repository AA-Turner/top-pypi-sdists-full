from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressCronEvent")


@_attrs_define
class SiteWordPressCronEvent:
    """One task in WordPress's own scheduler. ⛔ Fleet-only — this platform publishes no cron endpoint at any path, so this
    is never populated on that line and `wp_cron` is `false` there.

        Attributes:
            hook (str): The hook name — what `runSiteWordPressCronEvent` takes. Example: wp_scheduled_delete.
            next_run (str): When it is next due, in GMT, as the scheduler states it. `""` if unknown. Example: 2026-08-16
                17:29:14.
            next_run_relative (str): ⛔ The scheduler's **own** human phrasing, carried verbatim rather than derived from
                `next_run`. Two answers to "when" that drift apart by a second on every refresh is a screen nobody trusts, and
                this is the one a customer reads. Example: 4 hours 39 minutes.
            recurrence (str): How often it repeats, or the scheduler's word for one-shot. Example: 1 day.
    """

    hook: str
    next_run: str
    next_run_relative: str
    recurrence: str

    def to_dict(self) -> dict[str, Any]:
        hook = self.hook

        next_run = self.next_run

        next_run_relative = self.next_run_relative

        recurrence = self.recurrence

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "hook": hook,
                "next_run": next_run,
                "next_run_relative": next_run_relative,
                "recurrence": recurrence,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hook = d.pop("hook")

        next_run = d.pop("next_run")

        next_run_relative = d.pop("next_run_relative")

        recurrence = d.pop("recurrence")

        site_word_press_cron_event = cls(
            hook=hook,
            next_run=next_run,
            next_run_relative=next_run_relative,
            recurrence=recurrence,
        )

        return site_word_press_cron_event
