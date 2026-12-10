from typing import Any, Dict, List, Optional, Union, cast
from pydantic import Field, PrivateAttr, model_validator

from .base_model import AppwriteModel


class SandboxPort(AppwriteModel):
    """
    Sandbox port

    Attributes
    ----------
    port : float
        TCP port something in the sandbox listens on.
    url : str
        Public preview URL of the port. It carries its own token, separate from the sandbox URL, so sharing it never grants access to commands in the sandbox. Empty where the region serves no previews.
    """

    port: float = Field(..., alias='port')
    url: str = Field(..., alias='url')

    @model_validator(mode='before')
    @classmethod
    def _apply_defaults(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data

        data = dict(data)
        if 'port' not in data:
            data['port'] = 0
        if 'url' not in data:
            data['url'] = ''
        return data
