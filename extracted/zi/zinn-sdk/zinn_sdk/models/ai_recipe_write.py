from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_recipe_write_anchor_policy import AiRecipeWriteAnchorPolicy
from ..models.ai_recipe_write_cadence import AiRecipeWriteCadence
from ..models.ai_recipe_write_capability_policy import AiRecipeWriteCapabilityPolicy
from ..models.ai_recipe_write_inline_placement import AiRecipeWriteInlinePlacement
from ..models.ai_recipe_write_publish_mode import AiRecipeWritePublishMode
from ..models.ai_recipe_write_target_kind import AiRecipeWriteTargetKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_anchor import AiAnchor


T = TypeVar("T", bound="AiRecipeWrite")


@_attrs_define
class AiRecipeWrite:
    """
    Attributes:
        name (str):
        is_enabled (bool | Unset):
        brief (str | Unset):
        tone (str | Unset):
        word_count (int | Unset):
        language (str | Unset):
        posts_per_run (int | Unset):
        provider (str | Unset):
        model_id (str | Unset):
        model_family (str | Unset):
        anchors (list[AiAnchor] | Unset):
        anchor_policy (AiRecipeWriteAnchorPolicy | Unset):
        link_set_id (None | Unset | UUID): The reusable link set this recipe draws its links from, or `null` to use the
            recipe's own `anchors`. When set it **replaces** `anchors` rather than adding to them — two sources with a merge
            rule between them is a distribution nobody can predict, and the point of a weighted set is that the split is
            stated. Send `null` to clear it. Refused if the set is not on this account.
        cadence (AiRecipeWriteCadence | Unset):
        cadence_hour_utc (int | Unset):
        cadence_dow (int | Unset):
        cadence_dom (int | Unset):
        target_kind (AiRecipeWriteTargetKind | Unset):
        target_sites (list[str] | Unset):
        target_site_group_id (None | Unset | UUID):
        target_cms_target_ids (list[str] | Unset):
        target_category (str | Unset):
        requires_capabilities (list[str] | Unset):
        capability_policy (AiRecipeWriteCapabilityPolicy | Unset):
        image_provider (str | Unset):
        image_model (str | Unset):
        featured_image (bool | Unset):
        inline_image_count (int | Unset):
        inline_placement (AiRecipeWriteInlinePlacement | Unset):
        image_style (str | Unset):
        publish_mode (AiRecipeWritePublishMode | Unset):
        schedule_offset_hours (int | Unset):
        schedule_stagger_minutes (int | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    name: str
    is_enabled: bool | Unset = UNSET
    brief: str | Unset = UNSET
    tone: str | Unset = UNSET
    word_count: int | Unset = UNSET
    language: str | Unset = UNSET
    posts_per_run: int | Unset = UNSET
    provider: str | Unset = UNSET
    model_id: str | Unset = UNSET
    model_family: str | Unset = UNSET
    anchors: list[AiAnchor] | Unset = UNSET
    anchor_policy: AiRecipeWriteAnchorPolicy | Unset = UNSET
    link_set_id: None | Unset | UUID = UNSET
    cadence: AiRecipeWriteCadence | Unset = UNSET
    cadence_hour_utc: int | Unset = UNSET
    cadence_dow: int | Unset = UNSET
    cadence_dom: int | Unset = UNSET
    target_kind: AiRecipeWriteTargetKind | Unset = UNSET
    target_sites: list[str] | Unset = UNSET
    target_site_group_id: None | Unset | UUID = UNSET
    target_cms_target_ids: list[str] | Unset = UNSET
    target_category: str | Unset = UNSET
    requires_capabilities: list[str] | Unset = UNSET
    capability_policy: AiRecipeWriteCapabilityPolicy | Unset = UNSET
    image_provider: str | Unset = UNSET
    image_model: str | Unset = UNSET
    featured_image: bool | Unset = UNSET
    inline_image_count: int | Unset = UNSET
    inline_placement: AiRecipeWriteInlinePlacement | Unset = UNSET
    image_style: str | Unset = UNSET
    publish_mode: AiRecipeWritePublishMode | Unset = UNSET
    schedule_offset_hours: int | Unset = UNSET
    schedule_stagger_minutes: int | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        is_enabled = self.is_enabled

        brief = self.brief

        tone = self.tone

        word_count = self.word_count

        language = self.language

        posts_per_run = self.posts_per_run

        provider = self.provider

        model_id = self.model_id

        model_family = self.model_family

        anchors: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.anchors, Unset):
            anchors = []
            for anchors_item_data in self.anchors:
                anchors_item = anchors_item_data.to_dict()
                anchors.append(anchors_item)

        anchor_policy: str | Unset = UNSET
        if not isinstance(self.anchor_policy, Unset):
            anchor_policy = self.anchor_policy.value

        link_set_id: None | str | Unset
        if isinstance(self.link_set_id, Unset):
            link_set_id = UNSET
        elif isinstance(self.link_set_id, UUID):
            link_set_id = str(self.link_set_id)
        else:
            link_set_id = self.link_set_id

        cadence: str | Unset = UNSET
        if not isinstance(self.cadence, Unset):
            cadence = self.cadence.value

        cadence_hour_utc = self.cadence_hour_utc

        cadence_dow = self.cadence_dow

        cadence_dom = self.cadence_dom

        target_kind: str | Unset = UNSET
        if not isinstance(self.target_kind, Unset):
            target_kind = self.target_kind.value

        target_sites: list[str] | Unset = UNSET
        if not isinstance(self.target_sites, Unset):
            target_sites = self.target_sites

        target_site_group_id: None | str | Unset
        if isinstance(self.target_site_group_id, Unset):
            target_site_group_id = UNSET
        elif isinstance(self.target_site_group_id, UUID):
            target_site_group_id = str(self.target_site_group_id)
        else:
            target_site_group_id = self.target_site_group_id

        target_cms_target_ids: list[str] | Unset = UNSET
        if not isinstance(self.target_cms_target_ids, Unset):
            target_cms_target_ids = self.target_cms_target_ids

        target_category = self.target_category

        requires_capabilities: list[str] | Unset = UNSET
        if not isinstance(self.requires_capabilities, Unset):
            requires_capabilities = self.requires_capabilities

        capability_policy: str | Unset = UNSET
        if not isinstance(self.capability_policy, Unset):
            capability_policy = self.capability_policy.value

        image_provider = self.image_provider

        image_model = self.image_model

        featured_image = self.featured_image

        inline_image_count = self.inline_image_count

        inline_placement: str | Unset = UNSET
        if not isinstance(self.inline_placement, Unset):
            inline_placement = self.inline_placement.value

        image_style = self.image_style

        publish_mode: str | Unset = UNSET
        if not isinstance(self.publish_mode, Unset):
            publish_mode = self.publish_mode.value

        schedule_offset_hours = self.schedule_offset_hours

        schedule_stagger_minutes = self.schedule_stagger_minutes

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if is_enabled is not UNSET:
            field_dict["is_enabled"] = is_enabled
        if brief is not UNSET:
            field_dict["brief"] = brief
        if tone is not UNSET:
            field_dict["tone"] = tone
        if word_count is not UNSET:
            field_dict["word_count"] = word_count
        if language is not UNSET:
            field_dict["language"] = language
        if posts_per_run is not UNSET:
            field_dict["posts_per_run"] = posts_per_run
        if provider is not UNSET:
            field_dict["provider"] = provider
        if model_id is not UNSET:
            field_dict["model_id"] = model_id
        if model_family is not UNSET:
            field_dict["model_family"] = model_family
        if anchors is not UNSET:
            field_dict["anchors"] = anchors
        if anchor_policy is not UNSET:
            field_dict["anchor_policy"] = anchor_policy
        if link_set_id is not UNSET:
            field_dict["link_set_id"] = link_set_id
        if cadence is not UNSET:
            field_dict["cadence"] = cadence
        if cadence_hour_utc is not UNSET:
            field_dict["cadence_hour_utc"] = cadence_hour_utc
        if cadence_dow is not UNSET:
            field_dict["cadence_dow"] = cadence_dow
        if cadence_dom is not UNSET:
            field_dict["cadence_dom"] = cadence_dom
        if target_kind is not UNSET:
            field_dict["target_kind"] = target_kind
        if target_sites is not UNSET:
            field_dict["target_sites"] = target_sites
        if target_site_group_id is not UNSET:
            field_dict["target_site_group_id"] = target_site_group_id
        if target_cms_target_ids is not UNSET:
            field_dict["target_cms_target_ids"] = target_cms_target_ids
        if target_category is not UNSET:
            field_dict["target_category"] = target_category
        if requires_capabilities is not UNSET:
            field_dict["requires_capabilities"] = requires_capabilities
        if capability_policy is not UNSET:
            field_dict["capability_policy"] = capability_policy
        if image_provider is not UNSET:
            field_dict["image_provider"] = image_provider
        if image_model is not UNSET:
            field_dict["image_model"] = image_model
        if featured_image is not UNSET:
            field_dict["featured_image"] = featured_image
        if inline_image_count is not UNSET:
            field_dict["inline_image_count"] = inline_image_count
        if inline_placement is not UNSET:
            field_dict["inline_placement"] = inline_placement
        if image_style is not UNSET:
            field_dict["image_style"] = image_style
        if publish_mode is not UNSET:
            field_dict["publish_mode"] = publish_mode
        if schedule_offset_hours is not UNSET:
            field_dict["schedule_offset_hours"] = schedule_offset_hours
        if schedule_stagger_minutes is not UNSET:
            field_dict["schedule_stagger_minutes"] = schedule_stagger_minutes
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_anchor import AiAnchor  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        is_enabled = d.pop("is_enabled", UNSET)

        brief = d.pop("brief", UNSET)

        tone = d.pop("tone", UNSET)

        word_count = d.pop("word_count", UNSET)

        language = d.pop("language", UNSET)

        posts_per_run = d.pop("posts_per_run", UNSET)

        provider = d.pop("provider", UNSET)

        model_id = d.pop("model_id", UNSET)

        model_family = d.pop("model_family", UNSET)

        _anchors = d.pop("anchors", UNSET)
        anchors: list[AiAnchor] | Unset = UNSET
        if _anchors is not UNSET:
            anchors = []
            for anchors_item_data in _anchors:
                anchors_item = AiAnchor.from_dict(anchors_item_data)

                anchors.append(anchors_item)

        _anchor_policy = d.pop("anchor_policy", UNSET)
        anchor_policy: AiRecipeWriteAnchorPolicy | Unset
        if isinstance(_anchor_policy, Unset):
            anchor_policy = UNSET
        else:
            anchor_policy = AiRecipeWriteAnchorPolicy(_anchor_policy)

        def _parse_link_set_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                link_set_id_type_0 = UUID(data)

                return link_set_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        link_set_id = _parse_link_set_id(d.pop("link_set_id", UNSET))

        _cadence = d.pop("cadence", UNSET)
        cadence: AiRecipeWriteCadence | Unset
        if isinstance(_cadence, Unset):
            cadence = UNSET
        else:
            cadence = AiRecipeWriteCadence(_cadence)

        cadence_hour_utc = d.pop("cadence_hour_utc", UNSET)

        cadence_dow = d.pop("cadence_dow", UNSET)

        cadence_dom = d.pop("cadence_dom", UNSET)

        _target_kind = d.pop("target_kind", UNSET)
        target_kind: AiRecipeWriteTargetKind | Unset
        if isinstance(_target_kind, Unset):
            target_kind = UNSET
        else:
            target_kind = AiRecipeWriteTargetKind(_target_kind)

        target_sites = cast(list[str], d.pop("target_sites", UNSET))

        def _parse_target_site_group_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                target_site_group_id_type_0 = UUID(data)

                return target_site_group_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        target_site_group_id = _parse_target_site_group_id(d.pop("target_site_group_id", UNSET))

        target_cms_target_ids = cast(list[str], d.pop("target_cms_target_ids", UNSET))

        target_category = d.pop("target_category", UNSET)

        requires_capabilities = cast(list[str], d.pop("requires_capabilities", UNSET))

        _capability_policy = d.pop("capability_policy", UNSET)
        capability_policy: AiRecipeWriteCapabilityPolicy | Unset
        if isinstance(_capability_policy, Unset):
            capability_policy = UNSET
        else:
            capability_policy = AiRecipeWriteCapabilityPolicy(_capability_policy)

        image_provider = d.pop("image_provider", UNSET)

        image_model = d.pop("image_model", UNSET)

        featured_image = d.pop("featured_image", UNSET)

        inline_image_count = d.pop("inline_image_count", UNSET)

        _inline_placement = d.pop("inline_placement", UNSET)
        inline_placement: AiRecipeWriteInlinePlacement | Unset
        if isinstance(_inline_placement, Unset):
            inline_placement = UNSET
        else:
            inline_placement = AiRecipeWriteInlinePlacement(_inline_placement)

        image_style = d.pop("image_style", UNSET)

        _publish_mode = d.pop("publish_mode", UNSET)
        publish_mode: AiRecipeWritePublishMode | Unset
        if isinstance(_publish_mode, Unset):
            publish_mode = UNSET
        else:
            publish_mode = AiRecipeWritePublishMode(_publish_mode)

        schedule_offset_hours = d.pop("schedule_offset_hours", UNSET)

        schedule_stagger_minutes = d.pop("schedule_stagger_minutes", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        ai_recipe_write = cls(
            name=name,
            is_enabled=is_enabled,
            brief=brief,
            tone=tone,
            word_count=word_count,
            language=language,
            posts_per_run=posts_per_run,
            provider=provider,
            model_id=model_id,
            model_family=model_family,
            anchors=anchors,
            anchor_policy=anchor_policy,
            link_set_id=link_set_id,
            cadence=cadence,
            cadence_hour_utc=cadence_hour_utc,
            cadence_dow=cadence_dow,
            cadence_dom=cadence_dom,
            target_kind=target_kind,
            target_sites=target_sites,
            target_site_group_id=target_site_group_id,
            target_cms_target_ids=target_cms_target_ids,
            target_category=target_category,
            requires_capabilities=requires_capabilities,
            capability_policy=capability_policy,
            image_provider=image_provider,
            image_model=image_model,
            featured_image=featured_image,
            inline_image_count=inline_image_count,
            inline_placement=inline_placement,
            image_style=image_style,
            publish_mode=publish_mode,
            schedule_offset_hours=schedule_offset_hours,
            schedule_stagger_minutes=schedule_stagger_minutes,
            org_id=org_id,
        )

        ai_recipe_write.additional_properties = d
        return ai_recipe_write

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
