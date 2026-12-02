from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.dev_request_kind import DevRequestKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="DevRequestCreate")


@_attrs_define
class DevRequestCreate:
    """
    Attributes:
        title (str):
        description (str):
        kind (DevRequestKind):
        access_consent (bool):
        site_id (None | Unset | UUID):
        org_id (UUID | Unset):
        currency (str | Unset):
    """

    title: str
    description: str
    kind: DevRequestKind
    access_consent: bool
    site_id: None | Unset | UUID = UNSET
    org_id: UUID | Unset = UNSET
    currency: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        description = self.description

        kind = self.kind.value

        access_consent = self.access_consent

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "title": title,
                "description": description,
                "kind": kind,
                "access_consent": access_consent,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title")

        description = d.pop("description")

        kind = DevRequestKind(d.pop("kind"))

        access_consent = d.pop("access_consent")

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        currency = d.pop("currency", UNSET)

        dev_request_create = cls(
            title=title,
            description=description,
            kind=kind,
            access_consent=access_consent,
            site_id=site_id,
            org_id=org_id,
            currency=currency,
        )

        return dev_request_create
