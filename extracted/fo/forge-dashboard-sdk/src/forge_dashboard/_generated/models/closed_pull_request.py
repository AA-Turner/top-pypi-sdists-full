from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.label import Label





T = TypeVar("T", bound="ClosedPullRequest")



@_attrs_define
class ClosedPullRequest:
    """ 
        Attributes:
            forge (Forge):
            repo (str): The repository as "owner/name".
            number (int):
            title (str): Untrusted text from the forge.
            url (str):
            author (str):
            author_avatar_url (str): Empty where the forge supplies none.
            labels (list[Label]):
            created_at (datetime.datetime):
            closed_at (datetime.datetime): When the pull request closed. For one reopened and closed again,
                its latest close.
            merged_at (datetime.datetime | None): When it merged. Null for one closed without merging.
     """

    forge: Forge
    repo: str
    number: int
    title: str
    url: str
    author: str
    author_avatar_url: str
    labels: list[Label]
    created_at: datetime.datetime
    closed_at: datetime.datetime
    merged_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.label import Label # noqa: PLC0415
        forge = self.forge.value

        repo = self.repo

        number = self.number

        title = self.title

        url = self.url

        author = self.author

        author_avatar_url = self.author_avatar_url

        labels = []
        for labels_item_data in self.labels:
            labels_item = labels_item_data.to_dict()
            labels.append(labels_item)



        created_at = self.created_at.isoformat()

        closed_at = self.closed_at.isoformat()

        merged_at: None | str
        if isinstance(self.merged_at, datetime.datetime):
            merged_at = self.merged_at.isoformat()
        else:
            merged_at = self.merged_at


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "repo": repo,
            "number": number,
            "title": title,
            "url": url,
            "author": author,
            "authorAvatarUrl": author_avatar_url,
            "labels": labels,
            "createdAt": created_at,
            "closedAt": closed_at,
            "mergedAt": merged_at,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.label import Label # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        repo = d.pop("repo")

        number = d.pop("number")

        title = d.pop("title")

        url = d.pop("url")

        author = d.pop("author")

        author_avatar_url = d.pop("authorAvatarUrl")

        labels = []
        _labels = d.pop("labels")
        for labels_item_data in (_labels):
            labels_item = Label.from_dict(labels_item_data)



            labels.append(labels_item)


        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))




        closed_at = datetime.datetime.fromisoformat(d.pop("closedAt"))




        def _parse_merged_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                merged_at_type_0 = datetime.datetime.fromisoformat(data)



                return merged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        merged_at = _parse_merged_at(d.pop("mergedAt"))


        closed_pull_request = cls(
            forge=forge,
            repo=repo,
            number=number,
            title=title,
            url=url,
            author=author,
            author_avatar_url=author_avatar_url,
            labels=labels,
            created_at=created_at,
            closed_at=closed_at,
            merged_at=merged_at,
        )


        closed_pull_request.additional_properties = d
        return closed_pull_request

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
