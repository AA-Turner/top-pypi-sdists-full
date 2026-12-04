from __future__ import annotations
import typing
from typing import List
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel
from .collection_recipient import CollectionRecipient

CollectionAccessVisibility = typing.Union[
    typing.Literal["public", "private"], typing.Any
]

CollectionAccessRecipientScope = typing.Union[typing.Literal["all", "own"], typing.Any]


class CollectionAccess(BaseModel):
    """CollectionAccess

    :param collection_id: collection_id
    :type collection_id: str
    :param visibility: visibility
    :type visibility: CollectionAccessVisibility
    :param organizations: organizations
    :type organizations: List[CollectionRecipient]
    :param recipient_scope: recipient_scope, defaults to None
    :type recipient_scope: CollectionAccessRecipientScope, optional
    """

    collection_id: str
    visibility: CollectionAccessVisibility
    organizations: List[CollectionRecipient]
    recipient_scope: Optional[CollectionAccessRecipientScope] = Field(default=None)
