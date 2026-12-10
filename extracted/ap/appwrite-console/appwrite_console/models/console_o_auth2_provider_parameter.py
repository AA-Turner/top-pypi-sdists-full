from typing import Any, Dict, List, Optional, Union, cast
from pydantic import Field, PrivateAttr, model_validator

from .base_model import AppwriteModel
from ..enums.console_o_auth2_provider_parameter_type import ConsoleOAuth2ProviderParameterType


class ConsoleOAuth2ProviderParameter(AppwriteModel):
    """
    Console OAuth2 Provider Parameter

    Attributes
    ----------
    id : str
        Parameter ID. Maps to the request body field used by the project OAuth2 update endpoint (e.g. `clientId`, `appKey`, `tenant`).
    name : str
        Verbose, user-facing parameter name as shown in the provider&#039;s own dashboard. Includes alternate names when the provider exposes more than one.
    example : str
        Example value for this parameter.
    hint : str
        Optional hint for this parameter, typically calling out a common wrong value. Empty string when no hint is set.
    type : ConsoleOAuth2ProviderParameterType
        Value type the project OAuth2 update endpoint accepts for this parameter: `string`, `integer`, `boolean` or `array`.
    values : List[Any]
        Allowed values for this parameter, or for each item when `type` is `array`. Empty when any value is accepted.
    max : float
        Maximum number of items accepted when `type` is `array`. 0 when there is no limit.
    """

    id: str = Field(..., alias='$id')
    name: str = Field(..., alias='name')
    example: str = Field(..., alias='example')
    hint: str = Field(..., alias='hint')
    type: ConsoleOAuth2ProviderParameterType = Field(..., alias='type')
    values: List[Any] = Field(..., alias='values')
    max: float = Field(..., alias='max')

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
        if 'example' not in data:
            data['example'] = ''
        if 'hint' not in data:
            data['hint'] = ''
        if 'type' not in data:
            data['type'] = 'string'
        if 'values' not in data:
            data['values'] = []
        if 'max' not in data:
            data['max'] = 0
        return data
