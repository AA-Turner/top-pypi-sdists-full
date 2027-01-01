from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="SetupForgejoChoices")



@_attrs_define
class SetupForgejoChoices:
    """ Something is stored about Forgejo repositories or their pull requests:
    armed auto-merges, queued actions (finished ones included), ignored
    repositories, branch auto-update, rebase-bot settings, hidden pull
    requests or the times webhook deliveries arrived. Saving a Forgejo
    address with another instance identity, from a sign-in or from
    Settings, deletes all of it.

        Attributes:
            instance_url (str): The identity of the instance the choices belong to, or empty when
                that isn't known, so that saving any address deletes them. To
                compare an address with it, give the address its identity first:
                lower-case the scheme and host, drop the default port (443 for
                https, 80 for http), the query, the fragment, any user name and
                password, and every trailing slash. The path stays as typed, case
                and percent-encodings included, with one exception: if it holds a
                space, a non-ASCII character, a backtick or any of
                `" < > \\ ^ { | }`, the whole path is percent-decoded and then
                encoded again, leaving only ASCII letters, digits and
                `- . _ ~ $ & + , / : ; = @` as they are. So `%7E` becomes `~`,
                `%2F` becomes `/`, and `! ' ( ) * [ ]` are percent-encoded. In the
                host name, a percent-encoded non-ASCII byte is always decoded, as
                is the `%25` before an IPv6 zone. Nothing else is changed: dot
                segments aren't resolved, a host name isn't converted to punycode,
                and a trailing dot or an empty port's colon stays. Saving an empty
                address deletes nothing.
     """

    instance_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        instance_url = self.instance_url


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "instanceUrl": instance_url,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        instance_url = d.pop("instanceUrl")

        setup_forgejo_choices = cls(
            instance_url=instance_url,
        )


        setup_forgejo_choices.additional_properties = d
        return setup_forgejo_choices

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
