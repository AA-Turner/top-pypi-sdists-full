from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_word_press_staging_publish_request_mode import SiteWordPressStagingPublishRequestMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteWordPressStagingPublishRequest")


@_attrs_define
class SiteWordPressStagingPublishRequest:
    """How much of the staging copy to publish over the live site.

    ⛔ Scope only. There is no field here that selects a direction, and none may be added — see
    `publishSiteWordPressStaging` for why each direction has its own path.

        Attributes:
            mode (SiteWordPressStagingPublishRequestMode | Unset): `files` copies the document root and leaves the live
                database alone; `db` copies the database and search-replaces the staging URL back to the live one, leaving the
                live files alone; `both` is the whole copy.

                ⛔ **Omitting it means `both`**, so a client written before this field existed keeps its exact previous
                behaviour. The default is deliberately the whole copy: a publish that quietly did half the job looks identical
                to one that worked.

                ⚠️ The partial scopes can leave a site inconsistent — new files against an old schema, or a new schema against
                old files — which is a real risk on a plugin or theme change and is worth warning a customer about. It is their
                call to make, not the platform's to refuse. Check `publish_modes` before offering it. Default:
                SiteWordPressStagingPublishRequestMode.BOTH.
    """

    mode: SiteWordPressStagingPublishRequestMode | Unset = SiteWordPressStagingPublishRequestMode.BOTH

    def to_dict(self) -> dict[str, Any]:
        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if mode is not UNSET:
            field_dict["mode"] = mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _mode = d.pop("mode", UNSET)
        mode: SiteWordPressStagingPublishRequestMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = SiteWordPressStagingPublishRequestMode(_mode)

        site_word_press_staging_publish_request = cls(
            mode=mode,
        )

        return site_word_press_staging_publish_request
