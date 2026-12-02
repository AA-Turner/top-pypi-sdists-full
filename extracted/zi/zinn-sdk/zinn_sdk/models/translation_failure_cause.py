from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TranslationFailureCause")


@_attrs_define
class TranslationFailureCause:
    """One class of translation failure, and what an operator should do about it.

    Attributes:
        cause (str): Stable classification key. `blocked` (the model refused on safety grounds, on BOTH rungs of the
            escalation ladder), `wrong_script` (answered in another language's script entirely), `intraword` (a foreign
            character welded inside a word — the value is in the right script as a whole, so `wrong_script` cannot see it),
            `passthrough` (came back byte-identical to English), `slug_shape` (not a usable URL path), `glossary` (a
            protected term did not survive), `placeholders` / `icu` / `tags` (the structure of the string changed),
            `provider` (transport or provider error), `other` (unclassified — its presence is itself a signal). Example:
            blocked.
        count (int):
        retry_helps (bool | None): Whether re-queueing these rows can possibly change the outcome. Translation runs at
            temperature 0 with a deterministic prompt, so a safety block and a byte-identical passthrough are **settled, not
            transient**: retrying spends LLM budget to reproduce the same answer. A real backfill of 55 such rows reported
            `0 translated, 55 failed` (#1200). `null` means the class is unclassified so the answer is genuinely unknown —
            never guessed.
        sample_source (str): One real source string from this class, truncated. "byte-identical" means nothing to an
            operator until they can see the source was `{value} MB`.
        sample_error (str): One real stored error, truncated.
    """

    cause: str
    count: int
    retry_helps: bool | None
    sample_source: str
    sample_error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cause = self.cause

        count = self.count

        retry_helps: bool | None
        retry_helps = self.retry_helps

        sample_source = self.sample_source

        sample_error = self.sample_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cause": cause,
                "count": count,
                "retry_helps": retry_helps,
                "sample_source": sample_source,
                "sample_error": sample_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cause = d.pop("cause")

        count = d.pop("count")

        def _parse_retry_helps(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        retry_helps = _parse_retry_helps(d.pop("retry_helps"))

        sample_source = d.pop("sample_source")

        sample_error = d.pop("sample_error")

        translation_failure_cause = cls(
            cause=cause,
            count=count,
            retry_helps=retry_helps,
            sample_source=sample_source,
            sample_error=sample_error,
        )

        translation_failure_cause.additional_properties = d
        return translation_failure_cause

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
