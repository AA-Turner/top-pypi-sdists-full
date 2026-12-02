from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.time_quote_request_status import TimeQuoteRequestStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeQuoteRequest")


@_attrs_define
class TimeQuoteRequest:
    """
    Attributes:
        id (UUID):
        reference (str):
        status (TimeQuoteRequestStatus):
        name (str):
        email (str):
        project_type (str):
        description (str):
        created_at (datetime.datetime):
        company (str | Unset):
        country (None | str | Unset):
        project_type_label (str | Unset):
        quoted_amount_minor (int | None | Unset):
        quoted_currency (None | str | Unset):
    """

    id: UUID
    reference: str
    status: TimeQuoteRequestStatus
    name: str
    email: str
    project_type: str
    description: str
    created_at: datetime.datetime
    company: str | Unset = UNSET
    country: None | str | Unset = UNSET
    project_type_label: str | Unset = UNSET
    quoted_amount_minor: int | None | Unset = UNSET
    quoted_currency: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        reference = self.reference

        status = self.status.value

        name = self.name

        email = self.email

        project_type = self.project_type

        description = self.description

        created_at = self.created_at.isoformat()

        company = self.company

        country: None | str | Unset
        if isinstance(self.country, Unset):
            country = UNSET
        else:
            country = self.country

        project_type_label = self.project_type_label

        quoted_amount_minor: int | None | Unset
        if isinstance(self.quoted_amount_minor, Unset):
            quoted_amount_minor = UNSET
        else:
            quoted_amount_minor = self.quoted_amount_minor

        quoted_currency: None | str | Unset
        if isinstance(self.quoted_currency, Unset):
            quoted_currency = UNSET
        else:
            quoted_currency = self.quoted_currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "reference": reference,
                "status": status,
                "name": name,
                "email": email,
                "project_type": project_type,
                "description": description,
                "created_at": created_at,
            }
        )
        if company is not UNSET:
            field_dict["company"] = company
        if country is not UNSET:
            field_dict["country"] = country
        if project_type_label is not UNSET:
            field_dict["project_type_label"] = project_type_label
        if quoted_amount_minor is not UNSET:
            field_dict["quoted_amount_minor"] = quoted_amount_minor
        if quoted_currency is not UNSET:
            field_dict["quoted_currency"] = quoted_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        reference = d.pop("reference")

        status = TimeQuoteRequestStatus(d.pop("status"))

        name = d.pop("name")

        email = d.pop("email")

        project_type = d.pop("project_type")

        description = d.pop("description")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        company = d.pop("company", UNSET)

        def _parse_country(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        country = _parse_country(d.pop("country", UNSET))

        project_type_label = d.pop("project_type_label", UNSET)

        def _parse_quoted_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        quoted_amount_minor = _parse_quoted_amount_minor(d.pop("quoted_amount_minor", UNSET))

        def _parse_quoted_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        quoted_currency = _parse_quoted_currency(d.pop("quoted_currency", UNSET))

        time_quote_request = cls(
            id=id,
            reference=reference,
            status=status,
            name=name,
            email=email,
            project_type=project_type,
            description=description,
            created_at=created_at,
            company=company,
            country=country,
            project_type_label=project_type_label,
            quoted_amount_minor=quoted_amount_minor,
            quoted_currency=quoted_currency,
        )

        return time_quote_request
