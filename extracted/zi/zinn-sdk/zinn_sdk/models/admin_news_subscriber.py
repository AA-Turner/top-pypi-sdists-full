from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_news_subscriber_source import AdminNewsSubscriberSource
from ..models.admin_news_subscriber_status import AdminNewsSubscriberStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminNewsSubscriber")


@_attrs_define
class AdminNewsSubscriber:
    """One address and its consent record.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        email (str):
        status (AdminNewsSubscriberStatus):
        locale (str):
        source (AdminNewsSubscriberSource):
        wording_version (str):
        requested_at (datetime.datetime):
        source_page (str | Unset):
        wording (str | Unset): The English sentence that version names.
        request_ip (None | str | Unset):
        request_user_agent (str | Unset):
        confirmations_sent (int | Unset):
        last_confirmation_at (datetime.datetime | None | Unset):
        confirmed_at (datetime.datetime | None | Unset):
        confirm_ip (None | str | Unset):
        confirm_user_agent (str | Unset):
        unsubscribed_at (datetime.datetime | None | Unset):
        last_news_at (datetime.datetime | None | Unset):
        news_sent (int | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    email: str
    status: AdminNewsSubscriberStatus
    locale: str
    source: AdminNewsSubscriberSource
    wording_version: str
    requested_at: datetime.datetime
    source_page: str | Unset = UNSET
    wording: str | Unset = UNSET
    request_ip: None | str | Unset = UNSET
    request_user_agent: str | Unset = UNSET
    confirmations_sent: int | Unset = UNSET
    last_confirmation_at: datetime.datetime | None | Unset = UNSET
    confirmed_at: datetime.datetime | None | Unset = UNSET
    confirm_ip: None | str | Unset = UNSET
    confirm_user_agent: str | Unset = UNSET
    unsubscribed_at: datetime.datetime | None | Unset = UNSET
    last_news_at: datetime.datetime | None | Unset = UNSET
    news_sent: int | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        status = self.status.value

        locale = self.locale

        source = self.source.value

        wording_version = self.wording_version

        requested_at = self.requested_at.isoformat()

        source_page = self.source_page

        wording = self.wording

        request_ip: None | str | Unset
        if isinstance(self.request_ip, Unset):
            request_ip = UNSET
        else:
            request_ip = self.request_ip

        request_user_agent = self.request_user_agent

        confirmations_sent = self.confirmations_sent

        last_confirmation_at: None | str | Unset
        if isinstance(self.last_confirmation_at, Unset):
            last_confirmation_at = UNSET
        elif isinstance(self.last_confirmation_at, datetime.datetime):
            last_confirmation_at = self.last_confirmation_at.isoformat()
        else:
            last_confirmation_at = self.last_confirmation_at

        confirmed_at: None | str | Unset
        if isinstance(self.confirmed_at, Unset):
            confirmed_at = UNSET
        elif isinstance(self.confirmed_at, datetime.datetime):
            confirmed_at = self.confirmed_at.isoformat()
        else:
            confirmed_at = self.confirmed_at

        confirm_ip: None | str | Unset
        if isinstance(self.confirm_ip, Unset):
            confirm_ip = UNSET
        else:
            confirm_ip = self.confirm_ip

        confirm_user_agent = self.confirm_user_agent

        unsubscribed_at: None | str | Unset
        if isinstance(self.unsubscribed_at, Unset):
            unsubscribed_at = UNSET
        elif isinstance(self.unsubscribed_at, datetime.datetime):
            unsubscribed_at = self.unsubscribed_at.isoformat()
        else:
            unsubscribed_at = self.unsubscribed_at

        last_news_at: None | str | Unset
        if isinstance(self.last_news_at, Unset):
            last_news_at = UNSET
        elif isinstance(self.last_news_at, datetime.datetime):
            last_news_at = self.last_news_at.isoformat()
        else:
            last_news_at = self.last_news_at

        news_sent = self.news_sent

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "status": status,
                "locale": locale,
                "source": source,
                "wording_version": wording_version,
                "requested_at": requested_at,
            }
        )
        if source_page is not UNSET:
            field_dict["source_page"] = source_page
        if wording is not UNSET:
            field_dict["wording"] = wording
        if request_ip is not UNSET:
            field_dict["request_ip"] = request_ip
        if request_user_agent is not UNSET:
            field_dict["request_user_agent"] = request_user_agent
        if confirmations_sent is not UNSET:
            field_dict["confirmations_sent"] = confirmations_sent
        if last_confirmation_at is not UNSET:
            field_dict["last_confirmation_at"] = last_confirmation_at
        if confirmed_at is not UNSET:
            field_dict["confirmed_at"] = confirmed_at
        if confirm_ip is not UNSET:
            field_dict["confirm_ip"] = confirm_ip
        if confirm_user_agent is not UNSET:
            field_dict["confirm_user_agent"] = confirm_user_agent
        if unsubscribed_at is not UNSET:
            field_dict["unsubscribed_at"] = unsubscribed_at
        if last_news_at is not UNSET:
            field_dict["last_news_at"] = last_news_at
        if news_sent is not UNSET:
            field_dict["news_sent"] = news_sent
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        status = AdminNewsSubscriberStatus(d.pop("status"))

        locale = d.pop("locale")

        source = AdminNewsSubscriberSource(d.pop("source"))

        wording_version = d.pop("wording_version")

        requested_at = datetime.datetime.fromisoformat(d.pop("requested_at"))

        source_page = d.pop("source_page", UNSET)

        wording = d.pop("wording", UNSET)

        def _parse_request_ip(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        request_ip = _parse_request_ip(d.pop("request_ip", UNSET))

        request_user_agent = d.pop("request_user_agent", UNSET)

        confirmations_sent = d.pop("confirmations_sent", UNSET)

        def _parse_last_confirmation_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_confirmation_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_confirmation_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_confirmation_at = _parse_last_confirmation_at(d.pop("last_confirmation_at", UNSET))

        def _parse_confirmed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                confirmed_at_type_0 = datetime.datetime.fromisoformat(data)

                return confirmed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        confirmed_at = _parse_confirmed_at(d.pop("confirmed_at", UNSET))

        def _parse_confirm_ip(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        confirm_ip = _parse_confirm_ip(d.pop("confirm_ip", UNSET))

        confirm_user_agent = d.pop("confirm_user_agent", UNSET)

        def _parse_unsubscribed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unsubscribed_at_type_0 = datetime.datetime.fromisoformat(data)

                return unsubscribed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        unsubscribed_at = _parse_unsubscribed_at(d.pop("unsubscribed_at", UNSET))

        def _parse_last_news_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_news_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_news_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_news_at = _parse_last_news_at(d.pop("last_news_at", UNSET))

        news_sent = d.pop("news_sent", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        admin_news_subscriber = cls(
            id=id,
            email=email,
            status=status,
            locale=locale,
            source=source,
            wording_version=wording_version,
            requested_at=requested_at,
            source_page=source_page,
            wording=wording,
            request_ip=request_ip,
            request_user_agent=request_user_agent,
            confirmations_sent=confirmations_sent,
            last_confirmation_at=last_confirmation_at,
            confirmed_at=confirmed_at,
            confirm_ip=confirm_ip,
            confirm_user_agent=confirm_user_agent,
            unsubscribed_at=unsubscribed_at,
            last_news_at=last_news_at,
            news_sent=news_sent,
            created_at=created_at,
        )

        admin_news_subscriber.additional_properties = d
        return admin_news_subscriber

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
