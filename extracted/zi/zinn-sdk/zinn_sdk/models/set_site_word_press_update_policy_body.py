from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.set_site_word_press_update_policy_body_core import SetSiteWordPressUpdatePolicyBodyCore
from ..models.set_site_word_press_update_policy_body_ring import SetSiteWordPressUpdatePolicyBodyRing

T = TypeVar("T", bound="SetSiteWordPressUpdatePolicyBody")


@_attrs_define
class SetSiteWordPressUpdatePolicyBody:
    """
    Attributes:
        core (SetSiteWordPressUpdatePolicyBodyCore): `minor` is WordPress's own default (security and maintenance
            releases); `all` includes major upgrades unattended; `off` disables core auto-updates. Example: minor.
        plugins (bool): Whether every plugin should auto-update. Example: False.
        themes (bool): Whether every theme should auto-update. Example: False.
        ring (SetSiteWordPressUpdatePolicyBodyRing): The staged-rollout ring this site belongs to. Example: general.
    """

    core: SetSiteWordPressUpdatePolicyBodyCore
    plugins: bool
    themes: bool
    ring: SetSiteWordPressUpdatePolicyBodyRing

    def to_dict(self) -> dict[str, Any]:
        core = self.core.value

        plugins = self.plugins

        themes = self.themes

        ring = self.ring.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "core": core,
                "plugins": plugins,
                "themes": themes,
                "ring": ring,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        core = SetSiteWordPressUpdatePolicyBodyCore(d.pop("core"))

        plugins = d.pop("plugins")

        themes = d.pop("themes")

        ring = SetSiteWordPressUpdatePolicyBodyRing(d.pop("ring"))

        set_site_word_press_update_policy_body = cls(
            core=core,
            plugins=plugins,
            themes=themes,
            ring=ring,
        )

        return set_site_word_press_update_policy_body
