from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel


class PackageResourcePermissions(BaseModel):
    """PackageResourcePermissions

    :param can_read: can_read
    :type can_read: bool
    :param can_run: can_run
    :type can_run: bool
    :param can_manage_access: can_manage_access
    :type can_manage_access: bool
    :param can_manage_versions: can_manage_versions
    :type can_manage_versions: bool
    :param can_manage_leaderboards: can_manage_leaderboards
    :type can_manage_leaderboards: bool
    """

    can_read: bool
    can_run: bool
    can_manage_access: bool
    can_manage_versions: bool
    can_manage_leaderboards: bool
