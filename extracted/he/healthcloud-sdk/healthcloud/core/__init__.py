"""Typed Core API client and its separate OpenAPI model namespace."""

from healthcloud.models.openapi_generated.core_api import models

from .client import HealthCloudApiClient, HealthCloudApiError

__all__ = ["HealthCloudApiClient", "HealthCloudApiError", "models"]
