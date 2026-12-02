from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_item_status import BulkItemStatus

T = TypeVar("T", bound="BulkJobReason")


@_attrs_define
class BulkJobReason:
    """
    Attributes:
        status (BulkItemStatus): One site's outcome. `unsupported` means the site's platform cannot do this at all (no
            shell, no `wp-cli`) — a distinct state from `failed` because nothing went wrong and a retry cannot help, so it
            is never reopened by `retryBulkJobFailures`. `skipped` means the site stopped qualifying between the
            confirmation and its turn — suspended, or WordPress removed — which *can* change, so it is retried. `paused` is
            held by `pauseBulkJob` and not changed yet (Resume makes it `pending`); `cancelled` was never reached because
            the job was stopped — nothing was done to it. Example: succeeded.
        error_code (str):  Example: no_cdn.
        count (int):  Example: 2.
    """

    status: BulkItemStatus
    error_code: str
    count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        error_code = self.error_code

        count = self.count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "error_code": error_code,
                "count": count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = BulkItemStatus(d.pop("status"))

        error_code = d.pop("error_code")

        count = d.pop("count")

        bulk_job_reason = cls(
            status=status,
            error_code=error_code,
            count=count,
        )

        bulk_job_reason.additional_properties = d
        return bulk_job_reason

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
