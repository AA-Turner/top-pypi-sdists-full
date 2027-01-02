from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.webhook_fact_field_difference import WebhookFactFieldDifference
  from ..models.webhook_fact_subset_count import WebhookFactSubsetCount





T = TypeVar("T", bound="WebhookFactComparison")



@_attrs_define
class WebhookFactComparison:
    """ 
        Attributes:
            forge (Forge):
            kind (str): The kind of fact. Open-ended, so a new kind is not a breaking change; today `check`, `push`,
                `review`, `comment`, `issueComment`, `release`, `releaseRemoved`, `advisory`, `branchRule`, `ruleset`,
                `visibility`, `archived`, `pullRequestClosed`, `pullRequestMerged`, `pullRequestReopened`, `pullRequestLabels`,
                `pullRequestTitle`, `issueClosed`, `issueReopened`, `issueLabels`, `issueTitle`, `reviewThread` and
                `commentList`. The last counts full reads of a thread set against the comments held from deliveries.
            agreed (int): Comparisons where the read said what the fact said.
            differed (int): Comparisons where it did not.
            differed_fields (list[WebhookFactFieldDifference]): The fields that differed, ordered by name. Empty when none
                did.
            pull_request_heads (WebhookFactSubsetCount | Unset):
            pull_request_bases (WebhookFactSubsetCount | Unset):
     """

    forge: Forge
    kind: str
    agreed: int
    differed: int
    differed_fields: list[WebhookFactFieldDifference]
    pull_request_heads: WebhookFactSubsetCount | Unset = UNSET
    pull_request_bases: WebhookFactSubsetCount | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.webhook_fact_field_difference import WebhookFactFieldDifference # noqa: PLC0415
        from ..models.webhook_fact_subset_count import WebhookFactSubsetCount # noqa: PLC0415
        forge = self.forge.value

        kind = self.kind

        agreed = self.agreed

        differed = self.differed

        differed_fields = []
        for differed_fields_item_data in self.differed_fields:
            differed_fields_item = differed_fields_item_data.to_dict()
            differed_fields.append(differed_fields_item)



        pull_request_heads: dict[str, Any] | Unset = UNSET
        if not isinstance(self.pull_request_heads, Unset):
            pull_request_heads = self.pull_request_heads.to_dict()

        pull_request_bases: dict[str, Any] | Unset = UNSET
        if not isinstance(self.pull_request_bases, Unset):
            pull_request_bases = self.pull_request_bases.to_dict()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "kind": kind,
            "agreed": agreed,
            "differed": differed,
            "differedFields": differed_fields,
        })
        if pull_request_heads is not UNSET:
            field_dict["pullRequestHeads"] = pull_request_heads
        if pull_request_bases is not UNSET:
            field_dict["pullRequestBases"] = pull_request_bases

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.webhook_fact_field_difference import WebhookFactFieldDifference # noqa: PLC0415
        from ..models.webhook_fact_subset_count import WebhookFactSubsetCount # noqa: PLC0415
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        kind = d.pop("kind")

        agreed = d.pop("agreed")

        differed = d.pop("differed")

        differed_fields = []
        _differed_fields = d.pop("differedFields")
        for differed_fields_item_data in (_differed_fields):
            differed_fields_item = WebhookFactFieldDifference.from_dict(differed_fields_item_data)



            differed_fields.append(differed_fields_item)


        _pull_request_heads = d.pop("pullRequestHeads", UNSET)
        pull_request_heads: WebhookFactSubsetCount | Unset
        if isinstance(_pull_request_heads,  Unset):
            pull_request_heads = UNSET
        else:
            pull_request_heads = WebhookFactSubsetCount.from_dict(_pull_request_heads)




        _pull_request_bases = d.pop("pullRequestBases", UNSET)
        pull_request_bases: WebhookFactSubsetCount | Unset
        if isinstance(_pull_request_bases,  Unset):
            pull_request_bases = UNSET
        else:
            pull_request_bases = WebhookFactSubsetCount.from_dict(_pull_request_bases)




        webhook_fact_comparison = cls(
            forge=forge,
            kind=kind,
            agreed=agreed,
            differed=differed,
            differed_fields=differed_fields,
            pull_request_heads=pull_request_heads,
            pull_request_bases=pull_request_bases,
        )


        webhook_fact_comparison.additional_properties = d
        return webhook_fact_comparison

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
