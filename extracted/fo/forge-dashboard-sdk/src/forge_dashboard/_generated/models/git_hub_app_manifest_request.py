from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.sign_in_return_to import SignInReturnTo
from ..types import UNSET, Unset






T = TypeVar("T", bound="GitHubAppManifestRequest")



@_attrs_define
class GitHubAppManifestRequest:
    """ 
        Attributes:
            webhook (bool): Whether the app's webhook is active, for instant updates. Ignored (inactive) when the board's
                address is not public.
            owner (str | Unset): The organization to create the app under. Left out or empty, it is the signed-in GitHub
                account's own.
            return_to (SignInReturnTo | Unset): The page a sign-in comes back to: `setup` is the first-login page
                (`/setup`), `settings` is Settings, Connections
                (`/settings.html#connections`), `account` is the Account page
                (`/account.html`). Creating a GitHub App is Settings' job, so there
                `account` ends as `settings` does. Omitted means `setup`. A name from this
                list, never an address; any other value is refused with 400.
     """

    webhook: bool
    owner: str | Unset = UNSET
    return_to: SignInReturnTo | Unset = UNSET





    def to_dict(self) -> dict[str, Any]:
        webhook = self.webhook

        owner = self.owner

        return_to: str | Unset = UNSET
        if not isinstance(self.return_to, Unset):
            return_to = self.return_to.value



        field_dict: dict[str, Any] = {}

        field_dict.update({
            "webhook": webhook,
        })
        if owner is not UNSET:
            field_dict["owner"] = owner
        if return_to is not UNSET:
            field_dict["returnTo"] = return_to

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        webhook = d.pop("webhook")

        owner = d.pop("owner", UNSET)

        _return_to = d.pop("returnTo", UNSET)
        return_to: SignInReturnTo | Unset
        if isinstance(_return_to,  Unset):
            return_to = UNSET
        else:
            return_to = SignInReturnTo(_return_to)




        git_hub_app_manifest_request = cls(
            webhook=webhook,
            owner=owner,
            return_to=return_to,
        )

        return git_hub_app_manifest_request

