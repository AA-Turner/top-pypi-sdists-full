# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from functools import cached_property
from typing import Any, Literal

import httpx2

from trajectory._base_client import SyncPage, make_request_options, path_template, serialize_header
from trajectory._resource import APIResource
from trajectory._response import to_raw_response_wrapper
from trajectory._types import Headers, NotGiven, Omit, SequenceNotStr, not_given, omit
from trajectory._utils import maybe_transform
from trajectory.types.datasets.dataset_version import DatasetVersion
from trajectory.types.datasets.members.dataset_member import DatasetMember
from trajectory.types.datasets.members.members_set_split_params import MembersSetSplitParams


class Members(APIResource):
  @cached_property
  def with_raw_response(self) -> MembersWithRawResponse:
    return MembersWithRawResponse(self)

  def list(
    self,
    dataset_id: str,
    *,
    cursor: str | None | Omit = omit,
    limit: int | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> SyncPage[DatasetMember]:
    """List a dataset's members in trajectory ID order, with their train or test split.

    Args:
      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(dataset_id, str) and not dataset_id:
      raise ValueError(f"Expected a non-empty value for `dataset_id` but received {dataset_id!r}")
    return self._get(
      path_template(
        "/api/v1/datasets/{dataset_id}/members",
        dataset_id=dataset_id,
      ),
      cast_to=SyncPage[DatasetMember],
      options=make_request_options(
        params=maybe_transform(
          {
            "cursor": omit if cursor is None else cursor,
            "limit": limit,
          }
        ),
        extra_headers=extra_headers,
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
      ),
    )

  def set_split(
    self,
    dataset_id: str,
    *,
    trajectory_ids: SequenceNotStr[str],
    split: Literal["train", "test"],
    idempotency_key: str | Omit = omit,
    extra_headers: Headers | None = None,
    extra_query: dict[str, Any] | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: float | httpx2.Timeout | None | NotGiven = not_given,
  ) -> DatasetVersion:
    """Set train/test splits for up to 5,000 draft members by trajectory ID. Non-members reject
    the whole batch; finalized datasets or pending adds/copies return 409. To edit a
    finalized version, copy it to a draft, wait, update splits, then finalize. Idempotency
    keys prevent reapplying changes for two days; conflicting reuse returns 409.

    Args:
      trajectory_ids: Trajectory IDs of the dataset's members to move; each must already be a member.
        List them with listDatasetMembers.

      split: The split the members join: `train` or `test`.

      idempotency_key: Optional. Without a key, repeated submissions are treated as separate actions. A
        blank or over-long key is rejected. Reuse this key when retrying a submission; the
        SDK generates one per call and reuses it across automatic retries.

      extra_headers: Send extra headers

      extra_query: Add additional query parameters to the request

      extra_body: Add additional JSON properties to the request

      timeout: Override the client-level default timeout for this request, in seconds
    """
    if isinstance(dataset_id, str) and not dataset_id:
      raise ValueError(f"Expected a non-empty value for `dataset_id` but received {dataset_id!r}")
    return self._post(
      path_template(
        "/api/v1/datasets/{dataset_id}/members/split",
        dataset_id=dataset_id,
      ),
      cast_to=DatasetVersion,
      body=maybe_transform(
        {
          "trajectory_ids": trajectory_ids,
          "split": split,
        },
        MembersSetSplitParams,
      ),
      options=make_request_options(
        headers={
          "Idempotency-Key": serialize_header(idempotency_key),
        },
        extra_headers=(
          {"Idempotency-Key": omit, **(extra_headers or {})}
          if idempotency_key is None
          else extra_headers
        ),
        extra_query=extra_query,
        extra_body=extra_body,
        timeout=timeout,
        idempotency_header=("Idempotency-Key" if isinstance(idempotency_key, Omit) else None),
      ),
    )


class MembersWithRawResponse:
  def __init__(self, resource: Members) -> None:
    self._resource = resource
    self.list = to_raw_response_wrapper(resource.list)
    self.set_split = to_raw_response_wrapper(resource.set_split)
