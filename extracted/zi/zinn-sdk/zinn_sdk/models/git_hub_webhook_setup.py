from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.git_hub_webhook_state import GitHubWebhookState
from ..types import UNSET, Unset

T = TypeVar("T", bound="GitHubWebhookSetup")


@_attrs_define
class GitHubWebhookSetup:
    """
    Attributes:
        state (GitHubWebhookState): Whether GitHub pushes changes at us, and if not, whose move it is. **Three outcomes
            and not a boolean.** `automatic` — we created the organisation webhook. `manual` — GitHub would not let us
            (creating one needs `admin:org_hook`, which most customers do not grant), so the customer creates it and `GET
            .../webhook` hands them the URL and the secret; this is the commonest outcome and is an instruction, not an
            error. `failed` — we tried and GitHub answered something unexpected; the reason is on `last_error`. `pending` —
            nothing has tried yet. The reconciliation sweep covers a connection in **every** state, so this decides how fast
            a change appears and never whether it appears.
        url (str): The payload URL to paste into GitHub.
        events (list[str]): The events the hook must subscribe to. `projects_v2_item` alone is not enough: renaming or
            closing the project emits `projects_v2`, and a board whose title is stale until the next sweep looks broken
            immediately.
        secret (str | Unset): The signing secret, returned **only** for a connection the customer must configure
            themselves. Empty for an App connection, which is signed with the platform app's own secret and needs nothing
            from the customer.
        content_type (str | Unset): Always `json`. GitHub's default is `form`, which this endpoint cannot read.
    """

    state: GitHubWebhookState
    url: str
    events: list[str]
    secret: str | Unset = UNSET
    content_type: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        url = self.url

        events = self.events

        secret = self.secret

        content_type = self.content_type

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "url": url,
                "events": events,
            }
        )
        if secret is not UNSET:
            field_dict["secret"] = secret
        if content_type is not UNSET:
            field_dict["content_type"] = content_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = GitHubWebhookState(d.pop("state"))

        url = d.pop("url")

        events = cast(list[str], d.pop("events"))

        secret = d.pop("secret", UNSET)

        content_type = d.pop("content_type", UNSET)

        git_hub_webhook_setup = cls(
            state=state,
            url=url,
            events=events,
            secret=secret,
            content_type=content_type,
        )

        git_hub_webhook_setup.additional_properties = d
        return git_hub_webhook_setup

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
