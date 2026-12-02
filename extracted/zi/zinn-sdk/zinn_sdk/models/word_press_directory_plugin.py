from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.word_press_directory_plugin_sections import WordPressDirectoryPluginSections


T = TypeVar("T", bound="WordPressDirectoryPlugin")


@_attrs_define
class WordPressDirectoryPlugin:
    """One plugin as the wordpress.org directory describes it — a thing a customer could install, not a thing installed.
    Every field is already flattened and safe to print: the upstream sends `author` as an HTML anchor and `icons` as a
    size→URL map, neither of which a screen should receive raw.

        Attributes:
            slug (str): The directory slug — what `installSiteWordPressPlugin` takes. ⛔ The **only** field from this
                resource that is ever sent to a box; the download URL is resolved by the site itself, so a catalogue result can
                never redirect an install. Example: wordfence.
            name (str):  Example: Wordfence Security.
            version (str):  Example: 8.1.0.
            author (str): Plain text. The upstream's surrounding anchor markup is stripped. Example: Defiant.
            short_description (str):
            rating (float): ⛔ **0–5, normalised here.** The upstream reports 0–100; a client rendering that as stars without
                dividing shows every plugin as full marks. Example: 4.6.
            num_ratings (int):
            active_installs (int): The directory's own estimate, and it means "at least this many" — it is bucketed
                upstream, so 4,000,000 and 4,900,000 both arrive as 4000000.
            last_updated (str):  Example: 2026-07-30 4:12pm GMT.
            requires_wp (str): Minimum WordPress version. `""` when the plugin does not say.
            requires_php (str): Minimum PHP version. `""` when the plugin does not say.
            tested_up_to (str): The newest WordPress the author has tested against.
            homepage (str):
            icon_url (str): The plugin's icon, best available size. `""` when it has none — ⛔ NOT the directory's grey
                placeholder, which would give every icon-less plugin the same picture: present, wrong, and hard to notice.
            sections (WordPressDirectoryPluginSections | Unset): Long-form copy (description, installation, changelog, FAQ),
                plain text. Present only on `getWordPressDirectoryPlugin`; the search omits it because it is tens of kilobytes
                per plugin and no list view renders it.
    """

    slug: str
    name: str
    version: str
    author: str
    short_description: str
    rating: float
    num_ratings: int
    active_installs: int
    last_updated: str
    requires_wp: str
    requires_php: str
    tested_up_to: str
    homepage: str
    icon_url: str
    sections: WordPressDirectoryPluginSections | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        name = self.name

        version = self.version

        author = self.author

        short_description = self.short_description

        rating = self.rating

        num_ratings = self.num_ratings

        active_installs = self.active_installs

        last_updated = self.last_updated

        requires_wp = self.requires_wp

        requires_php = self.requires_php

        tested_up_to = self.tested_up_to

        homepage = self.homepage

        icon_url = self.icon_url

        sections: dict[str, Any] | Unset = UNSET
        if not isinstance(self.sections, Unset):
            sections = self.sections.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "slug": slug,
                "name": name,
                "version": version,
                "author": author,
                "short_description": short_description,
                "rating": rating,
                "num_ratings": num_ratings,
                "active_installs": active_installs,
                "last_updated": last_updated,
                "requires_wp": requires_wp,
                "requires_php": requires_php,
                "tested_up_to": tested_up_to,
                "homepage": homepage,
                "icon_url": icon_url,
            }
        )
        if sections is not UNSET:
            field_dict["sections"] = sections

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_directory_plugin_sections import WordPressDirectoryPluginSections  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        version = d.pop("version")

        author = d.pop("author")

        short_description = d.pop("short_description")

        rating = d.pop("rating")

        num_ratings = d.pop("num_ratings")

        active_installs = d.pop("active_installs")

        last_updated = d.pop("last_updated")

        requires_wp = d.pop("requires_wp")

        requires_php = d.pop("requires_php")

        tested_up_to = d.pop("tested_up_to")

        homepage = d.pop("homepage")

        icon_url = d.pop("icon_url")

        _sections = d.pop("sections", UNSET)
        sections: WordPressDirectoryPluginSections | Unset
        if isinstance(_sections, Unset):
            sections = UNSET
        else:
            sections = WordPressDirectoryPluginSections.from_dict(_sections)

        word_press_directory_plugin = cls(
            slug=slug,
            name=name,
            version=version,
            author=author,
            short_description=short_description,
            rating=rating,
            num_ratings=num_ratings,
            active_installs=active_installs,
            last_updated=last_updated,
            requires_wp=requires_wp,
            requires_php=requires_php,
            tested_up_to=tested_up_to,
            homepage=homepage,
            icon_url=icon_url,
            sections=sections,
        )

        return word_press_directory_plugin
