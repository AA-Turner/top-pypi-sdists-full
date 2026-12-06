from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tracked_keyword_device import TrackedKeywordDevice
from ..models.tracked_keyword_engine import TrackedKeywordEngine
from ..types import UNSET, Unset

T = TypeVar("T", bound="TrackedKeyword")


@_attrs_define
class TrackedKeyword:
    """One search phrase to track a position for. `phrase` is literally the search query, so it should read as a customer
    would type it. `location` and `language` are the customer's own words — "United Kingdom", "en" — rather than a
    vendor's location id, so the watch-list stays portable if the data supplier changes.

    The market is part of the phrase's identity, not decoration: the same phrase in two countries is two different
    questions with two different answers and two separate costs.

        Attributes:
            phrase (str):
            location (str | Unset):
            language (str | Unset):
            device (TrackedKeywordDevice | Unset): Q321 (V1 "Google versions"): the device the search is made from. Empty is
                desktop. The same phrase on desktop and on mobile is two keywords, each counted against the allowance and each
                checked and billed, exactly as V1 counts a version.
            engine (TrackedKeywordEngine | Unset): P5-058: the search engine the position is read on. Empty is Google. The
                same phrase on Google and on Bing is two keywords, each with its own history, each counted against the allowance
                and each checked and billed at the measured price.
    """

    phrase: str
    location: str | Unset = UNSET
    language: str | Unset = UNSET
    device: TrackedKeywordDevice | Unset = UNSET
    engine: TrackedKeywordEngine | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrase = self.phrase

        location = self.location

        language = self.language

        device: str | Unset = UNSET
        if not isinstance(self.device, Unset):
            device = self.device.value

        engine: str | Unset = UNSET
        if not isinstance(self.engine, Unset):
            engine = self.engine.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phrase": phrase,
            }
        )
        if location is not UNSET:
            field_dict["location"] = location
        if language is not UNSET:
            field_dict["language"] = language
        if device is not UNSET:
            field_dict["device"] = device
        if engine is not UNSET:
            field_dict["engine"] = engine

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phrase = d.pop("phrase")

        location = d.pop("location", UNSET)

        language = d.pop("language", UNSET)

        _device = d.pop("device", UNSET)
        device: TrackedKeywordDevice | Unset
        if isinstance(_device, Unset):
            device = UNSET
        else:
            device = TrackedKeywordDevice(_device)

        _engine = d.pop("engine", UNSET)
        engine: TrackedKeywordEngine | Unset
        if isinstance(_engine, Unset):
            engine = UNSET
        else:
            engine = TrackedKeywordEngine(_engine)

        tracked_keyword = cls(
            phrase=phrase,
            location=location,
            language=language,
            device=device,
            engine=engine,
        )

        tracked_keyword.additional_properties = d
        return tracked_keyword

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
