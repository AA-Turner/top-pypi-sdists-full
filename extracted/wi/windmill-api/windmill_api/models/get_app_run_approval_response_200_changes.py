from typing import Any, Dict, List, Type, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetAppRunApprovalResponse200Changes")


@_attrs_define
class GetAppRunApprovalResponse200Changes:
    """What changed since the version the caller approved last.

    Attributes:
        since_version (int):
        added (List[str]):
        removed (List[str]):
        changed (List[str]):
        settings_changed (bool):
    """

    since_version: int
    added: List[str]
    removed: List[str]
    changed: List[str]
    settings_changed: bool
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        since_version = self.since_version
        added = self.added

        removed = self.removed

        changed = self.changed

        settings_changed = self.settings_changed

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "since_version": since_version,
                "added": added,
                "removed": removed,
                "changed": changed,
                "settings_changed": settings_changed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        since_version = d.pop("since_version")

        added = cast(List[str], d.pop("added"))

        removed = cast(List[str], d.pop("removed"))

        changed = cast(List[str], d.pop("changed"))

        settings_changed = d.pop("settings_changed")

        get_app_run_approval_response_200_changes = cls(
            since_version=since_version,
            added=added,
            removed=removed,
            changed=changed,
            settings_changed=settings_changed,
        )

        get_app_run_approval_response_200_changes.additional_properties = d
        return get_app_run_approval_response_200_changes

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
