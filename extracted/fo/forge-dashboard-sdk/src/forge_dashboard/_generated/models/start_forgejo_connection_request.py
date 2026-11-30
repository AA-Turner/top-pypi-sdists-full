from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.sign_in_return_to import SignInReturnTo
from ..types import UNSET, Unset






T = TypeVar("T", bound="StartForgejoConnectionRequest")



@_attrs_define
class StartForgejoConnectionRequest:
    """ 
        Attributes:
            instance_url (str):  Example: https://git.example.com.
            return_to (SignInReturnTo | Unset): The page a sign-in comes back to: `setup` is the first-login page
                (`/setup`), `settings` is Settings, Connections
                (`/settings.html#connections`). Omitted means `setup`. A name from this
                list, never an address; any other value is refused with 400.
            client_id (str | Unset): The Client ID of a public OAuth client (Confidential client unticked,
                PKCE, no secret) the owner created on their own Forgejo. Required
                when the server has no Forgejo OAuth client configured, except
                when signing in again to the connected instance, which reuses the
                stored one. The id is public, and is kept so refreshes can name it.
     """

    instance_url: str
    return_to: SignInReturnTo | Unset = UNSET
    client_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        instance_url = self.instance_url

        return_to: str | Unset = UNSET
        if not isinstance(self.return_to, Unset):
            return_to = self.return_to.value


        client_id = self.client_id


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "instanceUrl": instance_url,
        })
        if return_to is not UNSET:
            field_dict["returnTo"] = return_to
        if client_id is not UNSET:
            field_dict["clientId"] = client_id

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        instance_url = d.pop("instanceUrl")

        _return_to = d.pop("returnTo", UNSET)
        return_to: SignInReturnTo | Unset
        if isinstance(_return_to,  Unset):
            return_to = UNSET
        else:
            return_to = SignInReturnTo(_return_to)




        client_id = d.pop("clientId", UNSET)

        start_forgejo_connection_request = cls(
            instance_url=instance_url,
            return_to=return_to,
            client_id=client_id,
        )


        start_forgejo_connection_request.additional_properties = d
        return start_forgejo_connection_request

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
