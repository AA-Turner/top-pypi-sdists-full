from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="DraftSiteModePageResponse200")


@_attrs_define
class DraftSiteModePageResponse200:
    """
    Attributes:
        headline (str):
        message (str):
        template_key (str): A design key, or empty for the site's own look.
        niche (str):
        charged_usd_micros (int):
        funding (str):
    """

    headline: str
    message: str
    template_key: str
    niche: str
    charged_usd_micros: int
    funding: str

    def to_dict(self) -> dict[str, Any]:
        headline = self.headline

        message = self.message

        template_key = self.template_key

        niche = self.niche

        charged_usd_micros = self.charged_usd_micros

        funding = self.funding

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "headline": headline,
                "message": message,
                "template_key": template_key,
                "niche": niche,
                "charged_usd_micros": charged_usd_micros,
                "funding": funding,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        headline = d.pop("headline")

        message = d.pop("message")

        template_key = d.pop("template_key")

        niche = d.pop("niche")

        charged_usd_micros = d.pop("charged_usd_micros")

        funding = d.pop("funding")

        draft_site_mode_page_response_200 = cls(
            headline=headline,
            message=message,
            template_key=template_key,
            niche=niche,
            charged_usd_micros=charged_usd_micros,
            funding=funding,
        )

        return draft_site_mode_page_response_200
