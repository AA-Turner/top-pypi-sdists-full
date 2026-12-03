from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .. import types
from ..models.site_form_parts_zinn_optin import SiteFormPartsZinnOptin
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteFormParts")


@_attrs_define
class SiteFormParts:
    """`SiteFormSubmission` as `multipart/form-data`. Each part is ONE string; a question with several answers (e.g.
    checkboxes) is that part repeated under the same name, which the engine reads as a list exactly as it does a
    repeated urlencoded key. ⛔ Kept a plain string on purpose: openapi-python-client 0.29.1 emits unparseable Python for
    a multipart body whose `additionalProperties` is a `oneOf` or an `array` (the zinn-sdk release failed on it);
    `scripts/sdk-release.py --check-spec` refuses that shape.

        Attributes:
            field_to (str): Local part of the site's mailbox, e.g. `coach`.
            field_email (str): The visitor's address — the Reply-To.
            field_name (str | Unset):
            field_form (str | Unset): Shown in the e-mail subject.
            field_next_ (str | Unset): Same-site path after success.
            field_back (str | Unset): Same-site path after a refusal.
            field_locale (str | Unset): Language of the two e-mails.
            field_website (str | Unset): Honeypot — leave empty.
            cf_turnstile_response (str | Unset):
            zinn_optin (SiteFormPartsZinnOptin | Unset): The visitor opt-in box, sent only when ticked. Never required; it
                never changes whether the form is mailed.
            zinn_optin_v (str | Unset): The wording version the box showed.
            zinn_optin_locale (str | Unset): The wording's locale.
    """

    field_to: str
    field_email: str
    field_name: str | Unset = UNSET
    field_form: str | Unset = UNSET
    field_next_: str | Unset = UNSET
    field_back: str | Unset = UNSET
    field_locale: str | Unset = UNSET
    field_website: str | Unset = UNSET
    cf_turnstile_response: str | Unset = UNSET
    zinn_optin: SiteFormPartsZinnOptin | Unset = UNSET
    zinn_optin_v: str | Unset = UNSET
    zinn_optin_locale: str | Unset = UNSET
    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field_to = self.field_to

        field_email = self.field_email

        field_name = self.field_name

        field_form = self.field_form

        field_next_ = self.field_next_

        field_back = self.field_back

        field_locale = self.field_locale

        field_website = self.field_website

        cf_turnstile_response = self.cf_turnstile_response

        zinn_optin: str | Unset = UNSET
        if not isinstance(self.zinn_optin, Unset):
            zinn_optin = self.zinn_optin.value

        zinn_optin_v = self.zinn_optin_v

        zinn_optin_locale = self.zinn_optin_locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "_to": field_to,
                "_email": field_email,
            }
        )
        if field_name is not UNSET:
            field_dict["_name"] = field_name
        if field_form is not UNSET:
            field_dict["_form"] = field_form
        if field_next_ is not UNSET:
            field_dict["_next"] = field_next_
        if field_back is not UNSET:
            field_dict["_back"] = field_back
        if field_locale is not UNSET:
            field_dict["_locale"] = field_locale
        if field_website is not UNSET:
            field_dict["_website"] = field_website
        if cf_turnstile_response is not UNSET:
            field_dict["cf-turnstile-response"] = cf_turnstile_response
        if zinn_optin is not UNSET:
            field_dict["zinn_optin"] = zinn_optin
        if zinn_optin_v is not UNSET:
            field_dict["zinn_optin_v"] = zinn_optin_v
        if zinn_optin_locale is not UNSET:
            field_dict["zinn_optin_locale"] = zinn_optin_locale

        return field_dict

    def to_multipart(self) -> types.RequestFiles:
        files: types.RequestFiles = []

        files.append(("_to", (None, str(self.field_to).encode(), "text/plain")))

        files.append(("_email", (None, str(self.field_email).encode(), "text/plain")))

        if not isinstance(self.field_name, Unset):
            files.append(("_name", (None, str(self.field_name).encode(), "text/plain")))

        if not isinstance(self.field_form, Unset):
            files.append(("_form", (None, str(self.field_form).encode(), "text/plain")))

        if not isinstance(self.field_next_, Unset):
            files.append(("_next", (None, str(self.field_next_).encode(), "text/plain")))

        if not isinstance(self.field_back, Unset):
            files.append(("_back", (None, str(self.field_back).encode(), "text/plain")))

        if not isinstance(self.field_locale, Unset):
            files.append(("_locale", (None, str(self.field_locale).encode(), "text/plain")))

        if not isinstance(self.field_website, Unset):
            files.append(("_website", (None, str(self.field_website).encode(), "text/plain")))

        if not isinstance(self.cf_turnstile_response, Unset):
            files.append(("cf-turnstile-response", (None, str(self.cf_turnstile_response).encode(), "text/plain")))

        if not isinstance(self.zinn_optin, Unset):
            files.append(("zinn_optin", (None, str(self.zinn_optin.value).encode(), "text/plain")))

        if not isinstance(self.zinn_optin_v, Unset):
            files.append(("zinn_optin_v", (None, str(self.zinn_optin_v).encode(), "text/plain")))

        if not isinstance(self.zinn_optin_locale, Unset):
            files.append(("zinn_optin_locale", (None, str(self.zinn_optin_locale).encode(), "text/plain")))

        for prop_name, prop in self.additional_properties.items():
            files.append((prop_name, (None, str(prop).encode(), "text/plain")))

        return files

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field_to = d.pop("_to")

        field_email = d.pop("_email")

        field_name = d.pop("_name", UNSET)

        field_form = d.pop("_form", UNSET)

        field_next_ = d.pop("_next", UNSET)

        field_back = d.pop("_back", UNSET)

        field_locale = d.pop("_locale", UNSET)

        field_website = d.pop("_website", UNSET)

        cf_turnstile_response = d.pop("cf-turnstile-response", UNSET)

        _zinn_optin = d.pop("zinn_optin", UNSET)
        zinn_optin: SiteFormPartsZinnOptin | Unset
        if isinstance(_zinn_optin, Unset):
            zinn_optin = UNSET
        else:
            zinn_optin = SiteFormPartsZinnOptin(_zinn_optin)

        zinn_optin_v = d.pop("zinn_optin_v", UNSET)

        zinn_optin_locale = d.pop("zinn_optin_locale", UNSET)

        site_form_parts = cls(
            field_to=field_to,
            field_email=field_email,
            field_name=field_name,
            field_form=field_form,
            field_next_=field_next_,
            field_back=field_back,
            field_locale=field_locale,
            field_website=field_website,
            cf_turnstile_response=cf_turnstile_response,
            zinn_optin=zinn_optin,
            zinn_optin_v=zinn_optin_v,
            zinn_optin_locale=zinn_optin_locale,
        )

        site_form_parts.additional_properties = d
        return site_form_parts

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
