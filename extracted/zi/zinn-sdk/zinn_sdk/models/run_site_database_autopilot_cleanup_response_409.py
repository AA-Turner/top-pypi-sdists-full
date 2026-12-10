from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.run_site_database_autopilot_cleanup_response_409_error import (
    RunSiteDatabaseAutopilotCleanupResponse409Error,
)

T = TypeVar("T", bound="RunSiteDatabaseAutopilotCleanupResponse409")


@_attrs_define
class RunSiteDatabaseAutopilotCleanupResponse409:
    """
    Attributes:
        error (RunSiteDatabaseAutopilotCleanupResponse409Error):
        detail (str):
    """

    error: RunSiteDatabaseAutopilotCleanupResponse409Error
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        error = self.error.value

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "error": error,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        error = RunSiteDatabaseAutopilotCleanupResponse409Error(d.pop("error"))

        detail = d.pop("detail")

        run_site_database_autopilot_cleanup_response_409 = cls(
            error=error,
            detail=detail,
        )

        run_site_database_autopilot_cleanup_response_409.additional_properties = d
        return run_site_database_autopilot_cleanup_response_409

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
