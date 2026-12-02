from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_preview_headers import CampaignPreviewHeaders


T = TypeVar("T", bound="CampaignPreview")


@_attrs_define
class CampaignPreview:
    """
    Attributes:
        subject (str):
        body_text (str):
        body_html (str):
        headers (CampaignPreviewHeaders): RFC 8058 one-click unsubscribe headers on a marketing message; empty
            otherwise.
        fallbacks (bool | Unset): Whether this was rendered with fallbacks only, echoed so the composer can label the
            panel honestly.
    """

    subject: str
    body_text: str
    body_html: str
    headers: CampaignPreviewHeaders
    fallbacks: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        subject = self.subject

        body_text = self.body_text

        body_html = self.body_html

        headers = self.headers.to_dict()

        fallbacks = self.fallbacks

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "subject": subject,
                "body_text": body_text,
                "body_html": body_html,
                "headers": headers,
            }
        )
        if fallbacks is not UNSET:
            field_dict["fallbacks"] = fallbacks

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_preview_headers import CampaignPreviewHeaders  # noqa: PLC0415

        d = dict(src_dict)
        subject = d.pop("subject")

        body_text = d.pop("body_text")

        body_html = d.pop("body_html")

        headers = CampaignPreviewHeaders.from_dict(d.pop("headers"))

        fallbacks = d.pop("fallbacks", UNSET)

        campaign_preview = cls(
            subject=subject,
            body_text=body_text,
            body_html=body_html,
            headers=headers,
            fallbacks=fallbacks,
        )

        return campaign_preview
