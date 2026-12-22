from __future__ import annotations
from pydantic import Field
from typing import Optional
from typing import Any
from typing import Union
from .utils.base_model import BaseModel


class PackagesUpdateShareLinkRequest(BaseModel):
    """PackagesUpdateShareLinkRequest

    :param expires_at: expires_at
    :type expires_at: Any
    """

    expires_at: Optional[Any]
