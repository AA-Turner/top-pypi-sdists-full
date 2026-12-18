from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.read_social_listening_sentiment_response_200_sentiment_type_1 import (
    ReadSocialListeningSentimentResponse200SentimentType1,
)
from ..models.read_social_listening_sentiment_response_200_sentiment_type_2_type_1 import (
    ReadSocialListeningSentimentResponse200SentimentType2Type1,
)
from ..models.read_social_listening_sentiment_response_200_sentiment_type_3_type_1 import (
    ReadSocialListeningSentimentResponse200SentimentType3Type1,
)

T = TypeVar("T", bound="ReadSocialListeningSentimentResponse200")


@_attrs_define
class ReadSocialListeningSentimentResponse200:
    """
    Attributes:
        written (bool):
        fallback_reason (str):
        sentiment (None | ReadSocialListeningSentimentResponse200SentimentType1 |
            ReadSocialListeningSentimentResponse200SentimentType2Type1 |
            ReadSocialListeningSentimentResponse200SentimentType3Type1):
    """

    written: bool
    fallback_reason: str
    sentiment: (
        None
        | ReadSocialListeningSentimentResponse200SentimentType1
        | ReadSocialListeningSentimentResponse200SentimentType2Type1
        | ReadSocialListeningSentimentResponse200SentimentType3Type1
    )
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        written = self.written

        fallback_reason = self.fallback_reason

        sentiment: None | str
        if isinstance(self.sentiment, ReadSocialListeningSentimentResponse200SentimentType1):
            sentiment = self.sentiment.value
        elif isinstance(self.sentiment, ReadSocialListeningSentimentResponse200SentimentType2Type1):
            sentiment = self.sentiment.value
        elif isinstance(self.sentiment, ReadSocialListeningSentimentResponse200SentimentType3Type1):
            sentiment = self.sentiment.value
        else:
            sentiment = self.sentiment

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "written": written,
                "fallback_reason": fallback_reason,
                "sentiment": sentiment,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        written = d.pop("written")

        fallback_reason = d.pop("fallback_reason")

        def _parse_sentiment(
            data: object,
        ) -> (
            None
            | ReadSocialListeningSentimentResponse200SentimentType1
            | ReadSocialListeningSentimentResponse200SentimentType2Type1
            | ReadSocialListeningSentimentResponse200SentimentType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sentiment_type_1 = ReadSocialListeningSentimentResponse200SentimentType1(data)

                return sentiment_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sentiment_type_2_type_1 = ReadSocialListeningSentimentResponse200SentimentType2Type1(data)

                return sentiment_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sentiment_type_3_type_1 = ReadSocialListeningSentimentResponse200SentimentType3Type1(data)

                return sentiment_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | ReadSocialListeningSentimentResponse200SentimentType1
                | ReadSocialListeningSentimentResponse200SentimentType2Type1
                | ReadSocialListeningSentimentResponse200SentimentType3Type1,
                data,
            )

        sentiment = _parse_sentiment(d.pop("sentiment"))

        read_social_listening_sentiment_response_200 = cls(
            written=written,
            fallback_reason=fallback_reason,
            sentiment=sentiment,
        )

        read_social_listening_sentiment_response_200.additional_properties = d
        return read_social_listening_sentiment_response_200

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
