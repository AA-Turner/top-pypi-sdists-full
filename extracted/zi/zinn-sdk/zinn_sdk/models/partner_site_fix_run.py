from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_site_fix_run_status import PartnerSiteFixRunStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_site_fix_run_files_item import PartnerSiteFixRunFilesItem


T = TypeVar("T", bound="PartnerSiteFixRun")


@_attrs_define
class PartnerSiteFixRun:
    """
    Attributes:
        id (UUID):
        order_ref (str):
        code (str):
        host (str):
        status (PartnerSiteFixRunStatus):
        files (list[PartnerSiteFixRunFilesItem]):
        summary_en (str):
        issues_before (int):
        error (str):
        score_before (int | None | Unset):
        score_after (int | None | Unset):
        issues_after (int | None | Unset):
    """

    id: UUID
    order_ref: str
    code: str
    host: str
    status: PartnerSiteFixRunStatus
    files: list[PartnerSiteFixRunFilesItem]
    summary_en: str
    issues_before: int
    error: str
    score_before: int | None | Unset = UNSET
    score_after: int | None | Unset = UNSET
    issues_after: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        order_ref = self.order_ref

        code = self.code

        host = self.host

        status = self.status.value

        files = []
        for files_item_data in self.files:
            files_item = files_item_data.to_dict()
            files.append(files_item)

        summary_en = self.summary_en

        issues_before = self.issues_before

        error = self.error

        score_before: int | None | Unset
        if isinstance(self.score_before, Unset):
            score_before = UNSET
        else:
            score_before = self.score_before

        score_after: int | None | Unset
        if isinstance(self.score_after, Unset):
            score_after = UNSET
        else:
            score_after = self.score_after

        issues_after: int | None | Unset
        if isinstance(self.issues_after, Unset):
            issues_after = UNSET
        else:
            issues_after = self.issues_after

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "order_ref": order_ref,
                "code": code,
                "host": host,
                "status": status,
                "files": files,
                "summary_en": summary_en,
                "issues_before": issues_before,
                "error": error,
            }
        )
        if score_before is not UNSET:
            field_dict["score_before"] = score_before
        if score_after is not UNSET:
            field_dict["score_after"] = score_after
        if issues_after is not UNSET:
            field_dict["issues_after"] = issues_after

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_site_fix_run_files_item import PartnerSiteFixRunFilesItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        order_ref = d.pop("order_ref")

        code = d.pop("code")

        host = d.pop("host")

        status = PartnerSiteFixRunStatus(d.pop("status"))

        files = []
        _files = d.pop("files")
        for files_item_data in _files:
            files_item = PartnerSiteFixRunFilesItem.from_dict(files_item_data)

            files.append(files_item)

        summary_en = d.pop("summary_en")

        issues_before = d.pop("issues_before")

        error = d.pop("error")

        def _parse_score_before(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        score_before = _parse_score_before(d.pop("score_before", UNSET))

        def _parse_score_after(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        score_after = _parse_score_after(d.pop("score_after", UNSET))

        def _parse_issues_after(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        issues_after = _parse_issues_after(d.pop("issues_after", UNSET))

        partner_site_fix_run = cls(
            id=id,
            order_ref=order_ref,
            code=code,
            host=host,
            status=status,
            files=files,
            summary_en=summary_en,
            issues_before=issues_before,
            error=error,
            score_before=score_before,
            score_after=score_after,
            issues_after=issues_after,
        )

        partner_site_fix_run.additional_properties = d
        return partner_site_fix_run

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
