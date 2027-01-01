from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.notification_resolution_subject import NotificationResolutionSubject


T = TypeVar("T", bound="NotificationResolution")


@_attrs_define
class NotificationResolution:
    """A resolve: the sender withdraws its notifications of a type on a subject.

    Attributes:
        type_ (str): A notification type's full ID, `<service>.<resource>.<event>`: its
            service's registry name, then its ID in that service's catalog.
        org (str): A workspace's ID: its Clerk organization's.
        subject (NotificationResolutionSubject):
        by (str):
        via (list[str]):
    """

    type_: str
    org: str
    subject: NotificationResolutionSubject
    by: str
    via: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.notification_resolution_subject import NotificationResolutionSubject  # noqa: PLC0415

        type_ = self.type_

        org = self.org

        subject = self.subject.to_dict()

        by = self.by

        via = self.via

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "org": org,
                "subject": subject,
                "by": by,
                "via": via,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.notification_resolution_subject import NotificationResolutionSubject  # noqa: PLC0415

        d = dict(src_dict)
        type_ = d.pop("type")

        org = d.pop("org")

        subject = NotificationResolutionSubject.from_dict(d.pop("subject"))

        by = d.pop("by")

        via = cast(list[str], d.pop("via"))

        notification_resolution = cls(
            type_=type_,
            org=org,
            subject=subject,
            by=by,
            via=via,
        )

        notification_resolution.additional_properties = d
        return notification_resolution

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
