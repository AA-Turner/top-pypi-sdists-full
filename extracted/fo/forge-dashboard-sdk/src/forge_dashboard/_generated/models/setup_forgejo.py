from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.setup_forgejo_choices import SetupForgejoChoices





T = TypeVar("T", bound="SetupForgejo")



@_attrs_define
class SetupForgejo:
    """ 
        Attributes:
            redirect_uri (str): What the owner enters as the Redirect URI of the app they create on their Forgejo.
            scopes (list[str]): The permissions the next sign-in asks for, as Forgejo names them.
                `read:notification` is among them only once it was granted.
            instance_url (str): The saved instance address, or empty. It is kept after a
                disconnect, to fill in the sign-in form, so it says nothing about
                whether an account is linked. `linked` does.
            client_id (str): The saved Client ID of the app the owner registered on their
                Forgejo, or empty when none is saved. Kept after a disconnect.
            linked (bool):
            account (str):
            repository_count (int): Repositories the board sees on Forgejo as of its last refresh.
            reachable (bool): Whether the last refresh reached the instance. True while there has been none.
            choices (None | SetupForgejoChoices): Null when no Forgejo per-repository choices are stored. Otherwise
                some are, whether or not an account is linked.
            registered (bool | Unset): True for the browser holding the setup of a board that already
                has a Forgejo OAuth app saved, as after a reset. Absent otherwise.
     """

    redirect_uri: str
    scopes: list[str]
    instance_url: str
    client_id: str
    linked: bool
    account: str
    repository_count: int
    reachable: bool
    choices: None | SetupForgejoChoices
    registered: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.setup_forgejo_choices import SetupForgejoChoices # noqa: PLC0415
        redirect_uri = self.redirect_uri

        scopes = self.scopes



        instance_url = self.instance_url

        client_id = self.client_id

        linked = self.linked

        account = self.account

        repository_count = self.repository_count

        reachable = self.reachable

        choices: dict[str, Any] | None
        if isinstance(self.choices, SetupForgejoChoices):
            choices = self.choices.to_dict()
        else:
            choices = self.choices

        registered = self.registered


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "redirectUri": redirect_uri,
            "scopes": scopes,
            "instanceUrl": instance_url,
            "clientId": client_id,
            "linked": linked,
            "account": account,
            "repositoryCount": repository_count,
            "reachable": reachable,
            "choices": choices,
        })
        if registered is not UNSET:
            field_dict["registered"] = registered

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.setup_forgejo_choices import SetupForgejoChoices # noqa: PLC0415
        d = dict(src_dict)
        redirect_uri = d.pop("redirectUri")

        scopes = cast(list[str], d.pop("scopes"))


        instance_url = d.pop("instanceUrl")

        client_id = d.pop("clientId")

        linked = d.pop("linked")

        account = d.pop("account")

        repository_count = d.pop("repositoryCount")

        reachable = d.pop("reachable")

        def _parse_choices(data: object) -> None | SetupForgejoChoices:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                choices_type_0 = SetupForgejoChoices.from_dict(data)



                return choices_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SetupForgejoChoices, data)

        choices = _parse_choices(d.pop("choices"))


        registered = d.pop("registered", UNSET)

        setup_forgejo = cls(
            redirect_uri=redirect_uri,
            scopes=scopes,
            instance_url=instance_url,
            client_id=client_id,
            linked=linked,
            account=account,
            repository_count=repository_count,
            reachable=reachable,
            choices=choices,
            registered=registered,
        )


        setup_forgejo.additional_properties = d
        return setup_forgejo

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
