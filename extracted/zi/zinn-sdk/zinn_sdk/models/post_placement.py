from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.post_placement_status import PostPlacementStatus
from ..models.post_placement_target_kind import PostPlacementTargetKind

T = TypeVar("T", bound="PostPlacement")


@_attrs_define
class PostPlacement:
    """Publish one post to one site, in one category, at one time — V1's `PostTask`. This row is the product: a PBN
    customer does not want "a post", they want this content on that site next Tuesday, forty times over, and a record
    afterwards of which ones landed.

        Attributes:
            id (UUID):
            post_id (UUID):
            post_title (str):
            site_id (UUID):
            site_domain (str):
            category (str): The WordPress category NAME. Empty means the site's default category. A name rather than a term
                id because term ids are per-site and one post goes to many.
            publish_at (datetime.datetime): When the sweep may publish it — not a promise about the second.
            status (PostPlacementStatus):
            wp_post_id (int | None): Null until the post is live. Nullable rather than `0`, because "not published yet" and
                "published as post 0" are different facts and a zero renders as a broken link.
            wp_post_url (str):
            target_kind (PostPlacementTargetKind): Which adapter published it. Empty until it publishes. A placement is no
                longer necessarily a WordPress post — `wp_post_id`/`wp_post_url` above are the WordPress projection of the three
                generic fields here and are populated only for `wordpress`.
            remote_post_id (str): What the destination calls the thing it created. A **string**, because a Ghost id is a hex
                ObjectId, a Shopify id is a GID URL and a Git target's is a commit sha — only WordPress has an integer, and
                `wp_post_id` already holds that one.
            remote_post_url (str): Where it lives. Empty when the destination does not report a URL.
            dropped_capabilities (list[list[str]]): What the destination could not carry, and why — `[["featured_image",
                "this destination has nowhere to attach a featured image"], …]`. ⛔ Empty is the normal case and means nothing
                was dropped; it never means nothing was checked, because a recipe set to refuse fails the placement rather than
                reaching this field. This is the record that stops a silent drop being silent.
            error (str): A machine code the client localises, never a sentence. One of `site_not_active`,
                `site_changed_owner`, `no_adapter`, `no_target_configured`, `no_credential`, `no_repository`,
                `missing_capability`, `wp_cli_failed`, `wp_rest_failed`, `cms_unreachable`, `cms_refused`, `unauthorised`,
                `no_post_id`, `no_remote_id`, `git_push_failed`, `body_too_large`, `target_failed`, `lookup_failed`,
                `image_too_large`, `image_needs_url`, `image_unsupported`, `image_upload_failed`, `image_encoding_failed`,
                `bad_ghost_key`, `bad_payload_login`, `no_auth_header`, `no_base_url`, `unknown_auth_scheme`, `probe_failed`,
                `blocked_address`.

                ⛔ This list is not maintained by hand: a test walks the engine's AST for every code it can raise and fails if
                one is missing here — because a code the client has no key for is rendered raw to a customer, in 58 languages,
                on the screen telling them their article did not publish.
            published_at (datetime.datetime | None):
            created_at (datetime.datetime):
    """

    id: UUID
    post_id: UUID
    post_title: str
    site_id: UUID
    site_domain: str
    category: str
    publish_at: datetime.datetime
    status: PostPlacementStatus
    wp_post_id: int | None
    wp_post_url: str
    target_kind: PostPlacementTargetKind
    remote_post_id: str
    remote_post_url: str
    dropped_capabilities: list[list[str]]
    error: str
    published_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        post_id = str(self.post_id)

        post_title = self.post_title

        site_id = str(self.site_id)

        site_domain = self.site_domain

        category = self.category

        publish_at = self.publish_at.isoformat()

        status = self.status.value

        wp_post_id: int | None
        wp_post_id = self.wp_post_id

        wp_post_url = self.wp_post_url

        target_kind = self.target_kind.value

        remote_post_id = self.remote_post_id

        remote_post_url = self.remote_post_url

        dropped_capabilities = []
        for dropped_capabilities_item_data in self.dropped_capabilities:
            dropped_capabilities_item = dropped_capabilities_item_data

            dropped_capabilities.append(dropped_capabilities_item)

        error = self.error

        published_at: None | str
        if isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "post_id": post_id,
                "post_title": post_title,
                "site_id": site_id,
                "site_domain": site_domain,
                "category": category,
                "publish_at": publish_at,
                "status": status,
                "wp_post_id": wp_post_id,
                "wp_post_url": wp_post_url,
                "target_kind": target_kind,
                "remote_post_id": remote_post_id,
                "remote_post_url": remote_post_url,
                "dropped_capabilities": dropped_capabilities,
                "error": error,
                "published_at": published_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        post_id = UUID(d.pop("post_id"))

        post_title = d.pop("post_title")

        site_id = UUID(d.pop("site_id"))

        site_domain = d.pop("site_domain")

        category = d.pop("category")

        publish_at = datetime.datetime.fromisoformat(d.pop("publish_at"))

        status = PostPlacementStatus(d.pop("status"))

        def _parse_wp_post_id(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        wp_post_id = _parse_wp_post_id(d.pop("wp_post_id"))

        wp_post_url = d.pop("wp_post_url")

        target_kind = PostPlacementTargetKind(d.pop("target_kind"))

        remote_post_id = d.pop("remote_post_id")

        remote_post_url = d.pop("remote_post_url")

        dropped_capabilities = []
        _dropped_capabilities = d.pop("dropped_capabilities")
        for dropped_capabilities_item_data in _dropped_capabilities:
            dropped_capabilities_item = cast(list[str], dropped_capabilities_item_data)

            dropped_capabilities.append(dropped_capabilities_item)

        error = d.pop("error")

        def _parse_published_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                published_at_type_0 = datetime.datetime.fromisoformat(data)

                return published_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        published_at = _parse_published_at(d.pop("published_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        post_placement = cls(
            id=id,
            post_id=post_id,
            post_title=post_title,
            site_id=site_id,
            site_domain=site_domain,
            category=category,
            publish_at=publish_at,
            status=status,
            wp_post_id=wp_post_id,
            wp_post_url=wp_post_url,
            target_kind=target_kind,
            remote_post_id=remote_post_id,
            remote_post_url=remote_post_url,
            dropped_capabilities=dropped_capabilities,
            error=error,
            published_at=published_at,
            created_at=created_at,
        )

        post_placement.additional_properties = d
        return post_placement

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
