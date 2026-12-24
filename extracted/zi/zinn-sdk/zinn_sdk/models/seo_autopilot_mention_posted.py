from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_mention_kind import SeoAutopilotMentionKind
from ..models.seo_autopilot_mention_state import SeoAutopilotMentionState

T = TypeVar("T", bound="SeoAutopilotMentionPosted")


@_attrs_define
class SeoAutopilotMentionPosted:
    """
    Attributes:
        id (UUID):
        kind (SeoAutopilotMentionKind):
        state (SeoAutopilotMentionState):
        brand (str):
        target_url (str):
        platform (str):
        thread_url (str):
        draft (str):
        posted_url (str):
        queued_at (datetime.datetime | None):
        posted_at (datetime.datetime | None):
        verified_at (datetime.datetime | None):
        verified (bool):
    """

    id: UUID
    kind: SeoAutopilotMentionKind
    state: SeoAutopilotMentionState
    brand: str
    target_url: str
    platform: str
    thread_url: str
    draft: str
    posted_url: str
    queued_at: datetime.datetime | None
    posted_at: datetime.datetime | None
    verified_at: datetime.datetime | None
    verified: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        state = self.state.value

        brand = self.brand

        target_url = self.target_url

        platform = self.platform

        thread_url = self.thread_url

        draft = self.draft

        posted_url = self.posted_url

        queued_at: None | str
        if isinstance(self.queued_at, datetime.datetime):
            queued_at = self.queued_at.isoformat()
        else:
            queued_at = self.queued_at

        posted_at: None | str
        if isinstance(self.posted_at, datetime.datetime):
            posted_at = self.posted_at.isoformat()
        else:
            posted_at = self.posted_at

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        verified = self.verified

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "state": state,
                "brand": brand,
                "target_url": target_url,
                "platform": platform,
                "thread_url": thread_url,
                "draft": draft,
                "posted_url": posted_url,
                "queued_at": queued_at,
                "posted_at": posted_at,
                "verified_at": verified_at,
                "verified": verified,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SeoAutopilotMentionKind(d.pop("kind"))

        state = SeoAutopilotMentionState(d.pop("state"))

        brand = d.pop("brand")

        target_url = d.pop("target_url")

        platform = d.pop("platform")

        thread_url = d.pop("thread_url")

        draft = d.pop("draft")

        posted_url = d.pop("posted_url")

        def _parse_queued_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                queued_at_type_0 = datetime.datetime.fromisoformat(data)

                return queued_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        queued_at = _parse_queued_at(d.pop("queued_at"))

        def _parse_posted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                posted_at_type_0 = datetime.datetime.fromisoformat(data)

                return posted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        posted_at = _parse_posted_at(d.pop("posted_at"))

        def _parse_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        verified_at = _parse_verified_at(d.pop("verified_at"))

        verified = d.pop("verified")

        seo_autopilot_mention_posted = cls(
            id=id,
            kind=kind,
            state=state,
            brand=brand,
            target_url=target_url,
            platform=platform,
            thread_url=thread_url,
            draft=draft,
            posted_url=posted_url,
            queued_at=queued_at,
            posted_at=posted_at,
            verified_at=verified_at,
            verified=verified,
        )

        seo_autopilot_mention_posted.additional_properties = d
        return seo_autopilot_mention_posted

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
