from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_contact_field_job_op import EmailMarketingContactFieldJobOp
from ..models.email_marketing_contact_field_job_state import EmailMarketingContactFieldJobState
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingContactFieldJob")


@_attrs_define
class EmailMarketingContactFieldJob:
    """
    Attributes:
        id (UUID):
        op (EmailMarketingContactFieldJobOp):
        key (str):
        new_key (None | str):
        state (EmailMarketingContactFieldJobState):
        done (int): Contacts rewritten so far.
        total (int | Unset): Contacts carrying the key when the job started.
        remaining (int | Unset): Live count of contacts still carrying the key (running jobs only).
        started_at (datetime.datetime | Unset):
        finished_at (datetime.datetime | Unset):
        updated_at (datetime.datetime | Unset):
    """

    id: UUID
    op: EmailMarketingContactFieldJobOp
    key: str
    new_key: None | str
    state: EmailMarketingContactFieldJobState
    done: int
    total: int | Unset = UNSET
    remaining: int | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    finished_at: datetime.datetime | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        op = self.op.value

        key = self.key

        new_key: None | str
        new_key = self.new_key

        state = self.state.value

        done = self.done

        total = self.total

        remaining = self.remaining

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        finished_at: str | Unset = UNSET
        if not isinstance(self.finished_at, Unset):
            finished_at = self.finished_at.isoformat()

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "op": op,
                "key": key,
                "new_key": new_key,
                "state": state,
                "done": done,
            }
        )
        if total is not UNSET:
            field_dict["total"] = total
        if remaining is not UNSET:
            field_dict["remaining"] = remaining
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        op = EmailMarketingContactFieldJobOp(d.pop("op"))

        key = d.pop("key")

        def _parse_new_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        new_key = _parse_new_key(d.pop("new_key"))

        state = EmailMarketingContactFieldJobState(d.pop("state"))

        done = d.pop("done")

        total = d.pop("total", UNSET)

        remaining = d.pop("remaining", UNSET)

        _started_at = d.pop("started_at", UNSET)
        started_at: datetime.datetime | Unset
        if isinstance(_started_at, Unset):
            started_at = UNSET
        else:
            started_at = datetime.datetime.fromisoformat(_started_at)

        _finished_at = d.pop("finished_at", UNSET)
        finished_at: datetime.datetime | Unset
        if isinstance(_finished_at, Unset):
            finished_at = UNSET
        else:
            finished_at = datetime.datetime.fromisoformat(_finished_at)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        email_marketing_contact_field_job = cls(
            id=id,
            op=op,
            key=key,
            new_key=new_key,
            state=state,
            done=done,
            total=total,
            remaining=remaining,
            started_at=started_at,
            finished_at=finished_at,
            updated_at=updated_at,
        )

        email_marketing_contact_field_job.additional_properties = d
        return email_marketing_contact_field_job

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
