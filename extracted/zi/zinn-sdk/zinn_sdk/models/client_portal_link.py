from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_portal_link_ended_by_type_1 import ClientPortalLinkEndedByType1
from ..models.client_portal_link_ended_by_type_2_type_1 import ClientPortalLinkEndedByType2Type1
from ..models.client_portal_link_ended_by_type_3_type_1 import ClientPortalLinkEndedByType3Type1

T = TypeVar("T", bound="ClientPortalLink")


@_attrs_define
class ClientPortalLink:
    """
    Attributes:
        id (UUID):
        client_id (UUID):
        label (str):
        url (None | str): `null` once the link has ended. On the agency's own panel hostname once the edge serves it,
            our API host until then.
        live (bool):
        expires_at (datetime.datetime | None): The end chosen when the link was made.
        ends_at (datetime.datetime): When the link ends if nobody opens it again: the chosen end or 12 months after the
            last visit, whichever comes first.
        ended_by (ClientPortalLinkEndedByType1 | ClientPortalLinkEndedByType2Type1 | ClientPortalLinkEndedByType3Type1 |
            None): `null` while live. Only an `unused` link can be turned on again.
        revoked_at (datetime.datetime | None):
        views (int):
        last_viewed_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    client_id: UUID
    label: str
    url: None | str
    live: bool
    expires_at: datetime.datetime | None
    ends_at: datetime.datetime
    ended_by: (
        ClientPortalLinkEndedByType1 | ClientPortalLinkEndedByType2Type1 | ClientPortalLinkEndedByType3Type1 | None
    )
    revoked_at: datetime.datetime | None
    views: int
    last_viewed_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        client_id = str(self.client_id)

        label = self.label

        url: None | str
        url = self.url

        live = self.live

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        ends_at = self.ends_at.isoformat()

        ended_by: None | str
        if isinstance(self.ended_by, ClientPortalLinkEndedByType1):
            ended_by = self.ended_by.value
        elif isinstance(self.ended_by, ClientPortalLinkEndedByType2Type1):
            ended_by = self.ended_by.value
        elif isinstance(self.ended_by, ClientPortalLinkEndedByType3Type1):
            ended_by = self.ended_by.value
        else:
            ended_by = self.ended_by

        revoked_at: None | str
        if isinstance(self.revoked_at, datetime.datetime):
            revoked_at = self.revoked_at.isoformat()
        else:
            revoked_at = self.revoked_at

        views = self.views

        last_viewed_at: None | str
        if isinstance(self.last_viewed_at, datetime.datetime):
            last_viewed_at = self.last_viewed_at.isoformat()
        else:
            last_viewed_at = self.last_viewed_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "client_id": client_id,
                "label": label,
                "url": url,
                "live": live,
                "expires_at": expires_at,
                "ends_at": ends_at,
                "ended_by": ended_by,
                "revoked_at": revoked_at,
                "views": views,
                "last_viewed_at": last_viewed_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        client_id = UUID(d.pop("client_id"))

        label = d.pop("label")

        def _parse_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        url = _parse_url(d.pop("url"))

        live = d.pop("live")

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        def _parse_ended_by(
            data: object,
        ) -> (
            ClientPortalLinkEndedByType1 | ClientPortalLinkEndedByType2Type1 | ClientPortalLinkEndedByType3Type1 | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ended_by_type_1 = ClientPortalLinkEndedByType1(data)

                return ended_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ended_by_type_2_type_1 = ClientPortalLinkEndedByType2Type1(data)

                return ended_by_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ended_by_type_3_type_1 = ClientPortalLinkEndedByType3Type1(data)

                return ended_by_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ClientPortalLinkEndedByType1
                | ClientPortalLinkEndedByType2Type1
                | ClientPortalLinkEndedByType3Type1
                | None,
                data,
            )

        ended_by = _parse_ended_by(d.pop("ended_by"))

        def _parse_revoked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_at_type_0 = datetime.datetime.fromisoformat(data)

                return revoked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        revoked_at = _parse_revoked_at(d.pop("revoked_at"))

        views = d.pop("views")

        def _parse_last_viewed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_viewed_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_viewed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_viewed_at = _parse_last_viewed_at(d.pop("last_viewed_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        client_portal_link = cls(
            id=id,
            client_id=client_id,
            label=label,
            url=url,
            live=live,
            expires_at=expires_at,
            ends_at=ends_at,
            ended_by=ended_by,
            revoked_at=revoked_at,
            views=views,
            last_viewed_at=last_viewed_at,
            created_at=created_at,
        )

        client_portal_link.additional_properties = d
        return client_portal_link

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
