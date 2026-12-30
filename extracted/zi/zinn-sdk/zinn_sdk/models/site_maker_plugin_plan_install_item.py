from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0


T = TypeVar("T", bound="SiteMakerPluginPlanInstallItem")


@_attrs_define
class SiteMakerPluginPlanInstallItem:
    """
    Attributes:
        slug (str):
        name (str):
        why (str):
        source (str):
        sentence (None | SiteMakerSentenceType0 | Unset): The catalogue form of the English sentence beside it: a
            `refusal.*` `key` plus its `params`, so a screen can write it in the reader's language. Null when there is no
            sentence or the platform did not write it; show the text as given then.
    """

    slug: str
    name: str
    why: str
    source: str
    sentence: None | SiteMakerSentenceType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0  # noqa: PLC0415

        slug = self.slug

        name = self.name

        why = self.why

        source = self.source

        sentence: dict[str, Any] | None | Unset
        if isinstance(self.sentence, Unset):
            sentence = UNSET
        elif isinstance(self.sentence, SiteMakerSentenceType0):
            sentence = self.sentence.to_dict()
        else:
            sentence = self.sentence

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "name": name,
                "why": why,
                "source": source,
            }
        )
        if sentence is not UNSET:
            field_dict["sentence"] = sentence

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        why = d.pop("why")

        source = d.pop("source")

        def _parse_sentence(data: object) -> None | SiteMakerSentenceType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_site_maker_sentence_type_0 = SiteMakerSentenceType0.from_dict(data)

                return componentsschemas_site_maker_sentence_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteMakerSentenceType0 | Unset, data)

        sentence = _parse_sentence(d.pop("sentence", UNSET))

        site_maker_plugin_plan_install_item = cls(
            slug=slug,
            name=name,
            why=why,
            source=source,
            sentence=sentence,
        )

        site_maker_plugin_plan_install_item.additional_properties = d
        return site_maker_plugin_plan_install_item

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
