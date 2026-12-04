from __future__ import annotations
import typing
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel
from .collection_creator import CollectionCreator
from .collection_permissions import CollectionPermissions

CollectionDetailVisibility = typing.Union[
    typing.Literal["public", "private"], typing.Any
]

CollectionDetailMembershipMode = typing.Union[
    typing.Literal["fixed", "live"], typing.Any
]


class CollectionDetail(BaseModel):
    """CollectionDetail

    :param id: id
    :type id: str
    :param organization_id: organization_id
    :type organization_id: str
    :param created_by: created_by
    :type created_by: str
    :param name: name
    :type name: str
    :param description: description
    :type description: str
    :param visibility: visibility
    :type visibility: CollectionDetailVisibility
    :param created_at: created_at
    :type created_at: str
    :param updated_at: updated_at
    :type updated_at: str
    :param membership_mode: membership_mode
    :type membership_mode: CollectionDetailMembershipMode
    :param created_by_user: created_by_user, defaults to None
    :type created_by_user: CollectionCreator, optional
    :param shared_organization_count: shared_organization_count, defaults to None
    :type shared_organization_count: int, optional
    :param trial_count: trial_count
    :type trial_count: int
    :param permissions: permissions
    :type permissions: CollectionPermissions
    """

    id: str
    organization_id: str
    created_by: Optional[str]
    name: str
    description: str
    visibility: CollectionDetailVisibility
    created_at: str
    updated_at: str
    membership_mode: CollectionDetailMembershipMode
    created_by_user: Optional[CollectionCreator] = Field(default=None)
    shared_organization_count: Optional[int] = Field(default=None)
    trial_count: int
    permissions: CollectionPermissions
