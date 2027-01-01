from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.git_hub_app import GitHubApp
  from ..models.git_hub_app_replacement import GitHubAppReplacement
  from ..models.git_hub_app_status_urls import GitHubAppStatusUrls





T = TypeVar("T", bound="GitHubAppStatus")



@_attrs_define
class GitHubAppStatus:
    """ 
        Attributes:
            replacement (GitHubAppReplacement | None): An unfinished replacement of the saved app, or null.
            app (GitHubApp | None): The app in effect, or null when there is none.
            can_save (bool): False when the server has no `ENCRYPTION_KEY`, so no secret can be saved.
            saved_unreadable (bool): True when an app is saved but can't be opened with this server's `ENCRYPTION_KEY`.
                `app` is then null.
            public_address (bool): Whether GitHub can be expected to reach the board's address (`RP_ORIGIN`). False for
                localhost and private addresses.
            urls (GitHubAppStatusUrls):
     """

    replacement: GitHubAppReplacement | None
    app: GitHubApp | None
    can_save: bool
    saved_unreadable: bool
    public_address: bool
    urls: GitHubAppStatusUrls
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.git_hub_app import GitHubApp # noqa: PLC0415
        from ..models.git_hub_app_replacement import GitHubAppReplacement # noqa: PLC0415
        from ..models.git_hub_app_status_urls import GitHubAppStatusUrls # noqa: PLC0415
        replacement: dict[str, Any] | None
        if isinstance(self.replacement, GitHubAppReplacement):
            replacement = self.replacement.to_dict()
        else:
            replacement = self.replacement

        app: dict[str, Any] | None
        if isinstance(self.app, GitHubApp):
            app = self.app.to_dict()
        else:
            app = self.app

        can_save = self.can_save

        saved_unreadable = self.saved_unreadable

        public_address = self.public_address

        urls = self.urls.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "replacement": replacement,
            "app": app,
            "canSave": can_save,
            "savedUnreadable": saved_unreadable,
            "publicAddress": public_address,
            "urls": urls,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.git_hub_app import GitHubApp # noqa: PLC0415
        from ..models.git_hub_app_replacement import GitHubAppReplacement # noqa: PLC0415
        from ..models.git_hub_app_status_urls import GitHubAppStatusUrls # noqa: PLC0415
        d = dict(src_dict)
        def _parse_replacement(data: object) -> GitHubAppReplacement | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                replacement_type_0 = GitHubAppReplacement.from_dict(data)



                return replacement_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(GitHubAppReplacement | None, data)

        replacement = _parse_replacement(d.pop("replacement"))


        def _parse_app(data: object) -> GitHubApp | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                app_type_0 = GitHubApp.from_dict(data)



                return app_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(GitHubApp | None, data)

        app = _parse_app(d.pop("app"))


        can_save = d.pop("canSave")

        saved_unreadable = d.pop("savedUnreadable")

        public_address = d.pop("publicAddress")

        urls = GitHubAppStatusUrls.from_dict(d.pop("urls"))




        git_hub_app_status = cls(
            replacement=replacement,
            app=app,
            can_save=can_save,
            saved_unreadable=saved_unreadable,
            public_address=public_address,
            urls=urls,
        )


        git_hub_app_status.additional_properties = d
        return git_hub_app_status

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
