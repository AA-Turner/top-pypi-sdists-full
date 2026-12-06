from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MailSpamSettings")


@_attrs_define
class MailSpamSettings:
    """A domain's spam settings (P4-073).

    Attributes:
        allow (list[str]): Senders always delivered to the inbox (addresses or whole domains).
        block (list[str]): Senders always filed into Junk (addresses or whole domains).
        junk (bool): When false, mail the spam filter scores as spam stays in the inbox. Default: True.
        applied (bool | Unset): False while at least one mailbox on the domain does not carry these settings yet (a new
            mailbox failed to take them). Retried hourly and staff are alerted; saving again also re-applies them. Ignored
            on PUT.
        not_applied_since (datetime.datetime | None | Unset): When applying the settings to a mailbox first failed; null
            when applied.
    """

    allow: list[str]
    block: list[str]
    junk: bool = True
    applied: bool | Unset = UNSET
    not_applied_since: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allow = self.allow

        block = self.block

        junk = self.junk

        applied = self.applied

        not_applied_since: None | str | Unset
        if isinstance(self.not_applied_since, Unset):
            not_applied_since = UNSET
        elif isinstance(self.not_applied_since, datetime.datetime):
            not_applied_since = self.not_applied_since.isoformat()
        else:
            not_applied_since = self.not_applied_since

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allow": allow,
                "block": block,
                "junk": junk,
            }
        )
        if applied is not UNSET:
            field_dict["applied"] = applied
        if not_applied_since is not UNSET:
            field_dict["notAppliedSince"] = not_applied_since

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allow = cast(list[str], d.pop("allow"))

        block = cast(list[str], d.pop("block"))

        junk = d.pop("junk")

        applied = d.pop("applied", UNSET)

        def _parse_not_applied_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                not_applied_since_type_0 = datetime.datetime.fromisoformat(data)

                return not_applied_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        not_applied_since = _parse_not_applied_since(d.pop("notAppliedSince", UNSET))

        mail_spam_settings = cls(
            allow=allow,
            block=block,
            junk=junk,
            applied=applied,
            not_applied_since=not_applied_since,
        )

        mail_spam_settings.additional_properties = d
        return mail_spam_settings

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
