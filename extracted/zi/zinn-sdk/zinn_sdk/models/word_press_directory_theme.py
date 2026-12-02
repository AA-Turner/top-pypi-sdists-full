from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="WordPressDirectoryTheme")


@_attrs_define
class WordPressDirectoryTheme:
    """One theme as the wordpress.org directory describes it — a thing a customer could install, not a thing installed.
    Every field is flattened and safe to print: the upstream sends `author` as an **object** on this API (and as an HTML
    anchor on the plugin one) and `description` with markup in it, neither of which a screen should receive raw.

        Attributes:
            slug (str): The directory slug — what `installSiteWordPressTheme` takes. ⛔ The **only** field from this resource
                ever sent to a box; the download URL is resolved by the site itself, so a catalogue result can never redirect an
                install. Example: astra.
            name (str):  Example: Astra.
            version (str):  Example: 4.11.13.
            author (str): Plain text. ⛔ The upstream returns this as an object here and as an HTML anchor on the plugin API
                — both shapes are real and both are flattened. Example: Brainstorm Force.
            description (str): Plain text; the upstream's markup is stripped.
            rating (float): ⛔ **0–5, normalised here.** The upstream reports 0–100. Example: 4.9.
            num_ratings (int):
            downloaded (int): Lifetime downloads. ⛔ The theme API has **no `active_installs`** — the plugin field with the
                closest name means something different, so a client reusing a plugin card here would label this "active
                installs" and be wrong by orders of magnitude.
            last_updated (str):  Example: 2026-08-04.
            requires_wp (str): Minimum WordPress version. `""` when the theme does not say.
            requires_php (str): Minimum PHP version. `""` when the theme does not say.
            homepage (str):
            screenshot_url (str): The theme's own screenshot, normalised to `https` (upstream emits it protocol-relative).
                ⚠️ A third-party URL a client renders in an `<img>`; see the operation description.
            preview_url (str): A live preview on wordpress.org, normalised to `https`. ⚠️ Third-party; see the operation
                description.
    """

    slug: str
    name: str
    version: str
    author: str
    description: str
    rating: float
    num_ratings: int
    downloaded: int
    last_updated: str
    requires_wp: str
    requires_php: str
    homepage: str
    screenshot_url: str
    preview_url: str

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        name = self.name

        version = self.version

        author = self.author

        description = self.description

        rating = self.rating

        num_ratings = self.num_ratings

        downloaded = self.downloaded

        last_updated = self.last_updated

        requires_wp = self.requires_wp

        requires_php = self.requires_php

        homepage = self.homepage

        screenshot_url = self.screenshot_url

        preview_url = self.preview_url

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "slug": slug,
                "name": name,
                "version": version,
                "author": author,
                "description": description,
                "rating": rating,
                "num_ratings": num_ratings,
                "downloaded": downloaded,
                "last_updated": last_updated,
                "requires_wp": requires_wp,
                "requires_php": requires_php,
                "homepage": homepage,
                "screenshot_url": screenshot_url,
                "preview_url": preview_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        version = d.pop("version")

        author = d.pop("author")

        description = d.pop("description")

        rating = d.pop("rating")

        num_ratings = d.pop("num_ratings")

        downloaded = d.pop("downloaded")

        last_updated = d.pop("last_updated")

        requires_wp = d.pop("requires_wp")

        requires_php = d.pop("requires_php")

        homepage = d.pop("homepage")

        screenshot_url = d.pop("screenshot_url")

        preview_url = d.pop("preview_url")

        word_press_directory_theme = cls(
            slug=slug,
            name=name,
            version=version,
            author=author,
            description=description,
            rating=rating,
            num_ratings=num_ratings,
            downloaded=downloaded,
            last_updated=last_updated,
            requires_wp=requires_wp,
            requires_php=requires_php,
            homepage=homepage,
            screenshot_url=screenshot_url,
            preview_url=preview_url,
        )

        return word_press_directory_theme
