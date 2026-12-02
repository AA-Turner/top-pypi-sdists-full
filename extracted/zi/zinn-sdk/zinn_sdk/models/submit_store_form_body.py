from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SubmitStoreFormBody")


@_attrs_define
class SubmitStoreFormBody:
    """
    Attributes:
        form_id (str):
        email (str):
        source_page (str | Unset): The page the form was on.
        client_ip (str | Unset): The visitor's IP as the site saw it, kept as consent evidence; ignored when not an IP
            address.
        user_agent (str | Unset):
    """

    form_id: str
    email: str
    source_page: str | Unset = UNSET
    client_ip: str | Unset = UNSET
    user_agent: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        form_id = self.form_id

        email = self.email

        source_page = self.source_page

        client_ip = self.client_ip

        user_agent = self.user_agent

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "form_id": form_id,
                "email": email,
            }
        )
        if source_page is not UNSET:
            field_dict["source_page"] = source_page
        if client_ip is not UNSET:
            field_dict["client_ip"] = client_ip
        if user_agent is not UNSET:
            field_dict["user_agent"] = user_agent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        form_id = d.pop("form_id")

        email = d.pop("email")

        source_page = d.pop("source_page", UNSET)

        client_ip = d.pop("client_ip", UNSET)

        user_agent = d.pop("user_agent", UNSET)

        submit_store_form_body = cls(
            form_id=form_id,
            email=email,
            source_page=source_page,
            client_ip=client_ip,
            user_agent=user_agent,
        )

        return submit_store_form_body
