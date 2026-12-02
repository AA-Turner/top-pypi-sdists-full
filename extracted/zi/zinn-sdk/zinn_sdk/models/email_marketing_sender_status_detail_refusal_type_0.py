from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.email_marketing_sender_status_detail_refusal_type_0_params import (
        EmailMarketingSenderStatusDetailRefusalType0Params,
    )


T = TypeVar("T", bound="EmailMarketingSenderStatusDetailRefusalType0")


@_attrs_define
class EmailMarketingSenderStatusDetailRefusalType0:
    """The catalogue form of `status_detail` when the sender check wrote it: a `refusal.campaigns.verify*` `key` plus its
    `params`, so the dashboard renders the sentence in the reader's language. Null when `status_detail` is empty or not
    a sentence the check writes; show `status_detail` as given then.

        Attributes:
            key (str):  Example: refusal.campaigns.verifyDkim.
            params (EmailMarketingSenderStatusDetailRefusalType0Params):  Example: {}.
    """

    key: str
    params: EmailMarketingSenderStatusDetailRefusalType0Params

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_sender_status_detail_refusal_type_0_params import (
            EmailMarketingSenderStatusDetailRefusalType0Params,  # noqa: PLC0415
        )

        d = dict(src_dict)
        key = d.pop("key")

        params = EmailMarketingSenderStatusDetailRefusalType0Params.from_dict(d.pop("params"))

        email_marketing_sender_status_detail_refusal_type_0 = cls(
            key=key,
            params=params,
        )

        return email_marketing_sender_status_detail_refusal_type_0
