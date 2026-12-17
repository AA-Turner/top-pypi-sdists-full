from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_inbox_suggestions_sentiment import SocialInboxSuggestionsSentiment

T = TypeVar("T", bound="SocialInboxSuggestions")


@_attrs_define
class SocialInboxSuggestions:
    """
    Attributes:
        written (bool):
        fallback_reason (str): Empty when written; else not_in_good_standing, budget_exhausted or ai_unavailable.
        sentiment (SocialInboxSuggestionsSentiment):
        language (None | str): ISO 639-1 code of the message.
        suggestions (list[str]):
    """

    written: bool
    fallback_reason: str
    sentiment: SocialInboxSuggestionsSentiment
    language: None | str
    suggestions: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        written = self.written

        fallback_reason = self.fallback_reason

        sentiment = self.sentiment.value

        language: None | str
        language = self.language

        suggestions = self.suggestions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "written": written,
                "fallback_reason": fallback_reason,
                "sentiment": sentiment,
                "language": language,
                "suggestions": suggestions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        written = d.pop("written")

        fallback_reason = d.pop("fallback_reason")

        sentiment = SocialInboxSuggestionsSentiment(d.pop("sentiment"))

        def _parse_language(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        language = _parse_language(d.pop("language"))

        suggestions = cast(list[str], d.pop("suggestions"))

        social_inbox_suggestions = cls(
            written=written,
            fallback_reason=fallback_reason,
            sentiment=sentiment,
            language=language,
            suggestions=suggestions,
        )

        social_inbox_suggestions.additional_properties = d
        return social_inbox_suggestions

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
