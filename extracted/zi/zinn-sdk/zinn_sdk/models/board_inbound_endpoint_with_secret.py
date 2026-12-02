from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_automation_status import BoardAutomationStatus
from ..models.board_inbound_endpoint_signature_scheme import BoardInboundEndpointSignatureScheme
from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardInboundEndpointWithSecret")


@_attrs_define
class BoardInboundEndpointWithSecret:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        endpoint_key (str): The opaque path segment. Not the board id, and unchanged by a secret rotation.
        signature_scheme (BoardInboundEndpointSignatureScheme):
        status (BoardAutomationStatus): `suspended` means WE paused it after repeated failure and it carries a reason
            the customer has not read. It is a third state rather than a reuse of `disabled`, because collapsing them makes
            our decision look like theirs.
        has_secret (bool):
        secret (str): Shown ONCE, here.
        url (str | Unset): The full URL to paste into the sending system.
        request_count (int | Unset):
        rejected_count (int | Unset):
        last_rejection (str | Unset): Why the last refused request was refused — so "my n8n node says 404" is answerable
            from this screen rather than from a support ticket.
        last_seen_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    board_id: UUID
    name: str
    endpoint_key: str
    signature_scheme: BoardInboundEndpointSignatureScheme
    status: BoardAutomationStatus
    has_secret: bool
    secret: str
    url: str | Unset = UNSET
    request_count: int | Unset = UNSET
    rejected_count: int | Unset = UNSET
    last_rejection: str | Unset = UNSET
    last_seen_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        board_id = str(self.board_id)

        name = self.name

        endpoint_key = self.endpoint_key

        signature_scheme = self.signature_scheme.value

        status = self.status.value

        has_secret = self.has_secret

        secret = self.secret

        url = self.url

        request_count = self.request_count

        rejected_count = self.rejected_count

        last_rejection = self.last_rejection

        last_seen_at: None | str | Unset
        if isinstance(self.last_seen_at, Unset):
            last_seen_at = UNSET
        elif isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "name": name,
                "endpoint_key": endpoint_key,
                "signature_scheme": signature_scheme,
                "status": status,
                "has_secret": has_secret,
                "secret": secret,
            }
        )
        if url is not UNSET:
            field_dict["url"] = url
        if request_count is not UNSET:
            field_dict["request_count"] = request_count
        if rejected_count is not UNSET:
            field_dict["rejected_count"] = rejected_count
        if last_rejection is not UNSET:
            field_dict["last_rejection"] = last_rejection
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        name = d.pop("name")

        endpoint_key = d.pop("endpoint_key")

        signature_scheme = BoardInboundEndpointSignatureScheme(d.pop("signature_scheme"))

        status = BoardAutomationStatus(d.pop("status"))

        has_secret = d.pop("has_secret")

        secret = d.pop("secret")

        url = d.pop("url", UNSET)

        request_count = d.pop("request_count", UNSET)

        rejected_count = d.pop("rejected_count", UNSET)

        last_rejection = d.pop("last_rejection", UNSET)

        def _parse_last_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        board_inbound_endpoint_with_secret = cls(
            id=id,
            board_id=board_id,
            name=name,
            endpoint_key=endpoint_key,
            signature_scheme=signature_scheme,
            status=status,
            has_secret=has_secret,
            secret=secret,
            url=url,
            request_count=request_count,
            rejected_count=rejected_count,
            last_rejection=last_rejection,
            last_seen_at=last_seen_at,
            created_at=created_at,
        )

        board_inbound_endpoint_with_secret.additional_properties = d
        return board_inbound_endpoint_with_secret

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
