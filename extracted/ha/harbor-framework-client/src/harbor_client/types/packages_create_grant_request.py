from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel


class PackagesCreateGrantRequest(BaseModel):
    """PackagesCreateGrantRequest

    :param organization_id: organization_id
    :type organization_id: str
    :param expires_at: expires_at, defaults to None
    :type expires_at: Any, optional
    :param confirm_non_member_organization: confirm_non_member_organization, defaults to None
    :type confirm_non_member_organization: bool, optional
    :param dry_run: dry_run, defaults to None
    :type dry_run: bool, optional
    """

    organization_id: str
    expires_at: Optional[Any] = Field(default=None)
    confirm_non_member_organization: Optional[bool] = Field(default=None)
    dry_run: Optional[bool] = Field(default=None)
