from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Workspace")


@_attrs_define
class Workspace:
    """The session's workspace. Live (`@live`): each change of its own fields
    made through this API is published to its members (its members' count
    changes with no version of its own).

        Attributes:
            id (str): A workspace's ID: Clerk's organization ID.
            name (str):
            slug (str): Its subdomain: unique across regions, never changed.
            members_count (int):
            audit_reads (bool): Whether its members' allowed reads are audited too; writes and refusals
                always are.
            version (int): When Clerk last changed it, in milliseconds since the epoch: it grows at
                each change, so that a client hearing of changes (live updates) ignores
                one older than what it read. Never an `ETag`: the last write wins
                (docs/adr/0001).
            region (str | Unset): The AWS region a workspace's data lives in, for good.
            image_url (str | Unset): Its picture, when one was set.
    """

    id: str
    name: str
    slug: str
    members_count: int
    audit_reads: bool
    version: int
    region: str | Unset = UNSET
    image_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        slug = self.slug

        members_count = self.members_count

        audit_reads = self.audit_reads

        version = self.version

        region = self.region

        image_url = self.image_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "slug": slug,
                "membersCount": members_count,
                "auditReads": audit_reads,
                "version": version,
            }
        )
        if region is not UNSET:
            field_dict["region"] = region
        if image_url is not UNSET:
            field_dict["imageUrl"] = image_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        slug = d.pop("slug")

        members_count = d.pop("membersCount")

        audit_reads = d.pop("auditReads")

        version = d.pop("version")

        region = d.pop("region", UNSET)

        image_url = d.pop("imageUrl", UNSET)

        workspace = cls(
            id=id,
            name=name,
            slug=slug,
            members_count=members_count,
            audit_reads=audit_reads,
            version=version,
            region=region,
            image_url=image_url,
        )

        workspace.additional_properties = d
        return workspace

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
