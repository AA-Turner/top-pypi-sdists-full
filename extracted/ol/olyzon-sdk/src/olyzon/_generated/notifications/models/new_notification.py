from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.new_notification_params import NewNotificationParams
    from ..models.notification_subject import NotificationSubject
    from ..models.stated_relationships import StatedRelationships
    from ..models.users_audience import UsersAudience
    from ..models.workspace_audience import WorkspaceAudience


T = TypeVar("T", bound="NewNotification")


@_attrs_define
class NewNotification:
    """A send, as `@olyzon-tv/notifications`' publisher makes it
    (`@olyzon-tv/contracts`' `NotificationSend`).

        Attributes:
            type_ (str): A notification type's full ID, `<service>.<resource>.<event>`: its
                service's registry name, then its ID in that service's catalog.
            org (str): A workspace's ID: its Clerk organization's.
            subject (NotificationSubject): The resource a notification is about.
            audience (UsersAudience | WorkspaceAudience): Who may hear a notification: live updates' audience.
            params (NewNotificationParams): The values the type's templates render, checked against its schema.
            dedup_key (str): A second send with the same type and key changes nothing.
            by (str): Who made the change: shown, never notified.
            via (list[str]): The services it came through, outermost first.
            catalog_version (str): A catalog's version: the first 16 hex digits of its content's SHA-256.
            relationships (StatedRelationships | Unset): The people the sender states a relationship with.
    """

    type_: str
    org: str
    subject: NotificationSubject
    audience: UsersAudience | WorkspaceAudience
    params: NewNotificationParams
    dedup_key: str
    by: str
    via: list[str]
    catalog_version: str
    relationships: StatedRelationships | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.new_notification_params import NewNotificationParams  # noqa: PLC0415
        from ..models.notification_subject import NotificationSubject  # noqa: PLC0415
        from ..models.stated_relationships import StatedRelationships  # noqa: PLC0415
        from ..models.users_audience import UsersAudience  # noqa: PLC0415
        from ..models.workspace_audience import WorkspaceAudience  # noqa: PLC0415

        type_ = self.type_

        org = self.org

        subject = self.subject.to_dict()

        audience: dict[str, Any]
        if isinstance(self.audience, WorkspaceAudience):
            audience = self.audience.to_dict()
        else:
            audience = self.audience.to_dict()

        params = self.params.to_dict()

        dedup_key = self.dedup_key

        by = self.by

        via = self.via

        catalog_version = self.catalog_version

        relationships: dict[str, Any] | Unset = UNSET
        if not isinstance(self.relationships, Unset):
            relationships = self.relationships.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "type": type_,
                "org": org,
                "subject": subject,
                "audience": audience,
                "params": params,
                "dedupKey": dedup_key,
                "by": by,
                "via": via,
                "catalogVersion": catalog_version,
            }
        )
        if relationships is not UNSET:
            field_dict["relationships"] = relationships

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.new_notification_params import NewNotificationParams  # noqa: PLC0415
        from ..models.notification_subject import NotificationSubject  # noqa: PLC0415
        from ..models.stated_relationships import StatedRelationships  # noqa: PLC0415
        from ..models.users_audience import UsersAudience  # noqa: PLC0415
        from ..models.workspace_audience import WorkspaceAudience  # noqa: PLC0415

        d = dict(src_dict)
        type_ = d.pop("type")

        org = d.pop("org")

        subject = NotificationSubject.from_dict(d.pop("subject"))

        def _parse_audience(data: object) -> UsersAudience | WorkspaceAudience:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_notification_audience_type_0 = WorkspaceAudience.from_dict(data)

                return componentsschemas_notification_audience_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            componentsschemas_notification_audience_type_1 = UsersAudience.from_dict(data)

            return componentsschemas_notification_audience_type_1

        audience = _parse_audience(d.pop("audience"))

        params = NewNotificationParams.from_dict(d.pop("params"))

        dedup_key = d.pop("dedupKey")

        by = d.pop("by")

        via = cast(list[str], d.pop("via"))

        catalog_version = d.pop("catalogVersion")

        _relationships = d.pop("relationships", UNSET)
        relationships: StatedRelationships | Unset
        if isinstance(_relationships, Unset):
            relationships = UNSET
        else:
            relationships = StatedRelationships.from_dict(_relationships)

        new_notification = cls(
            type_=type_,
            org=org,
            subject=subject,
            audience=audience,
            params=params,
            dedup_key=dedup_key,
            by=by,
            via=via,
            catalog_version=catalog_version,
            relationships=relationships,
        )

        new_notification.additional_properties = d
        return new_notification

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
