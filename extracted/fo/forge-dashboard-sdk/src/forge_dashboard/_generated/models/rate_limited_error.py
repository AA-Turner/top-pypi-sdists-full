from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="RateLimitedError")



@_attrs_define
class RateLimitedError:
    """ A read the forge rate-limited.

        Attributes:
            error (str):
            field (str | Unset): Present when the rejection is about one field of the request
                body (a settings save, for instance), named as it appears there,
                so a client can mark that input without parsing `error`.
            code (str | Unset): A stable name for the refusal, present where a client acts on it.
                `passkey_required` means the session began with a forge sign-in,
                which can't disconnect a forge, add a passkey while one is
                registered, or remove the last one.
                `last_way_in` means the change would leave no way to sign in, and
                `ways_in_unreadable` that the ways in couldn't be read, so the
                change is worth trying again.
                `stream_unknown` means the stream a watch named is gone, as after
                a restart: open a new stream and watch again.
                `installation_permission` is a read a GitHub App installation
                answered Not Found, because it has not accepted a permission the
                board needs, or its permissions could not be read. `error` names
                the account and, where known, each permission with what it needs
                and has.
                `setup_held` means another browser is setting the board up, and
                `setup_code_required` that a reset board wants its setup code.
            held_until (datetime.datetime | Unset): With `setup_held`, when known, the time the other browser's hold ends.
            resets_at (datetime.datetime | Unset): When the exhausted budget comes back. Absent when the forge didn't say,
                and when it limited the request with budget still left (GitHub's secondary limit), since no reset time is known
                then. On Forgejo it comes from the `Retry-After` header.
     """

    error: str
    field: str | Unset = UNSET
    code: str | Unset = UNSET
    held_until: datetime.datetime | Unset = UNSET
    resets_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        error = self.error

        field = self.field

        code = self.code

        held_until: str | Unset = UNSET
        if not isinstance(self.held_until, Unset):
            held_until = self.held_until.isoformat()

        resets_at: str | Unset = UNSET
        if not isinstance(self.resets_at, Unset):
            resets_at = self.resets_at.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "error": error,
        })
        if field is not UNSET:
            field_dict["field"] = field
        if code is not UNSET:
            field_dict["code"] = code
        if held_until is not UNSET:
            field_dict["heldUntil"] = held_until
        if resets_at is not UNSET:
            field_dict["resetsAt"] = resets_at

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        error = d.pop("error")

        field = d.pop("field", UNSET)

        code = d.pop("code", UNSET)

        _held_until = d.pop("heldUntil", UNSET)
        held_until: datetime.datetime | Unset
        if isinstance(_held_until,  Unset):
            held_until = UNSET
        else:
            held_until = datetime.datetime.fromisoformat(_held_until)




        _resets_at = d.pop("resetsAt", UNSET)
        resets_at: datetime.datetime | Unset
        if isinstance(_resets_at,  Unset):
            resets_at = UNSET
        else:
            resets_at = datetime.datetime.fromisoformat(_resets_at)




        rate_limited_error = cls(
            error=error,
            field=field,
            code=code,
            held_until=held_until,
            resets_at=resets_at,
        )


        rate_limited_error.additional_properties = d
        return rate_limited_error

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
