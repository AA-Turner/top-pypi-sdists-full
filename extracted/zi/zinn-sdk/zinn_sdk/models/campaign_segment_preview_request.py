from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.campaign_segment_preview_request_purpose import CampaignSegmentPreviewRequestPurpose
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_segment_condition import CampaignSegmentCondition
    from ..models.campaign_segment_group import CampaignSegmentGroup


T = TypeVar("T", bound="CampaignSegmentPreviewRequest")


@_attrs_define
class CampaignSegmentPreviewRequest:
    """Exactly one of `definition` or `segment_id`.

    Attributes:
        definition (CampaignSegmentCondition | CampaignSegmentGroup | Unset): A filter tree. Two node shapes and no
            third: a GROUP (`op` with `children`) or a CONDITION (`field`/`operator`/`value`). `not` takes exactly one child
            — an n-ary `not` reads as "none of these" to one author and "not all of these" to the next, and the difference
            is a campaign sent to the wrong people.
        segment_id (UUID | Unset):
        channel (str | Unset):  Default: 'email'.
        purpose (CampaignSegmentPreviewRequestPurpose | Unset): `marketing` applies the consent fence and the
            suppression list; `transactional` applies neither — a service notice is not silenced by "stop sending me
            offers". Default: CampaignSegmentPreviewRequestPurpose.MARKETING.
        include_not_in_good_standing (bool | Unset): ⚖️ Owner ruling 2026-08-26. Suspended and unpaid accounts are
            excluded by DEFAULT, because a send costs money (CLAUDE.md §2.46). Set this to reach them anyway — which is what
            a win-back campaign is for. Default: False.
        limit (int | Unset):  Default: 20.
        record_approval (bool | Unset): Persist this resolution as an immutable **approval record** — what the operator
            saw and agreed to, stamped at the moment they agreed. Returns its id as `snapshot_id`.

            ⛔ Requires `segment_id`: an approval has to name what was approved, and an unsaved definition has no name.
            Passing `definition` with this set is a 422.

            ⭐ This is the source of the left-hand figure in a campaign's `planned · excluded when built · withheld at send`
            row. Delivery's own per-recipient rows are written AFTER enrolment, so they record who was mailed and cannot
            reconstruct the audience as it stood when it was approved. Default: False.
    """

    definition: CampaignSegmentCondition | CampaignSegmentGroup | Unset = UNSET
    segment_id: UUID | Unset = UNSET
    channel: str | Unset = "email"
    purpose: CampaignSegmentPreviewRequestPurpose | Unset = CampaignSegmentPreviewRequestPurpose.MARKETING
    include_not_in_good_standing: bool | Unset = False
    limit: int | Unset = 20
    record_approval: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        from ..models.campaign_segment_group import CampaignSegmentGroup  # noqa: PLC0415

        definition: dict[str, Any] | Unset
        if isinstance(self.definition, Unset):
            definition = UNSET
        elif isinstance(self.definition, CampaignSegmentGroup):
            definition = self.definition.to_dict()
        else:
            definition = self.definition.to_dict()

        segment_id: str | Unset = UNSET
        if not isinstance(self.segment_id, Unset):
            segment_id = str(self.segment_id)

        channel = self.channel

        purpose: str | Unset = UNSET
        if not isinstance(self.purpose, Unset):
            purpose = self.purpose.value

        include_not_in_good_standing = self.include_not_in_good_standing

        limit = self.limit

        record_approval = self.record_approval

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if definition is not UNSET:
            field_dict["definition"] = definition
        if segment_id is not UNSET:
            field_dict["segment_id"] = segment_id
        if channel is not UNSET:
            field_dict["channel"] = channel
        if purpose is not UNSET:
            field_dict["purpose"] = purpose
        if include_not_in_good_standing is not UNSET:
            field_dict["include_not_in_good_standing"] = include_not_in_good_standing
        if limit is not UNSET:
            field_dict["limit"] = limit
        if record_approval is not UNSET:
            field_dict["record_approval"] = record_approval

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_segment_condition import CampaignSegmentCondition  # noqa: PLC0415
        from ..models.campaign_segment_group import CampaignSegmentGroup  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_definition(data: object) -> CampaignSegmentCondition | CampaignSegmentGroup | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_campaign_segment_node_type_0 = CampaignSegmentGroup.from_dict(data)

                return componentsschemas_campaign_segment_node_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            componentsschemas_campaign_segment_node_type_1 = CampaignSegmentCondition.from_dict(data)

            return componentsschemas_campaign_segment_node_type_1

        definition = _parse_definition(d.pop("definition", UNSET))

        _segment_id = d.pop("segment_id", UNSET)
        segment_id: UUID | Unset
        if isinstance(_segment_id, Unset):
            segment_id = UNSET
        else:
            segment_id = UUID(_segment_id)

        channel = d.pop("channel", UNSET)

        _purpose = d.pop("purpose", UNSET)
        purpose: CampaignSegmentPreviewRequestPurpose | Unset
        if isinstance(_purpose, Unset):
            purpose = UNSET
        else:
            purpose = CampaignSegmentPreviewRequestPurpose(_purpose)

        include_not_in_good_standing = d.pop("include_not_in_good_standing", UNSET)

        limit = d.pop("limit", UNSET)

        record_approval = d.pop("record_approval", UNSET)

        campaign_segment_preview_request = cls(
            definition=definition,
            segment_id=segment_id,
            channel=channel,
            purpose=purpose,
            include_not_in_good_standing=include_not_in_good_standing,
            limit=limit,
            record_approval=record_approval,
        )

        return campaign_segment_preview_request
