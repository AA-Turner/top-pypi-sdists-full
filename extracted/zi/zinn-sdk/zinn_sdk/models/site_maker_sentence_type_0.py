from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_maker_sentence_params import SiteMakerSentenceParams


T = TypeVar("T", bound="SiteMakerSentenceType0")


@_attrs_define
class SiteMakerSentenceType0:
    """The catalogue form of the English sentence beside it: a `refusal.*` `key` plus its `params`, so a screen can write
    it in the reader's language. Null when there is no sentence or the platform did not write it; show the text as given
    then.

        Attributes:
            key (str):  Example: refusal.sitemaker.nothingYet.
            params (SiteMakerSentenceParams): The values for the placeholders in a `SiteMakerSentence`, by placeholder name.
    """

    key: str
    params: SiteMakerSentenceParams
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_maker_sentence_params import SiteMakerSentenceParams  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        params = SiteMakerSentenceParams.from_dict(d.pop("params"))

        site_maker_sentence_type_0 = cls(
            key=key,
            params=params,
        )

        site_maker_sentence_type_0.additional_properties = d
        return site_maker_sentence_type_0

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
