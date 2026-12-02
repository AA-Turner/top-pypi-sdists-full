from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="InstallSiteWordPressThemeJsonBody")


@_attrs_define
class InstallSiteWordPressThemeJsonBody:
    """
    Attributes:
        slug (str | Unset): A wordpress.org directory slug. Lower-case, digits and hyphens — the directory's own
            alphabet, enforced here so a path separator or a URL can never reach the box as a "slug". Example: astra.
        zip_ (str | Unset): A base64-encoded theme zip, for small files only: the whole JSON body is capped at 32 MB, so
            this carries at most ~24 MB decoded and a larger body is refused `413`. Send anything bigger as `multipart/form-
            data`.
        activate (bool | Unset): Make this the site's active theme after installing. Defaults to `false` — see the
            asymmetry with the plugin path above. Default: False.
    """

    slug: str | Unset = UNSET
    zip_: str | Unset = UNSET
    activate: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        zip_ = self.zip_

        activate = self.activate

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if slug is not UNSET:
            field_dict["slug"] = slug
        if zip_ is not UNSET:
            field_dict["zip"] = zip_
        if activate is not UNSET:
            field_dict["activate"] = activate

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug", UNSET)

        zip_ = d.pop("zip", UNSET)

        activate = d.pop("activate", UNSET)

        install_site_word_press_theme_json_body = cls(
            slug=slug,
            zip_=zip_,
            activate=activate,
        )

        return install_site_word_press_theme_json_body
