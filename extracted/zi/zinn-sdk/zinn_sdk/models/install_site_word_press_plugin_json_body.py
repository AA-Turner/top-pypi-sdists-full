from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="InstallSiteWordPressPluginJsonBody")


@_attrs_define
class InstallSiteWordPressPluginJsonBody:
    """
    Attributes:
        slug (str | Unset): A wordpress.org directory slug. Lower-case, digits and hyphens — the directory's own
            alphabet, enforced here so a path separator or a URL can never reach the box as a "slug". Example: wordfence.
        zip_ (str | Unset): A base64-encoded plugin zip, for small files only. The whole JSON body is capped at 32 MB,
            so base64 carries at most ~24 MB decoded — this field used to be the only door, which is why a 35 MB plugin
            could not be uploaded at all (D28102). A larger body is refused `413` with a sentence naming the multipart door.
        activate (bool | Unset): Activate after installing. `false` puts the files in place and leaves the plugin
            switched off — what a staged rollout of something risky wants. Deliberately not the default: "installed but
            dormant" is the surprising outcome, so it has to be asked for. Default: True.
    """

    slug: str | Unset = UNSET
    zip_: str | Unset = UNSET
    activate: bool | Unset = True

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

        install_site_word_press_plugin_json_body = cls(
            slug=slug,
            zip_=zip_,
            activate=activate,
        )

        return install_site_word_press_plugin_json_body
