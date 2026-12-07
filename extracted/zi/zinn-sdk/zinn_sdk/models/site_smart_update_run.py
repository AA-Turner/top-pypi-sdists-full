from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_smart_update_run_reason_type_1 import SiteSmartUpdateRunReasonType1
from ..models.site_smart_update_run_reason_type_2_type_1 import SiteSmartUpdateRunReasonType2Type1
from ..models.site_smart_update_run_reason_type_3_type_1 import SiteSmartUpdateRunReasonType3Type1
from ..models.site_smart_update_run_status import SiteSmartUpdateRunStatus

if TYPE_CHECKING:
    from ..models.site_smart_update_run_items_item import SiteSmartUpdateRunItemsItem


T = TypeVar("T", bound="SiteSmartUpdateRun")


@_attrs_define
class SiteSmartUpdateRun:
    """One smart update.

    Attributes:
        id (UUID):
        items (list[SiteSmartUpdateRunItemsItem]): Each plugin or theme the run updates, with the version it went from
            and to, as read when the run was queued (P3-067). Empty on runs queued before versions were recorded.
        status (SiteSmartUpdateRunStatus): `applied` = the copy was clean and live was updated; `held` = the copy broke
            or changed too much, live untouched; `failed` = the run could not finish, live untouched.
        plugins (list[str]):
        themes (list[str]):
        diff_permille (int | None): Thousandths of the page that changed on the staging copy; null when not compared.
        hold_at_permille (int): A change above this holds the run.
        reason (None | SiteSmartUpdateRunReasonType1 | SiteSmartUpdateRunReasonType2Type1 |
            SiteSmartUpdateRunReasonType3Type1): Why the run was held or did not finish, as a code the client words in the
            customer's language; null when applied or still running.
        before_url (str): Presigned picture of the copy before
        after_url (str): Presigned picture of the copy after
        created_at (datetime.datetime):
        started_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    items: list[SiteSmartUpdateRunItemsItem]
    status: SiteSmartUpdateRunStatus
    plugins: list[str]
    themes: list[str]
    diff_permille: int | None
    hold_at_permille: int
    reason: (
        None | SiteSmartUpdateRunReasonType1 | SiteSmartUpdateRunReasonType2Type1 | SiteSmartUpdateRunReasonType3Type1
    )
    before_url: str
    after_url: str
    created_at: datetime.datetime
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        status = self.status.value

        plugins = self.plugins

        themes = self.themes

        diff_permille: int | None
        diff_permille = self.diff_permille

        hold_at_permille = self.hold_at_permille

        reason: None | str
        if isinstance(self.reason, SiteSmartUpdateRunReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, SiteSmartUpdateRunReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, SiteSmartUpdateRunReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        before_url = self.before_url

        after_url = self.after_url

        created_at = self.created_at.isoformat()

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "items": items,
                "status": status,
                "plugins": plugins,
                "themes": themes,
                "diff_permille": diff_permille,
                "hold_at_permille": hold_at_permille,
                "reason": reason,
                "before_url": before_url,
                "after_url": after_url,
                "created_at": created_at,
                "started_at": started_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_smart_update_run_items_item import SiteSmartUpdateRunItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SiteSmartUpdateRunItemsItem.from_dict(items_item_data)

            items.append(items_item)

        status = SiteSmartUpdateRunStatus(d.pop("status"))

        plugins = cast(list[str], d.pop("plugins"))

        themes = cast(list[str], d.pop("themes"))

        def _parse_diff_permille(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        diff_permille = _parse_diff_permille(d.pop("diff_permille"))

        hold_at_permille = d.pop("hold_at_permille")

        def _parse_reason(
            data: object,
        ) -> (
            None
            | SiteSmartUpdateRunReasonType1
            | SiteSmartUpdateRunReasonType2Type1
            | SiteSmartUpdateRunReasonType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = SiteSmartUpdateRunReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = SiteSmartUpdateRunReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = SiteSmartUpdateRunReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteSmartUpdateRunReasonType1
                | SiteSmartUpdateRunReasonType2Type1
                | SiteSmartUpdateRunReasonType3Type1,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        before_url = d.pop("before_url")

        after_url = d.pop("after_url")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        site_smart_update_run = cls(
            id=id,
            items=items,
            status=status,
            plugins=plugins,
            themes=themes,
            diff_permille=diff_permille,
            hold_at_permille=hold_at_permille,
            reason=reason,
            before_url=before_url,
            after_url=after_url,
            created_at=created_at,
            started_at=started_at,
            finished_at=finished_at,
        )

        return site_smart_update_run
