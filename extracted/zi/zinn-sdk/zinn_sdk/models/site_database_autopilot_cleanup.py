from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteDatabaseAutopilotCleanup")


@_attrs_define
class SiteDatabaseAutopilotCleanup:
    """
    Attributes:
        deleted (bool):
        optimised (bool):
        bytes_saved (int | None):
    """

    deleted: bool
    optimised: bool
    bytes_saved: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        deleted = self.deleted

        optimised = self.optimised

        bytes_saved: int | None
        bytes_saved = self.bytes_saved

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "deleted": deleted,
                "optimised": optimised,
                "bytesSaved": bytes_saved,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        deleted = d.pop("deleted")

        optimised = d.pop("optimised")

        def _parse_bytes_saved(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        bytes_saved = _parse_bytes_saved(d.pop("bytesSaved"))

        site_database_autopilot_cleanup = cls(
            deleted=deleted,
            optimised=optimised,
            bytes_saved=bytes_saved,
        )

        site_database_autopilot_cleanup.additional_properties = d
        return site_database_autopilot_cleanup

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
