from typing import Any, Dict, List, Optional, Union, cast
from pydantic import Field, PrivateAttr, model_validator

from .base_model import AppwriteModel


class SsoSignInProvider(AppwriteModel):
    """
    SSOSignInProvider

    Attributes
    ----------
    id : str
        Identity provider ID, passed to `account.createSSOSession`.
    name : str
        Name of the identity provider, shown on the sign-in page.
    """

    id: str = Field(..., alias='$id')
    name: str = Field(..., alias='name')

    @model_validator(mode='before')
    @classmethod
    def _apply_defaults(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        data = dict(data)
        if '$id' not in data and 'id' not in data:
            data['$id'] = ''
        if 'name' not in data:
            data['name'] = ''
        return data
