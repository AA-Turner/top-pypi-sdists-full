"""The product-analytics catalogs (events.json, surfaces.json) and their checked loaders, and the mark on email links."""

from .analytics import (
    CATALOG_PATH,
    SURFACE_CATALOG_PATH,
    CatalogError,
    CatalogEvent,
    CatalogGroup,
    CatalogSurface,
    EventCatalog,
    Runtime,
    SurfaceCatalog,
)
from .email_link import EMAIL_LINKS_PATH, FROM_EMAIL

__all__ = [
    "CATALOG_PATH",
    "EMAIL_LINKS_PATH",
    "FROM_EMAIL",
    "SURFACE_CATALOG_PATH",
    "CatalogError",
    "CatalogEvent",
    "CatalogGroup",
    "CatalogSurface",
    "EventCatalog",
    "Runtime",
    "SurfaceCatalog",
]
