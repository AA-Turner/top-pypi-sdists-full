"""
Legacy Office format extractor using PyMuPDF Pro conversion.

Supports: .doc, .ppt, .hwp, .hwpx
(Note: .xls is handled separately by SpreadsheetExtractor)

This extractor converts legacy Office documents to PDF using PyMuPDF Pro,
then delegates to an OCR extractor for text extraction.
"""

from pathlib import Path
from typing import override

from structlog import get_logger

from mistralai.search.toolkit.context import IngestContext
from mistralai.search.toolkit.document import Document
from mistralai.search.toolkit.ingestion import File
from mistralai.search.toolkit.ingestion.errors import UnparseableDocumentError, UnsupportedContentError
from mistralai.search.toolkit.ingestion.extractors.base import DocumentExtractor
from mistralai.search.toolkit.ingestion.extractors.pymupdf_pro import ensure_initialized

logger = get_logger(__name__)

# File type mappings for legacy Office formats supported by PyMuPDF Pro
# Note: xls is NOT included - it's handled by SpreadsheetExtractor
LEGACY_OFFICE_FILETYPES: dict[str, str] = {
    "doc": "doc",
    "ppt": "ppt",
    "hwp": "hwp",
    "hwpx": "hwpx",
}


def convert_to_pdf(file_bytes: bytes, extension: str) -> tuple[bytes, int]:
    """
    Convert legacy Office document bytes to PDF using PyMuPDF Pro.

    Args:
        file_bytes: Raw bytes of the legacy Office document
        extension: File extension (without dot, lowercase)

    Returns:
        Tuple of (PDF bytes, number of pages)

    Raises:
        ValueError: If the extension is not supported
        RuntimeError: If conversion fails
    """
    ensure_initialized()

    filetype = LEGACY_OFFICE_FILETYPES.get(extension.lower())
    if filetype is None:
        raise UnsupportedContentError(f"Unsupported legacy Office extension: {extension}")

    import pymupdf

    doc = None
    try:
        doc = pymupdf.open(stream=file_bytes, filetype=filetype)
        num_pages = doc.page_count
        pdf_bytes = doc.convert_to_pdf()
        logger.info(
            "Converted legacy office document to PDF: extension=%s, num_pages=%s, pdf_size=%s",
            extension,
            num_pages,
            len(pdf_bytes),
        )
        return pdf_bytes, num_pages
    except Exception as exc:
        raise UnparseableDocumentError(f"Failed to convert {extension} to PDF: {exc}") from exc
    finally:
        if doc is not None:
            doc.close()


class LegacyOfficeExtractor(DocumentExtractor):
    """
    Extractor for legacy Office formats (.doc, .ppt, .hwp, .hwpx).

    Converts documents to PDF using PyMuPDF Pro, then delegates to an OCR
    extractor for content extraction.

    Args:
        ocr_extractor: Extractor for the converted PDF. Usually
            :class:`MistralOCRExtractor`, but any :class:`DocumentExtractor` is
            accepted so a deployment with no route to the Mistral API can supply
            a self-hosted engine. Only ``extract`` is called on it, and it always
            receives a freshly converted PDF with ``raw`` populated.
        pymupdf_license_key: Optional PyMuPDF Pro license key
    """

    def __init__(
        self,
        ocr_extractor: DocumentExtractor,
        *,
        pymupdf_license_key: str | None = None,
    ):
        super().__init__()
        try:
            import pymupdf  # noqa: F401
        except ImportError:
            raise ImportError(
                "PyMuPDF is required for LegacyOfficeExtractor. "
                "Install it with: uv add 'mistralai-search-toolkit[extractor-pymupdf]'"
            ) from None
        self._ocr_extractor = ocr_extractor
        self._license_key = pymupdf_license_key
        ensure_initialized(pymupdf_license_key)

    @override
    async def extract(self, file: File, context: IngestContext = IngestContext()) -> Document:
        """
        Extract content from a legacy Office document.

        1. Converts the legacy Office document to PDF using PyMuPDF Pro
        2. Creates a new File with PDF bytes
        3. Delegates to the OCR extractor for extraction
        """
        extension = self._get_extension(file)
        if extension not in LEGACY_OFFICE_FILETYPES:
            raise UnsupportedContentError(
                f"LegacyOfficeExtractor does not support extension '{extension}'. "
                f"Supported: {list(LEGACY_OFFICE_FILETYPES.keys())}"
            )

        logger.info(
            "Converting legacy Office document to PDF: filename=%s, extension=%s",
            file.name,
            extension,
        )

        pdf_bytes, num_pages = convert_to_pdf(file.raw, extension)

        logger.info(
            "Legacy Office document converted: original=%s, pages=%s, pdf_size=%s",
            file.name,
            num_pages,
            len(pdf_bytes),
        )

        pdf_name = Path(file.name).stem + ".pdf"
        pdf_file = File(
            path=file.path,
            name=pdf_name,
            raw=pdf_bytes,
        )

        return await self._ocr_extractor.extract(pdf_file, context=context)

    @staticmethod
    def _get_extension(file: File) -> str:
        """Extract lowercase extension from file name or path."""
        suffix = Path(file.name).suffix or Path(file.path).suffix
        return suffix.lstrip(".").lower()


__all__ = [
    "LegacyOfficeExtractor",
    "LEGACY_OFFICE_FILETYPES",
    "convert_to_pdf",
]
