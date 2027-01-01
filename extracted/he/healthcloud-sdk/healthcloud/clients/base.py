from __future__ import annotations

from typing import Any, TypeVar

from ..http import APIClient
from ..models.base import ApiModel, to_api_dict

T = TypeVar("T", bound=ApiModel)


class TypedClient(APIClient):
    @staticmethod
    def body(value: ApiModel | dict[str, Any] | None) -> dict[str, Any] | None:
        if value is None:
            return None
        return to_api_dict(value)

    @staticmethod
    def model(model: type[T], value: Any) -> T | None:
        """Decode an object, preserving absence and already-decoded instances."""
        if value is None:
            return None
        if isinstance(value, model):
            return value
        if isinstance(value, dict):
            return model.from_dict(value)
        raise ValueError(f"expected a JSON object for {model.__name__}")
