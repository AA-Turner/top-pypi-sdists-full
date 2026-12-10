from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_word_press_cron_event_list_edit_unavailable_reason import (
    SiteWordPressCronEventListEditUnavailableReason,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_word_press_cron_event import SiteWordPressCronEvent
    from ..models.site_word_press_cron_runner import SiteWordPressCronRunner


T = TypeVar("T", bound="SiteWordPressCronEventList")


@_attrs_define
class SiteWordPressCronEventList:
    """A site's scheduled tasks, soonest first.

    Attributes:
        data (list[SiteWordPressCronEvent]):
        runner (None | SiteWordPressCronRunner | Unset): Who runs these tasks, read from the site's crontab on each GET
            (P3-098). `null` when it could not be read, and absent on the run (POST) answer: a client keeps the value from
            its last GET.
        edit_unavailable_reason (SiteWordPressCronEventListEditUnavailableReason | Unset): Why deleting a task or
            changing its schedule is locked on this site (P3-098): `""` it is not, `not_paying` a trial or unpaid account,
            `plan` the plan excludes scheduled tasks. The tasks WordPress already has keep running either way. Present on
            the GET only.
    """

    data: list[SiteWordPressCronEvent]
    runner: None | SiteWordPressCronRunner | Unset = UNSET
    edit_unavailable_reason: SiteWordPressCronEventListEditUnavailableReason | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_word_press_cron_runner import SiteWordPressCronRunner  # noqa: PLC0415

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        runner: dict[str, Any] | None | Unset
        if isinstance(self.runner, Unset):
            runner = UNSET
        elif isinstance(self.runner, SiteWordPressCronRunner):
            runner = self.runner.to_dict()
        else:
            runner = self.runner

        edit_unavailable_reason: str | Unset = UNSET
        if not isinstance(self.edit_unavailable_reason, Unset):
            edit_unavailable_reason = self.edit_unavailable_reason.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )
        if runner is not UNSET:
            field_dict["runner"] = runner
        if edit_unavailable_reason is not UNSET:
            field_dict["edit_unavailable_reason"] = edit_unavailable_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_cron_event import SiteWordPressCronEvent  # noqa: PLC0415
        from ..models.site_word_press_cron_runner import SiteWordPressCronRunner  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteWordPressCronEvent.from_dict(data_item_data)

            data.append(data_item)

        def _parse_runner(data: object) -> None | SiteWordPressCronRunner | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                runner_type_0 = SiteWordPressCronRunner.from_dict(data)

                return runner_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteWordPressCronRunner | Unset, data)

        runner = _parse_runner(d.pop("runner", UNSET))

        _edit_unavailable_reason = d.pop("edit_unavailable_reason", UNSET)
        edit_unavailable_reason: SiteWordPressCronEventListEditUnavailableReason | Unset
        if isinstance(_edit_unavailable_reason, Unset):
            edit_unavailable_reason = UNSET
        else:
            edit_unavailable_reason = SiteWordPressCronEventListEditUnavailableReason(_edit_unavailable_reason)

        site_word_press_cron_event_list = cls(
            data=data,
            runner=runner,
            edit_unavailable_reason=edit_unavailable_reason,
        )

        return site_word_press_cron_event_list
