from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_video_aspect import SocialVideoAspect
from ..models.social_video_status import SocialVideoStatus
from ..models.social_video_template import SocialVideoTemplate

if TYPE_CHECKING:
    from ..models.social_video_timeline_type_0 import SocialVideoTimelineType0
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="SocialVideo")


@_attrs_define
class SocialVideo:
    """
    Attributes:
        id (UUID):
        status (SocialVideoStatus):
        locale (str):
        source_url (str):
        source_text (str): The first 280 characters of the source text.
        brand_name (str): The brand on the clip's chip and end card; empty = the workspace's bio page title.
        accent (str): The brand colour (#rrggbb); empty = the bio page accent, else the house blue.
        button (str): The end card's button label; empty = the one the script writes.
        aspect (SocialVideoAspect): The clip's shape: 9:16 (1080x1920, Reels/Shorts/TikTok), 1:1 (1080x1080, feed), 16:9
            (1920x1080, YouTube/LinkedIn).
        template (SocialVideoTemplate): The clip's style template; auto = the AI chose the shape of the script.
        title (str): The script's opening line once written.
        edited_from (None | UUID): The clip this one was edited from in the timeline editor (no credits taken); null for
            an AI-made clip.
        timeline (None | SocialVideoTimelineType0): The script as the timeline editor shows it, once written; null
            before.
        credits_quoted (int): The credits quoted when it was asked for.
        error (str): Why it failed (`plan`, `not_in_good_standing`, `no_source`, `unreachable`, `empty_page`,
            `budget_exhausted`, `ai_unavailable`, `no_script`, `render_failed`, `own_key_broken` (their own AI key failed
            and they had not chosen to continue on credits; nothing charged), `subtitles_failed`); empty otherwise.
        subtitles (None | str): The burned-in subtitle language (row 15c); null = none.
        key_fallback (None | VendorFailure): Set when their own AI key failed and, as they chose in AI models, this clip
            was made on AI credits instead (credential problem); null otherwise.
        asset_id (None | UUID):
        video_url (str): The MP4's URL once done; empty before.
        duration_ms (int | None):
        created_at (datetime.datetime):
    """

    id: UUID
    status: SocialVideoStatus
    locale: str
    source_url: str
    source_text: str
    brand_name: str
    accent: str
    button: str
    aspect: SocialVideoAspect
    template: SocialVideoTemplate
    title: str
    edited_from: None | UUID
    timeline: None | SocialVideoTimelineType0
    credits_quoted: int
    error: str
    subtitles: None | str
    key_fallback: None | VendorFailure
    asset_id: None | UUID
    video_url: str
    duration_ms: int | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.social_video_timeline_type_0 import SocialVideoTimelineType0  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        id = str(self.id)

        status = self.status.value

        locale = self.locale

        source_url = self.source_url

        source_text = self.source_text

        brand_name = self.brand_name

        accent = self.accent

        button = self.button

        aspect = self.aspect.value

        template = self.template.value

        title = self.title

        edited_from: None | str
        if isinstance(self.edited_from, UUID):
            edited_from = str(self.edited_from)
        else:
            edited_from = self.edited_from

        timeline: dict[str, Any] | None
        if isinstance(self.timeline, SocialVideoTimelineType0):
            timeline = self.timeline.to_dict()
        else:
            timeline = self.timeline

        credits_quoted = self.credits_quoted

        error = self.error

        subtitles: None | str
        subtitles = self.subtitles

        key_fallback: dict[str, Any] | None
        if isinstance(self.key_fallback, VendorFailure):
            key_fallback = self.key_fallback.to_dict()
        else:
            key_fallback = self.key_fallback

        asset_id: None | str
        if isinstance(self.asset_id, UUID):
            asset_id = str(self.asset_id)
        else:
            asset_id = self.asset_id

        video_url = self.video_url

        duration_ms: int | None
        duration_ms = self.duration_ms

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "locale": locale,
                "source_url": source_url,
                "source_text": source_text,
                "brand_name": brand_name,
                "accent": accent,
                "button": button,
                "aspect": aspect,
                "template": template,
                "title": title,
                "edited_from": edited_from,
                "timeline": timeline,
                "credits_quoted": credits_quoted,
                "error": error,
                "subtitles": subtitles,
                "key_fallback": key_fallback,
                "asset_id": asset_id,
                "video_url": video_url,
                "duration_ms": duration_ms,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_video_timeline_type_0 import SocialVideoTimelineType0  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = SocialVideoStatus(d.pop("status"))

        locale = d.pop("locale")

        source_url = d.pop("source_url")

        source_text = d.pop("source_text")

        brand_name = d.pop("brand_name")

        accent = d.pop("accent")

        button = d.pop("button")

        aspect = SocialVideoAspect(d.pop("aspect"))

        template = SocialVideoTemplate(d.pop("template"))

        title = d.pop("title")

        def _parse_edited_from(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                edited_from_type_0 = UUID(data)

                return edited_from_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        edited_from = _parse_edited_from(d.pop("edited_from"))

        def _parse_timeline(data: object) -> None | SocialVideoTimelineType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                timeline_type_0 = SocialVideoTimelineType0.from_dict(data)

                return timeline_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SocialVideoTimelineType0, data)

        timeline = _parse_timeline(d.pop("timeline"))

        credits_quoted = d.pop("credits_quoted")

        error = d.pop("error")

        def _parse_subtitles(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        subtitles = _parse_subtitles(d.pop("subtitles"))

        def _parse_key_fallback(data: object) -> None | VendorFailure:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                key_fallback_type_1 = VendorFailure.from_dict(data)

                return key_fallback_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | VendorFailure, data)

        key_fallback = _parse_key_fallback(d.pop("key_fallback"))

        def _parse_asset_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                asset_id_type_0 = UUID(data)

                return asset_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        asset_id = _parse_asset_id(d.pop("asset_id"))

        video_url = d.pop("video_url")

        def _parse_duration_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        duration_ms = _parse_duration_ms(d.pop("duration_ms"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        social_video = cls(
            id=id,
            status=status,
            locale=locale,
            source_url=source_url,
            source_text=source_text,
            brand_name=brand_name,
            accent=accent,
            button=button,
            aspect=aspect,
            template=template,
            title=title,
            edited_from=edited_from,
            timeline=timeline,
            credits_quoted=credits_quoted,
            error=error,
            subtitles=subtitles,
            key_fallback=key_fallback,
            asset_id=asset_id,
            video_url=video_url,
            duration_ms=duration_ms,
            created_at=created_at,
        )

        social_video.additional_properties = d
        return social_video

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
