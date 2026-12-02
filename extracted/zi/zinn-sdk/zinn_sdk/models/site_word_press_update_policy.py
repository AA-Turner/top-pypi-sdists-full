from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_word_press_update_policy_core import SiteWordPressUpdatePolicyCore
from ..models.site_word_press_update_policy_drift_item import SiteWordPressUpdatePolicyDriftItem
from ..models.site_word_press_update_policy_ring import SiteWordPressUpdatePolicyRing

if TYPE_CHECKING:
    from ..models.site_word_press_update_policy_plugin_overrides import SiteWordPressUpdatePolicyPluginOverrides
    from ..models.site_word_press_update_policy_theme_overrides import SiteWordPressUpdatePolicyThemeOverrides


T = TypeVar("T", bound="SiteWordPressUpdatePolicy")


@_attrs_define
class SiteWordPressUpdatePolicy:
    """A site's auto-update **policy**, what the site is **observed** to be doing, and the **drift** between them. ⛔ Three
    separate things; a client must not merge them.

        Attributes:
            core (SiteWordPressUpdatePolicyCore): The stored policy for WordPress core updates. Example: minor.
            plugins (bool): The stored policy — whether every plugin should auto-update.
            themes (bool): The stored policy — whether every theme should auto-update.
            ring (SiteWordPressUpdatePolicyRing): The staged-rollout ring this site belongs to. Example: general.
            applied_at (str): When the policy last reached the site, ISO-8601, or `""` if it never has. ⛔ A timestamp and
                not a flag: "when did this last reach the site" is the question an operator asks, and a boolean cannot answer
                it. Example: 2026-08-17T19:00:00+00:00.
            apply_error (str): Why the last apply failed, or `""`. Kept beside `applied_at` rather than replacing it, so a
                failed re-apply does not erase that an earlier one worked.
            observed_read (bool): Whether the site itself was read. ⛔ An empty `drift` is only meaningful while this is
                `true`.
            observed_core (str): What `WP_AUTO_UPDATE_CORE` is set to on the site — `off`, `minor`, `all`, or `""` meaning
                **the constant is not defined at all**, so WordPress applies its own default. ⛔ `""` is not `off`. Example:
                minor.
            plugins_off (list[str]): The plugins on this site that are NOT auto-updating.
            themes_off (list[str]): The themes on this site that are NOT auto-updating.
            drift (list[SiteWordPressUpdatePolicyDriftItem]): Which of `core`, `plugins`, `themes` the site disagrees with
                the policy about.
            plugins_on (list[str]): The plugins on this site that ARE auto-updating; with `plugins_off`, every plugin that
                can.
            themes_on (list[str]): The themes on this site that ARE auto-updating.
            plugin_overrides (SiteWordPressUpdatePolicyPluginOverrides): Per-plugin exceptions to the `plugins` switch,
                `{folder name: true|false}`. A plugin not named here follows the switch. ⛔ A re-apply of the site-wide policy
                keeps them. Example: {'woocommerce': False}.
            theme_overrides (SiteWordPressUpdatePolicyThemeOverrides): Per-theme exceptions to the `themes` switch, `{folder
                name: true|false}`. Example: {}.
            plugins_drifted (list[str]): The plugins whose observed auto-update is not what they should be (their exception
                when they have one, else the `plugins` switch), in both directions.
            themes_drifted (list[str]): The themes whose observed auto-update is not what they should be.
    """

    core: SiteWordPressUpdatePolicyCore
    plugins: bool
    themes: bool
    ring: SiteWordPressUpdatePolicyRing
    applied_at: str
    apply_error: str
    observed_read: bool
    observed_core: str
    plugins_off: list[str]
    themes_off: list[str]
    drift: list[SiteWordPressUpdatePolicyDriftItem]
    plugins_on: list[str]
    themes_on: list[str]
    plugin_overrides: SiteWordPressUpdatePolicyPluginOverrides
    theme_overrides: SiteWordPressUpdatePolicyThemeOverrides
    plugins_drifted: list[str]
    themes_drifted: list[str]

    def to_dict(self) -> dict[str, Any]:
        core = self.core.value

        plugins = self.plugins

        themes = self.themes

        ring = self.ring.value

        applied_at = self.applied_at

        apply_error = self.apply_error

        observed_read = self.observed_read

        observed_core = self.observed_core

        plugins_off = self.plugins_off

        themes_off = self.themes_off

        drift = []
        for drift_item_data in self.drift:
            drift_item = drift_item_data.value
            drift.append(drift_item)

        plugins_on = self.plugins_on

        themes_on = self.themes_on

        plugin_overrides = self.plugin_overrides.to_dict()

        theme_overrides = self.theme_overrides.to_dict()

        plugins_drifted = self.plugins_drifted

        themes_drifted = self.themes_drifted

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "core": core,
                "plugins": plugins,
                "themes": themes,
                "ring": ring,
                "applied_at": applied_at,
                "apply_error": apply_error,
                "observed_read": observed_read,
                "observed_core": observed_core,
                "plugins_off": plugins_off,
                "themes_off": themes_off,
                "drift": drift,
                "plugins_on": plugins_on,
                "themes_on": themes_on,
                "plugin_overrides": plugin_overrides,
                "theme_overrides": theme_overrides,
                "plugins_drifted": plugins_drifted,
                "themes_drifted": themes_drifted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_update_policy_plugin_overrides import SiteWordPressUpdatePolicyPluginOverrides  # noqa: PLC0415
        from ..models.site_word_press_update_policy_theme_overrides import SiteWordPressUpdatePolicyThemeOverrides  # noqa: PLC0415

        d = dict(src_dict)
        core = SiteWordPressUpdatePolicyCore(d.pop("core"))

        plugins = d.pop("plugins")

        themes = d.pop("themes")

        ring = SiteWordPressUpdatePolicyRing(d.pop("ring"))

        applied_at = d.pop("applied_at")

        apply_error = d.pop("apply_error")

        observed_read = d.pop("observed_read")

        observed_core = d.pop("observed_core")

        plugins_off = cast(list[str], d.pop("plugins_off"))

        themes_off = cast(list[str], d.pop("themes_off"))

        drift = []
        _drift = d.pop("drift")
        for drift_item_data in _drift:
            drift_item = SiteWordPressUpdatePolicyDriftItem(drift_item_data)

            drift.append(drift_item)

        plugins_on = cast(list[str], d.pop("plugins_on"))

        themes_on = cast(list[str], d.pop("themes_on"))

        plugin_overrides = SiteWordPressUpdatePolicyPluginOverrides.from_dict(d.pop("plugin_overrides"))

        theme_overrides = SiteWordPressUpdatePolicyThemeOverrides.from_dict(d.pop("theme_overrides"))

        plugins_drifted = cast(list[str], d.pop("plugins_drifted"))

        themes_drifted = cast(list[str], d.pop("themes_drifted"))

        site_word_press_update_policy = cls(
            core=core,
            plugins=plugins,
            themes=themes,
            ring=ring,
            applied_at=applied_at,
            apply_error=apply_error,
            observed_read=observed_read,
            observed_core=observed_core,
            plugins_off=plugins_off,
            themes_off=themes_off,
            drift=drift,
            plugins_on=plugins_on,
            themes_on=themes_on,
            plugin_overrides=plugin_overrides,
            theme_overrides=theme_overrides,
            plugins_drifted=plugins_drifted,
            themes_drifted=themes_drifted,
        )

        return site_word_press_update_policy
