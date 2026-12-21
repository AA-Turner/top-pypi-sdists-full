from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.press_release_job_state import PressReleaseJobState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.press_release_job_brief_type_0 import PressReleaseJobBriefType0
    from ..models.press_release_job_change_notes_item import PressReleaseJobChangeNotesItem
    from ..models.press_release_job_submissions_item import PressReleaseJobSubmissionsItem


T = TypeVar("T", bound="PressReleaseJob")


@_attrs_define
class PressReleaseJob:
    """One bought press release pack, from brief to report. Staff rows add org_id, hold_reason, change_notes and
    submissions.

        Attributes:
            id (UUID):
            purchase_id (UUID):
            pack_code (str):  Example: seo_addon_pr_boost.
            pack_name (str):
            networks (list[str]):
            state (PressReleaseJobState):
            rewrites_left (int):
            brief (None | PressReleaseJobBriefType0 | Unset):
            title (str | Unset):
            body (str | Unset):
            report_url (None | str | Unset):
            created_at (datetime.datetime | None | Unset):
            updated_at (datetime.datetime | None | Unset):
            org_id (UUID | Unset):
            hold_reason (None | str | Unset):
            change_notes (list[PressReleaseJobChangeNotesItem] | Unset):
            submissions (list[PressReleaseJobSubmissionsItem] | Unset):
    """

    id: UUID
    purchase_id: UUID
    pack_code: str
    pack_name: str
    networks: list[str]
    state: PressReleaseJobState
    rewrites_left: int
    brief: None | PressReleaseJobBriefType0 | Unset = UNSET
    title: str | Unset = UNSET
    body: str | Unset = UNSET
    report_url: None | str | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    org_id: UUID | Unset = UNSET
    hold_reason: None | str | Unset = UNSET
    change_notes: list[PressReleaseJobChangeNotesItem] | Unset = UNSET
    submissions: list[PressReleaseJobSubmissionsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.press_release_job_brief_type_0 import PressReleaseJobBriefType0  # noqa: PLC0415

        id = str(self.id)

        purchase_id = str(self.purchase_id)

        pack_code = self.pack_code

        pack_name = self.pack_name

        networks = self.networks

        state = self.state.value

        rewrites_left = self.rewrites_left

        brief: dict[str, Any] | None | Unset
        if isinstance(self.brief, Unset):
            brief = UNSET
        elif isinstance(self.brief, PressReleaseJobBriefType0):
            brief = self.brief.to_dict()
        else:
            brief = self.brief

        title = self.title

        body = self.body

        report_url: None | str | Unset
        if isinstance(self.report_url, Unset):
            report_url = UNSET
        else:
            report_url = self.report_url

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        hold_reason: None | str | Unset
        if isinstance(self.hold_reason, Unset):
            hold_reason = UNSET
        else:
            hold_reason = self.hold_reason

        change_notes: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.change_notes, Unset):
            change_notes = []
            for change_notes_item_data in self.change_notes:
                change_notes_item = change_notes_item_data.to_dict()
                change_notes.append(change_notes_item)

        submissions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.submissions, Unset):
            submissions = []
            for submissions_item_data in self.submissions:
                submissions_item = submissions_item_data.to_dict()
                submissions.append(submissions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "purchase_id": purchase_id,
                "pack_code": pack_code,
                "pack_name": pack_name,
                "networks": networks,
                "state": state,
                "rewrites_left": rewrites_left,
            }
        )
        if brief is not UNSET:
            field_dict["brief"] = brief
        if title is not UNSET:
            field_dict["title"] = title
        if body is not UNSET:
            field_dict["body"] = body
        if report_url is not UNSET:
            field_dict["report_url"] = report_url
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if hold_reason is not UNSET:
            field_dict["hold_reason"] = hold_reason
        if change_notes is not UNSET:
            field_dict["change_notes"] = change_notes
        if submissions is not UNSET:
            field_dict["submissions"] = submissions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.press_release_job_brief_type_0 import PressReleaseJobBriefType0  # noqa: PLC0415
        from ..models.press_release_job_change_notes_item import PressReleaseJobChangeNotesItem  # noqa: PLC0415
        from ..models.press_release_job_submissions_item import PressReleaseJobSubmissionsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        purchase_id = UUID(d.pop("purchase_id"))

        pack_code = d.pop("pack_code")

        pack_name = d.pop("pack_name")

        networks = cast(list[str], d.pop("networks"))

        state = PressReleaseJobState(d.pop("state"))

        rewrites_left = d.pop("rewrites_left")

        def _parse_brief(data: object) -> None | PressReleaseJobBriefType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                brief_type_0 = PressReleaseJobBriefType0.from_dict(data)

                return brief_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PressReleaseJobBriefType0 | Unset, data)

        brief = _parse_brief(d.pop("brief", UNSET))

        title = d.pop("title", UNSET)

        body = d.pop("body", UNSET)

        def _parse_report_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        report_url = _parse_report_url(d.pop("report_url", UNSET))

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        def _parse_hold_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        hold_reason = _parse_hold_reason(d.pop("hold_reason", UNSET))

        _change_notes = d.pop("change_notes", UNSET)
        change_notes: list[PressReleaseJobChangeNotesItem] | Unset = UNSET
        if _change_notes is not UNSET:
            change_notes = []
            for change_notes_item_data in _change_notes:
                change_notes_item = PressReleaseJobChangeNotesItem.from_dict(change_notes_item_data)

                change_notes.append(change_notes_item)

        _submissions = d.pop("submissions", UNSET)
        submissions: list[PressReleaseJobSubmissionsItem] | Unset = UNSET
        if _submissions is not UNSET:
            submissions = []
            for submissions_item_data in _submissions:
                submissions_item = PressReleaseJobSubmissionsItem.from_dict(submissions_item_data)

                submissions.append(submissions_item)

        press_release_job = cls(
            id=id,
            purchase_id=purchase_id,
            pack_code=pack_code,
            pack_name=pack_name,
            networks=networks,
            state=state,
            rewrites_left=rewrites_left,
            brief=brief,
            title=title,
            body=body,
            report_url=report_url,
            created_at=created_at,
            updated_at=updated_at,
            org_id=org_id,
            hold_reason=hold_reason,
            change_notes=change_notes,
            submissions=submissions,
        )

        press_release_job.additional_properties = d
        return press_release_job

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
