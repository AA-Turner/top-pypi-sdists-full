from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_recipe_anchor_policy import AiRecipeAnchorPolicy
from ..models.ai_recipe_cadence import AiRecipeCadence
from ..models.ai_recipe_capability_policy import AiRecipeCapabilityPolicy
from ..models.ai_recipe_inline_placement import AiRecipeInlinePlacement
from ..models.ai_recipe_publish_mode import AiRecipePublishMode
from ..models.ai_recipe_target_kind import AiRecipeTargetKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_anchor import AiAnchor


T = TypeVar("T", bound="AiRecipe")


@_attrs_define
class AiRecipe:
    """A customer's reusable posting configuration — brief, tone, length, language, anchors, cadence, targets, images and
    how far it goes on its own.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            name (str):
            is_enabled (bool):
            cadence (AiRecipeCadence):
            publish_mode (AiRecipePublishMode): ⚖️ Owner ruling 2026-08-20: a **per-recipe** switch defaulting to `draft`.
                `draft` writes into the library and schedules nothing; `schedule` queues placements the customer can still
                cancel; `publish` places them for the next sweep with no human step.
            created_at (datetime.datetime):
            brief (str | Unset):
            tone (str | Unset):
            word_count (int | Unset):
            language (str | Unset): BCP-47, or empty for "the language the brief is written in".
            posts_per_run (int | Unset): ⛔ Capped at 10. Two hundred articles from one brief are two hundred near-identical
                articles, which is a **footprint** — the exact thing the Footprint-Free line is sold to avoid.
            provider (str | Unset): Blank = whatever the funding route resolves to.
            model_id (str | Unset): Blank = the newest verified model in the family.
            model_family (str | Unset):
            anchors (list[AiAnchor] | Unset):
            anchor_policy (AiRecipeAnchorPolicy | Unset):
            link_set_id (None | Unset | UUID): The reusable link set this recipe draws its links from, or `null` to use the
                recipe's own `anchors`. When set it **replaces** `anchors` rather than adding to them — two sources with a merge
                rule between them is a distribution nobody can predict, and the point of a weighted set is that the split is
                stated. Send `null` to clear it. Refused if the set is not on this account.
            cadence_hour_utc (int | Unset):
            cadence_dow (int | Unset): 0 = Monday.
            cadence_dom (int | Unset): ⛔ Never 29-31: a monthly recipe set to the 31st would skip February silently, and a
                schedule that stops without an error is the failure this feature prevents.
            next_run_at (datetime.datetime | None | Unset):
            last_run_at (datetime.datetime | None | Unset):
            target_kind (AiRecipeTargetKind | Unset):
            target_sites (list[str] | Unset):
            target_site_group_id (None | Unset | UUID):
            target_cms_target_ids (list[str] | Unset):
            target_category (str | Unset):
            requires_capabilities (list[str] | Unset): Capability ids the target must support, e.g.
                `cms_target:featured_image`. Enforced on every run: each site's capabilities are read from its CMS target and
                any shortfall is handled per `capability_policy`. A site whose capabilities are not yet known — never probed —
                is NOT treated as a shortfall, because "we have not looked" and "it cannot do this" are different facts.
            capability_policy (AiRecipeCapabilityPolicy | Unset): What to do when a target cannot do something the recipe
                requires. Default `refuse` — silently dropping a requested field is the failure this exists to stop. `refuse`
                skips that site and records why; `degrade` publishes without the field and records what was dropped; `ask`
                currently behaves as `refuse`, because there is no surface to ask on yet — it will never publish something you
                asked to be consulted about.
            image_provider (str | Unset):
            image_model (str | Unset):
            featured_image (bool | Unset):
            inline_image_count (int | Unset):
            inline_placement (AiRecipeInlinePlacement | Unset):
            image_style (str | Unset):
            schedule_offset_hours (int | Unset):
            schedule_stagger_minutes (int | Unset): Minutes between consecutive posts in one run. ⛔ Not cosmetic: a network
                whose articles all appear in the same minute is a footprint.
            blocking_providers (list[str] | Unset): Providers this recipe needs a working key for and does not have. Empty
                means it can run now. ⚖️ A recipe naming no provider is never blocked — credits are the default route and BYO
                keys the alternative (owner, 2026-08-20).
            updated_at (datetime.datetime | Unset):
    """

    id: UUID
    name: str
    is_enabled: bool
    cadence: AiRecipeCadence
    publish_mode: AiRecipePublishMode
    created_at: datetime.datetime
    brief: str | Unset = UNSET
    tone: str | Unset = UNSET
    word_count: int | Unset = UNSET
    language: str | Unset = UNSET
    posts_per_run: int | Unset = UNSET
    provider: str | Unset = UNSET
    model_id: str | Unset = UNSET
    model_family: str | Unset = UNSET
    anchors: list[AiAnchor] | Unset = UNSET
    anchor_policy: AiRecipeAnchorPolicy | Unset = UNSET
    link_set_id: None | Unset | UUID = UNSET
    cadence_hour_utc: int | Unset = UNSET
    cadence_dow: int | Unset = UNSET
    cadence_dom: int | Unset = UNSET
    next_run_at: datetime.datetime | None | Unset = UNSET
    last_run_at: datetime.datetime | None | Unset = UNSET
    target_kind: AiRecipeTargetKind | Unset = UNSET
    target_sites: list[str] | Unset = UNSET
    target_site_group_id: None | Unset | UUID = UNSET
    target_cms_target_ids: list[str] | Unset = UNSET
    target_category: str | Unset = UNSET
    requires_capabilities: list[str] | Unset = UNSET
    capability_policy: AiRecipeCapabilityPolicy | Unset = UNSET
    image_provider: str | Unset = UNSET
    image_model: str | Unset = UNSET
    featured_image: bool | Unset = UNSET
    inline_image_count: int | Unset = UNSET
    inline_placement: AiRecipeInlinePlacement | Unset = UNSET
    image_style: str | Unset = UNSET
    schedule_offset_hours: int | Unset = UNSET
    schedule_stagger_minutes: int | Unset = UNSET
    blocking_providers: list[str] | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        is_enabled = self.is_enabled

        cadence = self.cadence.value

        publish_mode = self.publish_mode.value

        created_at = self.created_at.isoformat()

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

        cadence_hour_utc = self.cadence_hour_utc

        cadence_dow = self.cadence_dow

        cadence_dom = self.cadence_dom

        next_run_at: None | str | Unset
        if isinstance(self.next_run_at, Unset):
            next_run_at = UNSET
        elif isinstance(self.next_run_at, datetime.datetime):
            next_run_at = self.next_run_at.isoformat()
        else:
            next_run_at = self.next_run_at

        last_run_at: None | str | Unset
        if isinstance(self.last_run_at, Unset):
            last_run_at = UNSET
        elif isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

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

        schedule_offset_hours = self.schedule_offset_hours

        schedule_stagger_minutes = self.schedule_stagger_minutes

        blocking_providers: list[str] | Unset = UNSET
        if not isinstance(self.blocking_providers, Unset):
            blocking_providers = self.blocking_providers

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "is_enabled": is_enabled,
                "cadence": cadence,
                "publish_mode": publish_mode,
                "created_at": created_at,
            }
        )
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
        if cadence_hour_utc is not UNSET:
            field_dict["cadence_hour_utc"] = cadence_hour_utc
        if cadence_dow is not UNSET:
            field_dict["cadence_dow"] = cadence_dow
        if cadence_dom is not UNSET:
            field_dict["cadence_dom"] = cadence_dom
        if next_run_at is not UNSET:
            field_dict["next_run_at"] = next_run_at
        if last_run_at is not UNSET:
            field_dict["last_run_at"] = last_run_at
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
        if schedule_offset_hours is not UNSET:
            field_dict["schedule_offset_hours"] = schedule_offset_hours
        if schedule_stagger_minutes is not UNSET:
            field_dict["schedule_stagger_minutes"] = schedule_stagger_minutes
        if blocking_providers is not UNSET:
            field_dict["blocking_providers"] = blocking_providers
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_anchor import AiAnchor  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        is_enabled = d.pop("is_enabled")

        cadence = AiRecipeCadence(d.pop("cadence"))

        publish_mode = AiRecipePublishMode(d.pop("publish_mode"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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
        anchor_policy: AiRecipeAnchorPolicy | Unset
        if isinstance(_anchor_policy, Unset):
            anchor_policy = UNSET
        else:
            anchor_policy = AiRecipeAnchorPolicy(_anchor_policy)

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

        cadence_hour_utc = d.pop("cadence_hour_utc", UNSET)

        cadence_dow = d.pop("cadence_dow", UNSET)

        cadence_dom = d.pop("cadence_dom", UNSET)

        def _parse_next_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_run_at = _parse_next_run_at(d.pop("next_run_at", UNSET))

        def _parse_last_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_run_at = _parse_last_run_at(d.pop("last_run_at", UNSET))

        _target_kind = d.pop("target_kind", UNSET)
        target_kind: AiRecipeTargetKind | Unset
        if isinstance(_target_kind, Unset):
            target_kind = UNSET
        else:
            target_kind = AiRecipeTargetKind(_target_kind)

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
        capability_policy: AiRecipeCapabilityPolicy | Unset
        if isinstance(_capability_policy, Unset):
            capability_policy = UNSET
        else:
            capability_policy = AiRecipeCapabilityPolicy(_capability_policy)

        image_provider = d.pop("image_provider", UNSET)

        image_model = d.pop("image_model", UNSET)

        featured_image = d.pop("featured_image", UNSET)

        inline_image_count = d.pop("inline_image_count", UNSET)

        _inline_placement = d.pop("inline_placement", UNSET)
        inline_placement: AiRecipeInlinePlacement | Unset
        if isinstance(_inline_placement, Unset):
            inline_placement = UNSET
        else:
            inline_placement = AiRecipeInlinePlacement(_inline_placement)

        image_style = d.pop("image_style", UNSET)

        schedule_offset_hours = d.pop("schedule_offset_hours", UNSET)

        schedule_stagger_minutes = d.pop("schedule_stagger_minutes", UNSET)

        blocking_providers = cast(list[str], d.pop("blocking_providers", UNSET))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        ai_recipe = cls(
            id=id,
            name=name,
            is_enabled=is_enabled,
            cadence=cadence,
            publish_mode=publish_mode,
            created_at=created_at,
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
            cadence_hour_utc=cadence_hour_utc,
            cadence_dow=cadence_dow,
            cadence_dom=cadence_dom,
            next_run_at=next_run_at,
            last_run_at=last_run_at,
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
            schedule_offset_hours=schedule_offset_hours,
            schedule_stagger_minutes=schedule_stagger_minutes,
            blocking_providers=blocking_providers,
            updated_at=updated_at,
        )

        ai_recipe.additional_properties = d
        return ai_recipe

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
