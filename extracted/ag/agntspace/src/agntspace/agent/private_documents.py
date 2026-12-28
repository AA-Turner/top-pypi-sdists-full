"""Short, self-contained text documents for the device-only reader.

Parsers receive bytes, never a Vault path. The one-shot local process keeps
PDFium off server threads (PDFium isn't thread safe), drops all parser state
on exit and bounds runtime. It emits only a complete, validated text layer.
"""
from __future__ import annotations

import io
import posixpath
import re
import sys
import zipfile
from contextlib import closing
from pathlib import Path

MAX_TEXT_BYTES = 32 * 1024
MAX_SOURCE_BYTES = 8 * 1024 * 1024
_MAX_PAGES = 64
_MAX_MEMBERS = 512
_MAX_EXPANDED_BYTES = 16 * 1024 * 1024
_MAX_XML_BYTES = 4 * 1024 * 1024


def extract_text(data: bytes, extension: str) -> str:
    """No temp files, provider, OCR, index or fallback on any parse failure."""
    import subprocess
    from importlib.util import find_spec

    from agntspace.infra.process_flags import no_window_kwargs

    if not data or len(data) > MAX_SOURCE_BYTES or extension not in {".pdf", ".docx"}:
        raise ValueError
    # -I -S does not import profile/site hooks or use PYTHONPATH. Resolve
    # declared dependency locations here so user-site wheel installs work too.
    deps = ("pypdfium2", "pypdfium2_raw") if extension == ".pdf" else ("lxml",)
    roots = set()
    for package in deps:
        spec = find_spec(package)
        if not spec or not spec.origin:
            raise ValueError
        roots.add(str(Path(spec.origin).resolve().parent.parent))
    try:
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", __file__, extension, *sorted(roots)],
            input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=15,
            **no_window_kwargs(),
        )
    except (OSError, subprocess.SubprocessError):
        raise ValueError from None
    if result.returncode or not 0 < len(result.stdout) <= MAX_TEXT_BYTES:
        raise ValueError
    text = result.stdout.decode("utf-8")
    if not text.strip():
        raise ValueError
    return text


class _Text:
    """Enforce the existing UTF-8 budget including separators."""

    def __init__(self) -> None:
        self.data = bytearray()

    def add(self, text: str) -> None:
        if "\0" in text or "\ufffd" in text or len(text) > MAX_TEXT_BYTES:
            raise ValueError
        encoded = text.encode("utf-8")
        if len(self.data) + len(encoded) > MAX_TEXT_BYTES:
            raise ValueError
        self.data.extend(encoded)


def _pdf(data: bytes, output: _Text) -> None:
    import pypdfium2 as pdfium
    import pypdfium2.raw as api

    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        raise ValueError
    # No interactive content, linked actions or embedded files. No form
    # environment or renderer is initialized, even for an image-only page.
    if re.search(rb"/(?:OpenAction|AA|Launch|URI|GoToR|JavaScript|EmbeddedFiles|Encrypt)\b", data):
        raise ValueError
    with closing(pdfium.PdfDocument(data)) as doc:
        if (not 0 < len(doc) <= _MAX_PAGES
                or not api.FPDF_DocumentHasValidCrossReferenceTable(doc)
                or api.FPDF_GetSecurityHandlerRevision(doc) != -1
                or api.FPDF_GetFormType(doc) != api.FORMTYPE_NONE
                or api.FPDFDoc_GetAttachmentCount(doc)
                or api.FPDFDoc_GetJavaScriptActionCount(doc)):
            raise ValueError
        for index in range(len(doc)):
            with closing(doc[index]) as page:
                if api.FPDFPage_GetAnnotCount(page):
                    raise ValueError
                with closing(page.get_textpage()) as layer:
                    if not 0 < layer.count_chars() <= MAX_TEXT_BYTES:
                        raise ValueError
                    text = layer.get_text_bounded(errors="strict")
                    if not text.strip():
                        raise ValueError
                    if index:
                        output.add("\n\n")
                    output.add(text)


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
_TYPES = "{http://schemas.openxmlformats.org/package/2006/content-types}"
_MAIN = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
_UNSUPPORTED = {_W + name for name in (
    "altChunk", "fldSimple", "instrText", "object", "subDoc", "del", "moveFrom",
    "drawingCanvas", "hyperlink", "contentPart",
)}


def _relationships(root, name: str, parts: set[str]) -> None:
    if root.tag != _REL + "Relationships":
        raise ValueError
    base = posixpath.dirname(posixpath.dirname(name))
    main = False
    for rel in root:
        target = rel.get("Target", "")
        if (rel.tag != _REL + "Relationship" or not target or rel.get("TargetMode", "Internal") != "Internal"
                or ":" in target or "\\" in target or target.startswith("//")):
            raise ValueError
        resolved = posixpath.normpath(posixpath.join(base, target)).lstrip("/")
        if resolved not in parts:
            raise ValueError
        if name == "_rels/.rels" and rel.get("Type", "").endswith("/officeDocument"):
            if main or resolved != "word/document.xml":
                raise ValueError
            main = True
    if name == "_rels/.rels" and not main:
        raise ValueError


def _word_text(root, output: _Text) -> None:
    for node in root.iter():
        # Unsupported material must not be silently omitted or followed.
        if node.tag in _UNSUPPORTED:
            raise ValueError
        if node.tag == _W + "t":
            output.add(node.text or "")
        elif node.tag == _W + "tab":
            output.add("\t")
        elif node.tag in {_W + "br", _W + "cr"} or (node.tag == _W + "p" and output.data):
            output.add("\n")


def _docx(data: bytes, output: _Text) -> None:
    from agntspace.infra.safe_xml import lxml_fromstring_safely

    if not data.startswith(b"PK\x03\x04"):
        raise ValueError
    with zipfile.ZipFile(io.BytesIO(data)) as bundle:
        entries = bundle.infolist()
        parts = set(bundle.namelist())
        if (len(entries) > _MAX_MEMBERS or len({n.casefold() for n in parts}) != len(entries)
                or sum(item.file_size for item in entries) > _MAX_EXPANDED_BYTES
                or not {"[Content_Types].xml", "_rels/.rels", "word/document.xml"} <= parts):
            raise ValueError
        for entry in entries:
            name = entry.filename
            if (entry.flag_bits & 1 or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    or "\\" in name or name.startswith("/") or ".." in name.split("/")
                    or name.startswith(("word/embeddings/", "word/activeX/"))
                    or name.lower().endswith("vbaproject.bin")):
                raise ValueError
        # The body comes first regardless of ZIP order. Do not treat a logo
        # or a running header on a scanned document as readable body text.
        for name in sorted(parts, key=lambda n: (n != "word/document.xml", n)):
            if not name.lower().endswith((".xml", ".rels")):
                continue
            if bundle.getinfo(name).file_size > _MAX_XML_BYTES:
                raise ValueError
            root = lxml_fromstring_safely(bundle.read(name))
            if root.getroottree().docinfo.doctype:
                raise ValueError
            if name == "[Content_Types].xml":
                if not any(n.get("PartName") == "/word/document.xml" and n.get("ContentType") == _MAIN
                           for n in root.findall(_TYPES + "Override")):
                    raise ValueError
            elif name.lower().endswith(".rels"):
                _relationships(root, name, parts)
            elif name == "word/document.xml":
                body = root.find(_W + "body")
                if root.tag != _W + "document" or body is None:
                    raise ValueError
                _word_text(body, output)
                if not output.data.strip():
                    raise ValueError
            elif re.fullmatch(r"word/(?:(?:header|footer)\d+|footnotes|endnotes)\.xml", name):
                _word_text(root, output)


if __name__ == "__main__":
    # No document path, name, question or text in argv, logs or error output.
    # -I ignores PYTHONPATH. Prefer the XML helper shipped with this script
    # over any other AgntSpace installation in the dependency directories.
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    sys.path.extend(sys.argv[2:])
    try:
        data = sys.stdin.buffer.read(MAX_SOURCE_BYTES + 1)
        if not data or len(data) > MAX_SOURCE_BYTES:
            raise ValueError
        output = _Text()
        {".pdf": _pdf, ".docx": _docx}[sys.argv[1]](data, output)
        sys.stdout.buffer.write(output.data)
    except Exception:
        sys.exit(1)
