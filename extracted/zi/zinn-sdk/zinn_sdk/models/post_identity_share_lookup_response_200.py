from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.post_identity_share_lookup_response_200_level import PostIdentityShareLookupResponse200Level
from ..models.post_identity_share_lookup_response_200_method import PostIdentityShareLookupResponse200Method
from ..models.post_identity_share_lookup_response_200_status import PostIdentityShareLookupResponse200Status
from ..types import UNSET, Unset

T = TypeVar("T", bound="PostIdentityShareLookupResponse200")


@_attrs_define
class PostIdentityShareLookupResponse200:
    """
    Attributes:
        found (bool):
        status (PostIdentityShareLookupResponse200Status | Unset):
        method (PostIdentityShareLookupResponse200Method | Unset):
        level (PostIdentityShareLookupResponse200Level | Unset):
        verified_at (datetime.datetime | Unset):
        expires_on (datetime.date | Unset):
        screened_at (datetime.datetime | None | Unset):
        stripe_session (str | Unset): The Stripe Identity VerificationSession id, so Zinn Hub® can confirm it with
            Stripe itself.
    """

    found: bool
    status: PostIdentityShareLookupResponse200Status | Unset = UNSET
    method: PostIdentityShareLookupResponse200Method | Unset = UNSET
    level: PostIdentityShareLookupResponse200Level | Unset = UNSET
    verified_at: datetime.datetime | Unset = UNSET
    expires_on: datetime.date | Unset = UNSET
    screened_at: datetime.datetime | None | Unset = UNSET
    stripe_session: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        found = self.found

        status: str | Unset = UNSET
        if not isinstance(self.status, Unset):
            status = self.status.value

        method: str | Unset = UNSET
        if not isinstance(self.method, Unset):
            method = self.method.value

        level: str | Unset = UNSET
        if not isinstance(self.level, Unset):
            level = self.level.value

        verified_at: str | Unset = UNSET
        if not isinstance(self.verified_at, Unset):
            verified_at = self.verified_at.isoformat()

        expires_on: str | Unset = UNSET
        if not isinstance(self.expires_on, Unset):
            expires_on = self.expires_on.isoformat()

        screened_at: None | str | Unset
        if isinstance(self.screened_at, Unset):
            screened_at = UNSET
        elif isinstance(self.screened_at, datetime.datetime):
            screened_at = self.screened_at.isoformat()
        else:
            screened_at = self.screened_at

        stripe_session = self.stripe_session

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "found": found,
            }
        )
        if status is not UNSET:
            field_dict["status"] = status
        if method is not UNSET:
            field_dict["method"] = method
        if level is not UNSET:
            field_dict["level"] = level
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if expires_on is not UNSET:
            field_dict["expires_on"] = expires_on
        if screened_at is not UNSET:
            field_dict["screened_at"] = screened_at
        if stripe_session is not UNSET:
            field_dict["stripe_session"] = stripe_session

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        found = d.pop("found")

        _status = d.pop("status", UNSET)
        status: PostIdentityShareLookupResponse200Status | Unset
        if isinstance(_status, Unset):
            status = UNSET
        else:
            status = PostIdentityShareLookupResponse200Status(_status)

        _method = d.pop("method", UNSET)
        method: PostIdentityShareLookupResponse200Method | Unset
        if isinstance(_method, Unset):
            method = UNSET
        else:
            method = PostIdentityShareLookupResponse200Method(_method)

        _level = d.pop("level", UNSET)
        level: PostIdentityShareLookupResponse200Level | Unset
        if isinstance(_level, Unset):
            level = UNSET
        else:
            level = PostIdentityShareLookupResponse200Level(_level)

        _verified_at = d.pop("verified_at", UNSET)
        verified_at: datetime.datetime | Unset
        if isinstance(_verified_at, Unset):
            verified_at = UNSET
        else:
            verified_at = datetime.datetime.fromisoformat(_verified_at)

        _expires_on = d.pop("expires_on", UNSET)
        expires_on: datetime.date | Unset
        if isinstance(_expires_on, Unset):
            expires_on = UNSET
        else:
            expires_on = datetime.date.fromisoformat(_expires_on)

        def _parse_screened_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                screened_at_type_0 = datetime.datetime.fromisoformat(data)

                return screened_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        screened_at = _parse_screened_at(d.pop("screened_at", UNSET))

        stripe_session = d.pop("stripe_session", UNSET)

        post_identity_share_lookup_response_200 = cls(
            found=found,
            status=status,
            method=method,
            level=level,
            verified_at=verified_at,
            expires_on=expires_on,
            screened_at=screened_at,
            stripe_session=stripe_session,
        )

        post_identity_share_lookup_response_200.additional_properties = d
        return post_identity_share_lookup_response_200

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
