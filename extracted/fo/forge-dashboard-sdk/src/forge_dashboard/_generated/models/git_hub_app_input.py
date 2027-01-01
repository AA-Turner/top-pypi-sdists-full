from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset






T = TypeVar("T", bound="GitHubAppInput")



@_attrs_define
class GitHubAppInput:
    """ 
        Attributes:
            client_id (str): The Client ID, which is not the App ID.
            private_key (str): The `.pem` file's text.
            webhook (bool | Unset): Whether to point the app's webhook at this board
                (`PATCH /app/hook/config`) with the board's own webhook secret.
                Left out, it is true when `appId` is left out too, and false when
                `appId` is sent. False changes nothing on GitHub. With a board
                address GitHub can't reach (`publicAddress` false) nothing is
                sent and the app reports `webhook: not_set`. The app's "Active"
                switch is not part of that API: the person ticks it on GitHub.
            app_id (int | Unset): The numeric App ID from the app's settings page. Left out, it is
                read from GitHub.
            client_secret (str | Unset): Left out, the secret saved for the same app is kept. An empty
                string is refused.
     """

    client_id: str
    private_key: str
    webhook: bool | Unset = UNSET
    app_id: int | Unset = UNSET
    client_secret: str | Unset = UNSET





    def to_dict(self) -> dict[str, Any]:
        client_id = self.client_id

        private_key = self.private_key

        webhook = self.webhook

        app_id = self.app_id

        client_secret = self.client_secret


        field_dict: dict[str, Any] = {}

        field_dict.update({
            "clientId": client_id,
            "privateKey": private_key,
        })
        if webhook is not UNSET:
            field_dict["webhook"] = webhook
        if app_id is not UNSET:
            field_dict["appId"] = app_id
        if client_secret is not UNSET:
            field_dict["clientSecret"] = client_secret

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        client_id = d.pop("clientId")

        private_key = d.pop("privateKey")

        webhook = d.pop("webhook", UNSET)

        app_id = d.pop("appId", UNSET)

        client_secret = d.pop("clientSecret", UNSET)

        git_hub_app_input = cls(
            client_id=client_id,
            private_key=private_key,
            webhook=webhook,
            app_id=app_id,
            client_secret=client_secret,
        )

        return git_hub_app_input

