from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_maker_plugin_plan_generated_type_0 import SiteMakerPluginPlanGeneratedType0
    from ..models.site_maker_plugin_plan_install_item import SiteMakerPluginPlanInstallItem
    from ..models.site_maker_plugin_plan_refusal_type_0 import SiteMakerPluginPlanRefusalType0
    from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0


T = TypeVar("T", bound="SiteMakerPluginPlan")


@_attrs_define
class SiteMakerPluginPlan:
    """
    Attributes:
        install (list[SiteMakerPluginPlanInstallItem]):
        rejected (list[str]): Slugs proposed that are not in the curated set. Counted rather than silently dropped, so a
            plan that lost half its entries does not look like one that only ever had half.
        notes (list[str]): Includes the reason a generated plugin was refused by the scan, when one was.
        generated (None | SiteMakerPluginPlanGeneratedType0 | Unset): The custom plugin, when the site needs one. Its
            source is deliberately not returned; ask for it at publish time and it is regenerated and re-scanned there.
        note_sentences (list[None | SiteMakerSentenceType0] | Unset): One entry per note, in the same order; null for a
            note the model wrote.
        refusal (None | SiteMakerPluginPlanRefusalType0 | Unset): Set when the platform DECLINED on purpose rather than
            failed — out of AI credit, or an org not in good standing. `null` when no refusal happened. ⛔ A separate field
            from `notes` because a consumer has to tell *"we chose not to"* from *"the vendor was unavailable"*: the first
            has an action the customer can take and the second does not, and showing an outage message for a deliberate
            refusal tells a customer to watch a vendor's status page when the true answer is "top up".
    """

    install: list[SiteMakerPluginPlanInstallItem]
    rejected: list[str]
    notes: list[str]
    generated: None | SiteMakerPluginPlanGeneratedType0 | Unset = UNSET
    note_sentences: list[None | SiteMakerSentenceType0] | Unset = UNSET
    refusal: None | SiteMakerPluginPlanRefusalType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_maker_plugin_plan_generated_type_0 import SiteMakerPluginPlanGeneratedType0  # noqa: PLC0415
        from ..models.site_maker_plugin_plan_refusal_type_0 import SiteMakerPluginPlanRefusalType0  # noqa: PLC0415
        from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0  # noqa: PLC0415

        install = []
        for install_item_data in self.install:
            install_item = install_item_data.to_dict()
            install.append(install_item)

        rejected = self.rejected

        notes = self.notes

        generated: dict[str, Any] | None | Unset
        if isinstance(self.generated, Unset):
            generated = UNSET
        elif isinstance(self.generated, SiteMakerPluginPlanGeneratedType0):
            generated = self.generated.to_dict()
        else:
            generated = self.generated

        note_sentences: list[dict[str, Any] | None] | Unset = UNSET
        if not isinstance(self.note_sentences, Unset):
            note_sentences = []
            for note_sentences_item_data in self.note_sentences:
                note_sentences_item: dict[str, Any] | None
                if isinstance(note_sentences_item_data, SiteMakerSentenceType0):
                    note_sentences_item = note_sentences_item_data.to_dict()
                else:
                    note_sentences_item = note_sentences_item_data
                note_sentences.append(note_sentences_item)

        refusal: dict[str, Any] | None | Unset
        if isinstance(self.refusal, Unset):
            refusal = UNSET
        elif isinstance(self.refusal, SiteMakerPluginPlanRefusalType0):
            refusal = self.refusal.to_dict()
        else:
            refusal = self.refusal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "install": install,
                "rejected": rejected,
                "notes": notes,
            }
        )
        if generated is not UNSET:
            field_dict["generated"] = generated
        if note_sentences is not UNSET:
            field_dict["note_sentences"] = note_sentences
        if refusal is not UNSET:
            field_dict["refusal"] = refusal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_maker_plugin_plan_generated_type_0 import SiteMakerPluginPlanGeneratedType0  # noqa: PLC0415
        from ..models.site_maker_plugin_plan_install_item import SiteMakerPluginPlanInstallItem  # noqa: PLC0415
        from ..models.site_maker_plugin_plan_refusal_type_0 import SiteMakerPluginPlanRefusalType0  # noqa: PLC0415
        from ..models.site_maker_sentence_type_0 import SiteMakerSentenceType0  # noqa: PLC0415

        d = dict(src_dict)
        install = []
        _install = d.pop("install")
        for install_item_data in _install:
            install_item = SiteMakerPluginPlanInstallItem.from_dict(install_item_data)

            install.append(install_item)

        rejected = cast(list[str], d.pop("rejected"))

        notes = cast(list[str], d.pop("notes"))

        def _parse_generated(data: object) -> None | SiteMakerPluginPlanGeneratedType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                generated_type_0 = SiteMakerPluginPlanGeneratedType0.from_dict(data)

                return generated_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteMakerPluginPlanGeneratedType0 | Unset, data)

        generated = _parse_generated(d.pop("generated", UNSET))

        _note_sentences = d.pop("note_sentences", UNSET)
        note_sentences: list[None | SiteMakerSentenceType0] | Unset = UNSET
        if _note_sentences is not UNSET:
            note_sentences = []
            for note_sentences_item_data in _note_sentences:

                def _parse_note_sentences_item(data: object) -> None | SiteMakerSentenceType0:
                    if data is None:
                        return data
                    try:
                        if not isinstance(data, dict):
                            raise TypeError()
                        componentsschemas_site_maker_sentence_type_0 = SiteMakerSentenceType0.from_dict(data)

                        return componentsschemas_site_maker_sentence_type_0
                    except (TypeError, ValueError, AttributeError, KeyError):
                        pass
                    return cast(None | SiteMakerSentenceType0, data)

                note_sentences_item = _parse_note_sentences_item(note_sentences_item_data)

                note_sentences.append(note_sentences_item)

        def _parse_refusal(data: object) -> None | SiteMakerPluginPlanRefusalType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                refusal_type_0 = SiteMakerPluginPlanRefusalType0.from_dict(data)

                return refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteMakerPluginPlanRefusalType0 | Unset, data)

        refusal = _parse_refusal(d.pop("refusal", UNSET))

        site_maker_plugin_plan = cls(
            install=install,
            rejected=rejected,
            notes=notes,
            generated=generated,
            note_sentences=note_sentences,
            refusal=refusal,
        )

        site_maker_plugin_plan.additional_properties = d
        return site_maker_plugin_plan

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
