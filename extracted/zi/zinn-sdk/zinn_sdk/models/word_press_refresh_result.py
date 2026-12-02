from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.word_press_refresh_result_status import WordPressRefreshResultStatus

T = TypeVar("T", bound="WordPressRefreshResult")


@_attrs_define
class WordPressRefreshResult:
    """
    Attributes:
        site_id (UUID):
        status (WordPressRefreshResultStatus): `queued`: handed to the background job, whose result lands on the site's
            row in the list. ⛔ A site outside the caller's scope is `skipped`, never a 404 for the whole batch — which would
            confirm that a foreign site id exists.
        error_code (str):
    """

    site_id: UUID
    status: WordPressRefreshResultStatus
    error_code: str

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        status = self.status.value

        error_code = self.error_code

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "status": status,
                "error_code": error_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        status = WordPressRefreshResultStatus(d.pop("status"))

        error_code = d.pop("error_code")

        word_press_refresh_result = cls(
            site_id=site_id,
            status=status,
            error_code=error_code,
        )

        return word_press_refresh_result
