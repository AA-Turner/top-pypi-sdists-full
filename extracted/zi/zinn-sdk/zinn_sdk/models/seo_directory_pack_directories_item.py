from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoDirectoryPackDirectoriesItem")


@_attrs_define
class SeoDirectoryPackDirectoriesItem:
    """
    Attributes:
        directory (str):
        domain (str):
        kind (str):
        state (str):
        proven (bool):
        dr (int | None | Unset):
        confirmed_at (datetime.datetime | None | Unset):
        listing_url (None | str | Unset):
        proof_id (None | Unset | UUID):
    """

    directory: str
    domain: str
    kind: str
    state: str
    proven: bool
    dr: int | None | Unset = UNSET
    confirmed_at: datetime.datetime | None | Unset = UNSET
    listing_url: None | str | Unset = UNSET
    proof_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        directory = self.directory

        domain = self.domain

        kind = self.kind

        state = self.state

        proven = self.proven

        dr: int | None | Unset
        if isinstance(self.dr, Unset):
            dr = UNSET
        else:
            dr = self.dr

        confirmed_at: None | str | Unset
        if isinstance(self.confirmed_at, Unset):
            confirmed_at = UNSET
        elif isinstance(self.confirmed_at, datetime.datetime):
            confirmed_at = self.confirmed_at.isoformat()
        else:
            confirmed_at = self.confirmed_at

        listing_url: None | str | Unset
        if isinstance(self.listing_url, Unset):
            listing_url = UNSET
        else:
            listing_url = self.listing_url

        proof_id: None | str | Unset
        if isinstance(self.proof_id, Unset):
            proof_id = UNSET
        elif isinstance(self.proof_id, UUID):
            proof_id = str(self.proof_id)
        else:
            proof_id = self.proof_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "directory": directory,
                "domain": domain,
                "kind": kind,
                "state": state,
                "proven": proven,
            }
        )
        if dr is not UNSET:
            field_dict["dr"] = dr
        if confirmed_at is not UNSET:
            field_dict["confirmed_at"] = confirmed_at
        if listing_url is not UNSET:
            field_dict["listing_url"] = listing_url
        if proof_id is not UNSET:
            field_dict["proof_id"] = proof_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        directory = d.pop("directory")

        domain = d.pop("domain")

        kind = d.pop("kind")

        state = d.pop("state")

        proven = d.pop("proven")

        def _parse_dr(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        dr = _parse_dr(d.pop("dr", UNSET))

        def _parse_confirmed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                confirmed_at_type_0 = datetime.datetime.fromisoformat(data)

                return confirmed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        confirmed_at = _parse_confirmed_at(d.pop("confirmed_at", UNSET))

        def _parse_listing_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        listing_url = _parse_listing_url(d.pop("listing_url", UNSET))

        def _parse_proof_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                proof_id_type_0 = UUID(data)

                return proof_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        proof_id = _parse_proof_id(d.pop("proof_id", UNSET))

        seo_directory_pack_directories_item = cls(
            directory=directory,
            domain=domain,
            kind=kind,
            state=state,
            proven=proven,
            dr=dr,
            confirmed_at=confirmed_at,
            listing_url=listing_url,
            proof_id=proof_id,
        )

        seo_directory_pack_directories_item.additional_properties = d
        return seo_directory_pack_directories_item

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
