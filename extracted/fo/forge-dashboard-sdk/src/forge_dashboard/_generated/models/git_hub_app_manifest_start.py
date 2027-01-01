from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.git_hub_app_manifest_start_manifest import GitHubAppManifestStartManifest





T = TypeVar("T", bound="GitHubAppManifestStart")



@_attrs_define
class GitHubAppManifestStart:
    """ 
        Attributes:
            post_url (str): GitHub's page to post the manifest to, with the `state` in its query. Always
                `https://github.com/`.
            manifest (GitHubAppManifestStartManifest): GitHub's app manifest. Post it as a JSON string in a form field
                called `manifest`.
            expires_at (datetime.datetime): When the state stops being accepted (one hour).
     """

    post_url: str
    manifest: GitHubAppManifestStartManifest
    expires_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.git_hub_app_manifest_start_manifest import GitHubAppManifestStartManifest # noqa: PLC0415
        post_url = self.post_url

        manifest = self.manifest.to_dict()

        expires_at = self.expires_at.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "postUrl": post_url,
            "manifest": manifest,
            "expiresAt": expires_at,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.git_hub_app_manifest_start_manifest import GitHubAppManifestStartManifest # noqa: PLC0415
        d = dict(src_dict)
        post_url = d.pop("postUrl")

        manifest = GitHubAppManifestStartManifest.from_dict(d.pop("manifest"))




        expires_at = datetime.datetime.fromisoformat(d.pop("expiresAt"))




        git_hub_app_manifest_start = cls(
            post_url=post_url,
            manifest=manifest,
            expires_at=expires_at,
        )


        git_hub_app_manifest_start.additional_properties = d
        return git_hub_app_manifest_start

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
