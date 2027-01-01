"""
PyMuPDF Pro initialization module.

This module handles the initialization of PyMuPDF Pro, which extends PyMuPDF
with support for legacy Office file formats (.doc, .ppt, .hwp/.hwpx).

Usage:
    Import this module early in the application lifecycle to enable PyMuPDF Pro features.
    The unlock() function should be called once at application startup.

Note:
    Without a license key, PyMuPDF Pro functionality is limited to the first 3 pages
    of any document. Set PYMUPDF_PRO_LICENSE_KEY environment variable for full access.
"""

import os

from structlog import get_logger

logger = get_logger(__name__)

_initialized = False


def unlock(license_key: str | None = None) -> bool:
    """
    Unlock PyMuPDF Pro features.

    Args:
        license_key: License key for full functionality.
                    If not provided, will try PYMUPDF_PRO_LICENSE_KEY env var.
                    Returns False if no key is available.

    Returns:
        True if unlock was successful, False otherwise.
    """
    global _initialized

    if _initialized:
        logger.debug("PyMuPDF Pro already initialized")
        return True

    key = license_key or os.environ.get("PYMUPDF_PRO_LICENSE_KEY")
    if not key:
        logger.debug("PyMuPDF Pro not initialized: no license key provided (DOC, PPT, HWP/HWPX will not be supported)")
        return False

    try:
        import pymupdf.pro

        pymupdf.pro.unlock(key)
        logger.info("PyMuPDF Pro unlocked with license key")
        _initialized = True
        return True
    except Exception as e:
        logger.error("Failed to unlock PyMuPDF Pro: %s", e)
        return False


def is_initialized() -> bool:
    """Check if PyMuPDF Pro has been initialized."""
    return _initialized


def ensure_initialized(license_key: str | None = None) -> None:
    """Ensure PyMuPDF Pro is initialized, raising if it fails."""
    if not _initialized and not unlock(license_key):
        raise RuntimeError("Failed to initialize PyMuPDF Pro")
