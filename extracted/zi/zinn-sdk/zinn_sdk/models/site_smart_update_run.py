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
from ..models.site_smart_update_run_step_type_1 import SiteSmartUpdateRunStepType1
from ..models.site_smart_update_run_step_type_2_type_1 import SiteSmartUpdateRunStepType2Type1
from ..models.site_smart_update_run_step_type_3_type_1 import SiteSmartUpdateRunStepType3Type1
from ..models.site_smart_update_run_undo_status_type_1 import SiteSmartUpdateRunUndoStatusType1
from ..models.site_smart_update_run_undo_status_type_2_type_1 import SiteSmartUpdateRunUndoStatusType2Type1
from ..models.site_smart_update_run_undo_status_type_3_type_1 import SiteSmartUpdateRunUndoStatusType3Type1

if TYPE_CHECKING:
    from ..models.site_smart_update_run_items_item import SiteSmartUpdateRunItemsItem
    from ..models.site_smart_update_run_pages_item import SiteSmartUpdateRunPagesItem


T = TypeVar("T", bound="SiteSmartUpdateRun")


@_attrs_define
class SiteSmartUpdateRun:
    """One smart update.

    Attributes:
        id (UUID):
        pages (list[SiteSmartUpdateRunPagesItem]): The pages of the staging copy read before and after the update (the
            home page, then the newest pages and posts). A page that worked before and broke after holds the run with reason
            `page_broke`; `broke` names how. Empty on runs before the survey, or when the platform cannot read pages (the
            home-page check still decides).
        items (list[SiteSmartUpdateRunItemsItem]): Each plugin or theme the run updates, with the version it went from
            and to, as read when the run was queued. Empty on runs queued before versions were recorded.
        status (SiteSmartUpdateRunStatus): `applied` = the copy was clean and live was updated; `held` = the copy broke
            or changed too much, live untouched; `failed` = the run could not finish, live untouched.
        plugins (list[str]):
        themes (list[str]):
        diff_permille (int | None): Thousandths of the page that changed on the staging copy; null when not compared.
        hold_at_permille (int): A change above this holds the run.
        reason (None | SiteSmartUpdateRunReasonType1 | SiteSmartUpdateRunReasonType2Type1 |
            SiteSmartUpdateRunReasonType3Type1): Why the run was held or did not finish, as a code the client words in the
            customer's language; null when applied or still running.
        step (None | SiteSmartUpdateRunStepType1 | SiteSmartUpdateRunStepType2Type1 | SiteSmartUpdateRunStepType3Type1):
            The step a running run is on, in this order: wait (for a free staging slot on the site's server), copy (making
            the staging copy), before (picture and page survey), update (updating the copy), check (picture, health and page
            checks), apply (the same updates reach live). Once the run ends it is the last step reached; null before the
            first step and on runs from before steps were recorded.
        before_url (str): Presigned picture of the copy before, or empty.
        after_url (str): Presigned picture of the copy after, or empty.
        restore_point (None | str): The backup an applied run reached live on, while it can still be restored, so the
            row offers "Undo this update" (POST /v1/sites/{siteId}/backups/restore with it); null on a held, failed or in-
            flight run, once that backup is gone, or once the run was undone (see `undo_status`).
        undo_status (None | SiteSmartUpdateRunUndoStatusType1 | SiteSmartUpdateRunUndoStatusType2Type1 |
            SiteSmartUpdateRunUndoStatusType3Type1): `Running` while this run's restore point is being restored (Undo
            pressed), `done` once it was restored after the run reached live; null otherwise. A failed undo reads null again
            and `restore_point` offers Undo once more.
        undone_at (datetime.datetime | None): When the undo finished (`undo_status` `done`); null otherwise.
        created_at (datetime.datetime):
        started_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    pages: list[SiteSmartUpdateRunPagesItem]
    items: list[SiteSmartUpdateRunItemsItem]
    status: SiteSmartUpdateRunStatus
    plugins: list[str]
    themes: list[str]
    diff_permille: int | None
    hold_at_permille: int
    reason: (
        None | SiteSmartUpdateRunReasonType1 | SiteSmartUpdateRunReasonType2Type1 | SiteSmartUpdateRunReasonType3Type1
    )
    step: None | SiteSmartUpdateRunStepType1 | SiteSmartUpdateRunStepType2Type1 | SiteSmartUpdateRunStepType3Type1
    before_url: str
    after_url: str
    restore_point: None | str
    undo_status: (
        None
        | SiteSmartUpdateRunUndoStatusType1
        | SiteSmartUpdateRunUndoStatusType2Type1
        | SiteSmartUpdateRunUndoStatusType3Type1
    )
    undone_at: datetime.datetime | None
    created_at: datetime.datetime
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        pages = []
        for pages_item_data in self.pages:
            pages_item = pages_item_data.to_dict()
            pages.append(pages_item)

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

        step: None | str
        if isinstance(self.step, SiteSmartUpdateRunStepType1):
            step = self.step.value
        elif isinstance(self.step, SiteSmartUpdateRunStepType2Type1):
            step = self.step.value
        elif isinstance(self.step, SiteSmartUpdateRunStepType3Type1):
            step = self.step.value
        else:
            step = self.step

        before_url = self.before_url

        after_url = self.after_url

        restore_point: None | str
        restore_point = self.restore_point

        undo_status: None | str
        if isinstance(self.undo_status, SiteSmartUpdateRunUndoStatusType1):
            undo_status = self.undo_status.value
        elif isinstance(self.undo_status, SiteSmartUpdateRunUndoStatusType2Type1):
            undo_status = self.undo_status.value
        elif isinstance(self.undo_status, SiteSmartUpdateRunUndoStatusType3Type1):
            undo_status = self.undo_status.value
        else:
            undo_status = self.undo_status

        undone_at: None | str
        if isinstance(self.undone_at, datetime.datetime):
            undone_at = self.undone_at.isoformat()
        else:
            undone_at = self.undone_at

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
                "pages": pages,
                "items": items,
                "status": status,
                "plugins": plugins,
                "themes": themes,
                "diff_permille": diff_permille,
                "hold_at_permille": hold_at_permille,
                "reason": reason,
                "step": step,
                "before_url": before_url,
                "after_url": after_url,
                "restore_point": restore_point,
                "undo_status": undo_status,
                "undone_at": undone_at,
                "created_at": created_at,
                "started_at": started_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_smart_update_run_items_item import SiteSmartUpdateRunItemsItem  # noqa: PLC0415
        from ..models.site_smart_update_run_pages_item import SiteSmartUpdateRunPagesItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        pages = []
        _pages = d.pop("pages")
        for pages_item_data in _pages:
            pages_item = SiteSmartUpdateRunPagesItem.from_dict(pages_item_data)

            pages.append(pages_item)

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

        def _parse_step(
            data: object,
        ) -> None | SiteSmartUpdateRunStepType1 | SiteSmartUpdateRunStepType2Type1 | SiteSmartUpdateRunStepType3Type1:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                step_type_1 = SiteSmartUpdateRunStepType1(data)

                return step_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                step_type_2_type_1 = SiteSmartUpdateRunStepType2Type1(data)

                return step_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                step_type_3_type_1 = SiteSmartUpdateRunStepType3Type1(data)

                return step_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteSmartUpdateRunStepType1
                | SiteSmartUpdateRunStepType2Type1
                | SiteSmartUpdateRunStepType3Type1,
                data,
            )

        step = _parse_step(d.pop("step"))

        before_url = d.pop("before_url")

        after_url = d.pop("after_url")

        def _parse_restore_point(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        restore_point = _parse_restore_point(d.pop("restore_point"))

        def _parse_undo_status(
            data: object,
        ) -> (
            None
            | SiteSmartUpdateRunUndoStatusType1
            | SiteSmartUpdateRunUndoStatusType2Type1
            | SiteSmartUpdateRunUndoStatusType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_status_type_1 = SiteSmartUpdateRunUndoStatusType1(data)

                return undo_status_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_status_type_2_type_1 = SiteSmartUpdateRunUndoStatusType2Type1(data)

                return undo_status_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_status_type_3_type_1 = SiteSmartUpdateRunUndoStatusType3Type1(data)

                return undo_status_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteSmartUpdateRunUndoStatusType1
                | SiteSmartUpdateRunUndoStatusType2Type1
                | SiteSmartUpdateRunUndoStatusType3Type1,
                data,
            )

        undo_status = _parse_undo_status(d.pop("undo_status"))

        def _parse_undone_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undone_at_type_0 = datetime.datetime.fromisoformat(data)

                return undone_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        undone_at = _parse_undone_at(d.pop("undone_at"))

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
            pages=pages,
            items=items,
            status=status,
            plugins=plugins,
            themes=themes,
            diff_permille=diff_permille,
            hold_at_permille=hold_at_permille,
            reason=reason,
            step=step,
            before_url=before_url,
            after_url=after_url,
            restore_point=restore_point,
            undo_status=undo_status,
            undone_at=undone_at,
            created_at=created_at,
            started_at=started_at,
            finished_at=finished_at,
        )

        return site_smart_update_run
