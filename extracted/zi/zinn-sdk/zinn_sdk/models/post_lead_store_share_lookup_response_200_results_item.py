from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.post_lead_store_share_lookup_response_200_results_item_error import (
    PostLeadStoreShareLookupResponse200ResultsItemError,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.post_lead_store_share_lookup_response_200_results_item_outreach_item import (
        PostLeadStoreShareLookupResponse200ResultsItemOutreachItem,
    )


T = TypeVar("T", bound="PostLeadStoreShareLookupResponse200ResultsItem")


@_attrs_define
class PostLeadStoreShareLookupResponse200ResultsItem:
    """
    Attributes:
        ref (str):
        error (PostLeadStoreShareLookupResponse200ResultsItemError | Unset): Present only when the item was malformed.
        known (bool | Unset): The store holds this person (or anyone at this domain).
        already_in_outreach (bool | Unset): Any outreach row that was not cancelled or refused.
        outreach (list[PostLeadStoreShareLookupResponse200ResultsItemOutreachItem] | Unset): Newest first.
        person_id (None | Unset | UUID):
        duplicate_person_of (None | Unset | UUID): The canonical (earliest) person when the same human is stored under
            another address.
    """

    ref: str
    error: PostLeadStoreShareLookupResponse200ResultsItemError | Unset = UNSET
    known: bool | Unset = UNSET
    already_in_outreach: bool | Unset = UNSET
    outreach: list[PostLeadStoreShareLookupResponse200ResultsItemOutreachItem] | Unset = UNSET
    person_id: None | Unset | UUID = UNSET
    duplicate_person_of: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref = self.ref

        error: str | Unset = UNSET
        if not isinstance(self.error, Unset):
            error = self.error.value

        known = self.known

        already_in_outreach = self.already_in_outreach

        outreach: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.outreach, Unset):
            outreach = []
            for outreach_item_data in self.outreach:
                outreach_item = outreach_item_data.to_dict()
                outreach.append(outreach_item)

        person_id: None | str | Unset
        if isinstance(self.person_id, Unset):
            person_id = UNSET
        elif isinstance(self.person_id, UUID):
            person_id = str(self.person_id)
        else:
            person_id = self.person_id

        duplicate_person_of: None | str | Unset
        if isinstance(self.duplicate_person_of, Unset):
            duplicate_person_of = UNSET
        elif isinstance(self.duplicate_person_of, UUID):
            duplicate_person_of = str(self.duplicate_person_of)
        else:
            duplicate_person_of = self.duplicate_person_of

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref": ref,
            }
        )
        if error is not UNSET:
            field_dict["error"] = error
        if known is not UNSET:
            field_dict["known"] = known
        if already_in_outreach is not UNSET:
            field_dict["already_in_outreach"] = already_in_outreach
        if outreach is not UNSET:
            field_dict["outreach"] = outreach
        if person_id is not UNSET:
            field_dict["person_id"] = person_id
        if duplicate_person_of is not UNSET:
            field_dict["duplicate_person_of"] = duplicate_person_of

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.post_lead_store_share_lookup_response_200_results_item_outreach_item import (
            PostLeadStoreShareLookupResponse200ResultsItemOutreachItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        ref = d.pop("ref")

        _error = d.pop("error", UNSET)
        error: PostLeadStoreShareLookupResponse200ResultsItemError | Unset
        if isinstance(_error, Unset):
            error = UNSET
        else:
            error = PostLeadStoreShareLookupResponse200ResultsItemError(_error)

        known = d.pop("known", UNSET)

        already_in_outreach = d.pop("already_in_outreach", UNSET)

        _outreach = d.pop("outreach", UNSET)
        outreach: list[PostLeadStoreShareLookupResponse200ResultsItemOutreachItem] | Unset = UNSET
        if _outreach is not UNSET:
            outreach = []
            for outreach_item_data in _outreach:
                outreach_item = PostLeadStoreShareLookupResponse200ResultsItemOutreachItem.from_dict(outreach_item_data)

                outreach.append(outreach_item)

        def _parse_person_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                person_id_type_0 = UUID(data)

                return person_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        person_id = _parse_person_id(d.pop("person_id", UNSET))

        def _parse_duplicate_person_of(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                duplicate_person_of_type_0 = UUID(data)

                return duplicate_person_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        duplicate_person_of = _parse_duplicate_person_of(d.pop("duplicate_person_of", UNSET))

        post_lead_store_share_lookup_response_200_results_item = cls(
            ref=ref,
            error=error,
            known=known,
            already_in_outreach=already_in_outreach,
            outreach=outreach,
            person_id=person_id,
            duplicate_person_of=duplicate_person_of,
        )

        post_lead_store_share_lookup_response_200_results_item.additional_properties = d
        return post_lead_store_share_lookup_response_200_results_item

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
