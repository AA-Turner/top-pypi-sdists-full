from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_error_code import BulkErrorCode
from ..models.bulk_item_status import BulkItemStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.bulk_job_item_file import BulkJobItemFile
    from ..models.refusal import Refusal


T = TypeVar("T", bound="BulkJobItem")


@_attrs_define
class BulkJobItem:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_domain (str): Carried on the row rather than joined, so the report survives the site being deleted mid-job
            — which, on a long run, is not hypothetical.
        status (BulkItemStatus): One site's outcome. `unsupported` means the site's platform cannot do this at all (no
            shell, no `wp-cli`) — a distinct state from `failed` because nothing went wrong and a retry cannot help, so it
            is never reopened by `retryBulkJobFailures`. `skipped` means the site stopped qualifying between the
            confirmation and its turn — suspended, or WordPress removed — which *can* change, so it is retried. `paused` is
            held by `pauseBulkJob` and not changed yet (Resume makes it `pending`); `cancelled` was never reached because
            the job was stopped — nothing was done to it. Example: succeeded.
        error_code (BulkErrorCode | None):
        settled_at (datetime.datetime | None):
        retryable (bool): Whether `retry-failed` would reopen this item: every `failed` item, and every `skipped` item
            whose code is not a final answer. A search that found no such file (`file_missing`, `file_not_regular`) has
            answered and is not retried. A site that cannot do the job at all (`no_cdn`, `site_missing`,
            `unsupported_platform`, `not_wordpress`, `not_php`, `already_deleted`) is not retried either. Count these to
            label a retry control; do not re-derive the rule from `status`.
        file (BulkJobItemFile | None): For a `find_file` or `delete_file` item that succeeded: the file's size and last
            modified time. `null` for every other item, and for a file item written before these facts were recorded.
        before_value (None | str | Unset): P3-155: the site's own value of the setting (a PHP version, `on`/`off`, a
            host, a site mode) read immediately before this job changed it; `null` when none was recorded. "Undo this job"
            puts each site back to its own value.
        row (int | None | Unset): `site_create` (Add many sites) only: the row's line in the uploaded file, the header
            being line 1, so the report says "line 14" in the customer's own terms. `null` for every other operation. Until
            the row's site exists, `site_id` is a placeholder.
        refusal (None | Refusal | Unset): A refused row's own keyed reason, rendered by the client in the reader's
            language: for `site_create` the one-site create path's refusal (domain taken, no site slot, product line not
            allowed); since P6e-021 also any site action whose one-site control refused with a key (e.g.
            `refusal.edge.siteUsesSharedPreview` for a security change on a shared preview address). `null` otherwise. The
            row's create payload is never echoed.
    """

    site_id: UUID
    site_domain: str
    status: BulkItemStatus
    error_code: BulkErrorCode | None
    settled_at: datetime.datetime | None
    retryable: bool
    file: BulkJobItemFile | None
    before_value: None | str | Unset = UNSET
    row: int | None | Unset = UNSET
    refusal: None | Refusal | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.bulk_job_item_file import BulkJobItemFile  # noqa: PLC0415
        from ..models.refusal import Refusal  # noqa: PLC0415

        site_id = str(self.site_id)

        site_domain = self.site_domain

        status = self.status.value

        error_code: None | str
        if isinstance(self.error_code, BulkErrorCode):
            error_code = self.error_code.value
        else:
            error_code = self.error_code

        settled_at: None | str
        if isinstance(self.settled_at, datetime.datetime):
            settled_at = self.settled_at.isoformat()
        else:
            settled_at = self.settled_at

        retryable = self.retryable

        file: dict[str, Any] | None
        if isinstance(self.file, BulkJobItemFile):
            file = self.file.to_dict()
        else:
            file = self.file

        before_value: None | str | Unset
        if isinstance(self.before_value, Unset):
            before_value = UNSET
        else:
            before_value = self.before_value

        row: int | None | Unset
        if isinstance(self.row, Unset):
            row = UNSET
        else:
            row = self.row

        refusal: dict[str, Any] | None | Unset
        if isinstance(self.refusal, Unset):
            refusal = UNSET
        elif isinstance(self.refusal, Refusal):
            refusal = self.refusal.to_dict()
        else:
            refusal = self.refusal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "site_domain": site_domain,
                "status": status,
                "error_code": error_code,
                "settled_at": settled_at,
                "retryable": retryable,
                "file": file,
            }
        )
        if before_value is not UNSET:
            field_dict["before_value"] = before_value
        if row is not UNSET:
            field_dict["row"] = row
        if refusal is not UNSET:
            field_dict["refusal"] = refusal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_job_item_file import BulkJobItemFile  # noqa: PLC0415
        from ..models.refusal import Refusal  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        site_domain = d.pop("site_domain")

        status = BulkItemStatus(d.pop("status"))

        def _parse_error_code(data: object) -> BulkErrorCode | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                error_code_type_0 = BulkErrorCode(data)

                return error_code_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(BulkErrorCode | None, data)

        error_code = _parse_error_code(d.pop("error_code"))

        def _parse_settled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                settled_at_type_0 = datetime.datetime.fromisoformat(data)

                return settled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        settled_at = _parse_settled_at(d.pop("settled_at"))

        retryable = d.pop("retryable")

        def _parse_file(data: object) -> BulkJobItemFile | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                file_type_0 = BulkJobItemFile.from_dict(data)

                return file_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(BulkJobItemFile | None, data)

        file = _parse_file(d.pop("file"))

        def _parse_before_value(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        before_value = _parse_before_value(d.pop("before_value", UNSET))

        def _parse_row(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        row = _parse_row(d.pop("row", UNSET))

        def _parse_refusal(data: object) -> None | Refusal | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                refusal_type_0 = Refusal.from_dict(data)

                return refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Refusal | Unset, data)

        refusal = _parse_refusal(d.pop("refusal", UNSET))

        bulk_job_item = cls(
            site_id=site_id,
            site_domain=site_domain,
            status=status,
            error_code=error_code,
            settled_at=settled_at,
            retryable=retryable,
            file=file,
            before_value=before_value,
            row=row,
            refusal=refusal,
        )

        bulk_job_item.additional_properties = d
        return bulk_job_item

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
