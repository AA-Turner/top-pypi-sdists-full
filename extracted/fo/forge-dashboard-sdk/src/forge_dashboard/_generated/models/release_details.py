from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.details_body import DetailsBody
  from ..models.details_stale import DetailsStale
  from ..models.person import Person





T = TypeVar("T", bound="ReleaseDetails")



@_attrs_define
class ReleaseDetails:
    """ What the release dialog shows for a published release or pre-release.

        Attributes:
            tag (str):
            name (str): The release's title. Empty when the forge has none, and then the tag is the title.
            url (str): The release's page on the forge.
            published_at (str): When it was published, RFC 3339. Always set, since a release with no publish date is a 404
                instead.
            prerelease (bool): True for a pre-release, so a client can label it as one.
            author (None | Person): Who published it. Null when the forge names nobody, for example a deleted account.
            notes (DetailsBody): A pull request's description, or the release notes of a release pull request.
            read_at (datetime.datetime | Unset): When the forge was last read for this content. On a `stale` answer
                this is the earlier read being shown, not now.
            stale (DetailsStale | Unset): Set on a details answer when the forge couldn't be read just now and
                the content is the last read, kept from before. The same for every
                forge. A client shows the content with a "may be out of date" notice
                built from this, and drops the notice when a later read succeeds.
     """

    tag: str
    name: str
    url: str
    published_at: str
    prerelease: bool
    author: None | Person
    notes: DetailsBody
    read_at: datetime.datetime | Unset = UNSET
    stale: DetailsStale | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.details_body import DetailsBody # noqa: PLC0415
        from ..models.details_stale import DetailsStale # noqa: PLC0415
        from ..models.person import Person # noqa: PLC0415
        tag = self.tag

        name = self.name

        url = self.url

        published_at = self.published_at

        prerelease = self.prerelease

        author: dict[str, Any] | None
        if isinstance(self.author, Person):
            author = self.author.to_dict()
        else:
            author = self.author

        notes = self.notes.to_dict()

        read_at: str | Unset = UNSET
        if not isinstance(self.read_at, Unset):
            read_at = self.read_at.isoformat()

        stale: dict[str, Any] | Unset = UNSET
        if not isinstance(self.stale, Unset):
            stale = self.stale.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "tag": tag,
            "name": name,
            "url": url,
            "publishedAt": published_at,
            "prerelease": prerelease,
            "author": author,
            "notes": notes,
        })
        if read_at is not UNSET:
            field_dict["readAt"] = read_at
        if stale is not UNSET:
            field_dict["stale"] = stale

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.details_body import DetailsBody # noqa: PLC0415
        from ..models.details_stale import DetailsStale # noqa: PLC0415
        from ..models.person import Person # noqa: PLC0415
        d = dict(src_dict)
        tag = d.pop("tag")

        name = d.pop("name")

        url = d.pop("url")

        published_at = d.pop("publishedAt")

        prerelease = d.pop("prerelease")

        def _parse_author(data: object) -> None | Person:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                author_type_1 = Person.from_dict(data)



                return author_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Person, data)

        author = _parse_author(d.pop("author"))


        notes = DetailsBody.from_dict(d.pop("notes"))




        _read_at = d.pop("readAt", UNSET)
        read_at: datetime.datetime | Unset
        if isinstance(_read_at,  Unset):
            read_at = UNSET
        else:
            read_at = datetime.datetime.fromisoformat(_read_at)




        _stale = d.pop("stale", UNSET)
        stale: DetailsStale | Unset
        if isinstance(_stale,  Unset):
            stale = UNSET
        else:
            stale = DetailsStale.from_dict(_stale)




        release_details = cls(
            tag=tag,
            name=name,
            url=url,
            published_at=published_at,
            prerelease=prerelease,
            author=author,
            notes=notes,
            read_at=read_at,
            stale=stale,
        )


        release_details.additional_properties = d
        return release_details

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
