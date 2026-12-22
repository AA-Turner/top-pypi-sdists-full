from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from .utils.base_model import BaseModel


class UnpublishedPackageVersion(BaseModel):
    """UnpublishedPackageVersion

    :param revision: revision
    :type revision: int
    :param version: version
    :type version: str
    """

    revision: int
    version: str
