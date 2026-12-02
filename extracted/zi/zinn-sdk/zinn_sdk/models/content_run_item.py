from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.content_run_failure_reason import ContentRunFailureReason
from ..models.content_run_item_state import ContentRunItemState
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContentRunItem")


@_attrs_define
class ContentRunItem:
    """One site's outcome inside a run.

    Attributes:
        id (UUID):
        site_id (UUID):
        site_domain (str):
        state (ContentRunItemState):
        attempts (int):
        reason (ContentRunFailureReason | None | Unset):
        error_code (None | str | Unset): The narrower machine code from the layer that failed.
        detail (None | str | Unset):
        provider (None | str | Unset):
        post_url (None | str | Unset): Where the post landed. Null until it publishes.
        finished_at (datetime.datetime | None | Unset):
    """

    id: UUID
    site_id: UUID
    site_domain: str
    state: ContentRunItemState
    attempts: int
    reason: ContentRunFailureReason | None | Unset = UNSET
    error_code: None | str | Unset = UNSET
    detail: None | str | Unset = UNSET
    provider: None | str | Unset = UNSET
    post_url: None | str | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        site_domain = self.site_domain

        state = self.state.value

        attempts = self.attempts

        reason: None | str | Unset
        if isinstance(self.reason, Unset):
            reason = UNSET
        elif isinstance(self.reason, ContentRunFailureReason):
            reason = self.reason.value
        else:
            reason = self.reason

        error_code: None | str | Unset
        if isinstance(self.error_code, Unset):
            error_code = UNSET
        else:
            error_code = self.error_code

        detail: None | str | Unset
        if isinstance(self.detail, Unset):
            detail = UNSET
        else:
            detail = self.detail

        provider: None | str | Unset
        if isinstance(self.provider, Unset):
            provider = UNSET
        else:
            provider = self.provider

        post_url: None | str | Unset
        if isinstance(self.post_url, Unset):
            post_url = UNSET
        else:
            post_url = self.post_url

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "site_domain": site_domain,
                "state": state,
                "attempts": attempts,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if error_code is not UNSET:
            field_dict["error_code"] = error_code
        if detail is not UNSET:
            field_dict["detail"] = detail
        if provider is not UNSET:
            field_dict["provider"] = provider
        if post_url is not UNSET:
            field_dict["post_url"] = post_url
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        site_domain = d.pop("site_domain")

        state = ContentRunItemState(d.pop("state"))

        attempts = d.pop("attempts")

        def _parse_reason(data: object) -> ContentRunFailureReason | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = ContentRunFailureReason(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ContentRunFailureReason | None | Unset, data)

        reason = _parse_reason(d.pop("reason", UNSET))

        def _parse_error_code(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        error_code = _parse_error_code(d.pop("error_code", UNSET))

        def _parse_detail(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        detail = _parse_detail(d.pop("detail", UNSET))

        def _parse_provider(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        provider = _parse_provider(d.pop("provider", UNSET))

        def _parse_post_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        post_url = _parse_post_url(d.pop("post_url", UNSET))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        content_run_item = cls(
            id=id,
            site_id=site_id,
            site_domain=site_domain,
            state=state,
            attempts=attempts,
            reason=reason,
            error_code=error_code,
            detail=detail,
            provider=provider,
            post_url=post_url,
            finished_at=finished_at,
        )

        content_run_item.additional_properties = d
        return content_run_item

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
