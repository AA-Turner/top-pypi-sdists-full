from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.quote_choice import QuoteChoice


T = TypeVar("T", bound="QuoteFormConfig")


@_attrs_define
class QuoteFormConfig:
    """Everything the public quote and contact forms need to render themselves.

    Attributes:
        turnstile_site_key (None | str): The Cloudflare Turnstile site key, or `null` when no challenge is configured. ⛔
            Public by construction — it ships in the page's HTML — which is why it is served rather than kept secret. ⛔
            `null`, never `""`: the client branches on it.
        max_attachments (int): How many files one submission may carry.
        max_attachment_bytes (int): The ceiling across the WHOLE request, not per file. Five files each inside the per-
            file cap is far more than an anonymous caller should be able to store.
        accepted_types (list[str]): The media types an attachment may be. An allow-list, never a block-list — a block-
            list is a claim that somebody thought of every dangerous format.
        project_types (list[QuoteChoice]):
        budget_bands (list[QuoteChoice]):
        timelines (list[QuoteChoice]):
        contact_topics (list[QuoteChoice]): What a contact message may be about (W43-83).
    """

    turnstile_site_key: None | str
    max_attachments: int
    max_attachment_bytes: int
    accepted_types: list[str]
    project_types: list[QuoteChoice]
    budget_bands: list[QuoteChoice]
    timelines: list[QuoteChoice]
    contact_topics: list[QuoteChoice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        turnstile_site_key: None | str
        turnstile_site_key = self.turnstile_site_key

        max_attachments = self.max_attachments

        max_attachment_bytes = self.max_attachment_bytes

        accepted_types = self.accepted_types

        project_types = []
        for project_types_item_data in self.project_types:
            project_types_item = project_types_item_data.to_dict()
            project_types.append(project_types_item)

        budget_bands = []
        for budget_bands_item_data in self.budget_bands:
            budget_bands_item = budget_bands_item_data.to_dict()
            budget_bands.append(budget_bands_item)

        timelines = []
        for timelines_item_data in self.timelines:
            timelines_item = timelines_item_data.to_dict()
            timelines.append(timelines_item)

        contact_topics = []
        for contact_topics_item_data in self.contact_topics:
            contact_topics_item = contact_topics_item_data.to_dict()
            contact_topics.append(contact_topics_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "turnstile_site_key": turnstile_site_key,
                "max_attachments": max_attachments,
                "max_attachment_bytes": max_attachment_bytes,
                "accepted_types": accepted_types,
                "project_types": project_types,
                "budget_bands": budget_bands,
                "timelines": timelines,
                "contact_topics": contact_topics,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.quote_choice import QuoteChoice  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_turnstile_site_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        turnstile_site_key = _parse_turnstile_site_key(d.pop("turnstile_site_key"))

        max_attachments = d.pop("max_attachments")

        max_attachment_bytes = d.pop("max_attachment_bytes")

        accepted_types = cast(list[str], d.pop("accepted_types"))

        project_types = []
        _project_types = d.pop("project_types")
        for project_types_item_data in _project_types:
            project_types_item = QuoteChoice.from_dict(project_types_item_data)

            project_types.append(project_types_item)

        budget_bands = []
        _budget_bands = d.pop("budget_bands")
        for budget_bands_item_data in _budget_bands:
            budget_bands_item = QuoteChoice.from_dict(budget_bands_item_data)

            budget_bands.append(budget_bands_item)

        timelines = []
        _timelines = d.pop("timelines")
        for timelines_item_data in _timelines:
            timelines_item = QuoteChoice.from_dict(timelines_item_data)

            timelines.append(timelines_item)

        contact_topics = []
        _contact_topics = d.pop("contact_topics")
        for contact_topics_item_data in _contact_topics:
            contact_topics_item = QuoteChoice.from_dict(contact_topics_item_data)

            contact_topics.append(contact_topics_item)

        quote_form_config = cls(
            turnstile_site_key=turnstile_site_key,
            max_attachments=max_attachments,
            max_attachment_bytes=max_attachment_bytes,
            accepted_types=accepted_types,
            project_types=project_types,
            budget_bands=budget_bands,
            timelines=timelines,
            contact_topics=contact_topics,
        )

        quote_form_config.additional_properties = d
        return quote_form_config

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
