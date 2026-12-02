from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.pbs_library_item_kind import PbsLibraryItemKind

if TYPE_CHECKING:
    from ..models.pbs_library_account import PbsLibraryAccount


T = TypeVar("T", bound="PbsLibraryItemCreated")


@_attrs_define
class PbsLibraryItemCreated:
    """
    Attributes:
        id (UUID):
        kind (PbsLibraryItemKind):
        title (str):
        tags (list[str]):
        team_id (None | UUID):
        content_bytes (int):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        account (PbsLibraryAccount):
    """

    id: UUID
    kind: PbsLibraryItemKind
    title: str
    tags: list[str]
    team_id: None | UUID
    content_bytes: int
    created_at: datetime.datetime
    updated_at: datetime.datetime
    account: PbsLibraryAccount
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        title = self.title

        tags = self.tags

        team_id: None | str
        if isinstance(self.team_id, UUID):
            team_id = str(self.team_id)
        else:
            team_id = self.team_id

        content_bytes = self.content_bytes

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        account = self.account.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "title": title,
                "tags": tags,
                "team_id": team_id,
                "content_bytes": content_bytes,
                "created_at": created_at,
                "updated_at": updated_at,
                "account": account,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbs_library_account import PbsLibraryAccount  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = PbsLibraryItemKind(d.pop("kind"))

        title = d.pop("title")

        tags = cast(list[str], d.pop("tags"))

        def _parse_team_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                team_id_type_0 = UUID(data)

                return team_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        team_id = _parse_team_id(d.pop("team_id"))

        content_bytes = d.pop("content_bytes")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        account = PbsLibraryAccount.from_dict(d.pop("account"))

        pbs_library_item_created = cls(
            id=id,
            kind=kind,
            title=title,
            tags=tags,
            team_id=team_id,
            content_bytes=content_bytes,
            created_at=created_at,
            updated_at=updated_at,
            account=account,
        )

        pbs_library_item_created.additional_properties = d
        return pbs_library_item_created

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
