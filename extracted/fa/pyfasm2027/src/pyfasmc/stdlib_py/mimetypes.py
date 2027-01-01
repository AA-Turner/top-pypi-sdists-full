"""Pure-FASM compiled `mimetypes` stdlib module (IANA/RFC extension map)."""

from __future__ import annotations

_TYPES_MAP: dict[str, str] = {
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".csv": "text/csv",
    ".tsv": "text/tab-separated-values",
    ".html": "text/html",
    ".htm": "text/html",
    ".css": "text/css",
    ".js": "text/javascript",
    ".mjs": "text/javascript",
    ".json": "application/json",
    ".xml": "application/xml",
    ".yaml": "application/x-yaml",
    ".yml": "application/x-yaml",
    ".toml": "application/toml",
    ".py": "text/x-python",
    ".c": "text/x-c",
    ".h": "text/x-c",
    ".cpp": "text/x-c++src",
    ".rs": "text/rust",
    ".go": "text/x-go",
    ".sql": "application/sql",
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
    ".ico": "image/vnd.microsoft.icon",
    ".svg": "image/svg+xml",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".flac": "audio/flac",
    ".m4a": "audio/mp4",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".avi": "video/x-msvideo",
    ".mkv": "video/x-matroska",
    ".mov": "video/quicktime",
    ".zip": "application/zip",
    ".tar": "application/x-tar",
    ".gz": "application/gzip",
    ".tgz": "application/x-tar",
    ".bz2": "application/x-bzip2",
    ".xz": "application/x-xz",
    ".7z": "application/x-7z-compressed",
    ".wasm": "application/wasm",
    ".bin": "application/octet-stream",
    ".exe": "application/vnd.microsoft.portable-executable",
    ".dll": "application/vnd.microsoft.portable-executable",
    ".doc": "application/msword",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xls": "application/vnd.ms-excel",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".ppt": "application/vnd.ms-powerpoint",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
}

_ENCODINGS_MAP: dict[str, str] = {
    ".gz": "gzip",
    ".bz2": "bzip2",
    ".xz": "xz",
    ".br": "br",
    ".Z": "compress",
}


def add_type(mime_type: str, ext: str, strict: bool = True) -> None:
    """Register or override a MIME type mapping for `ext` (e.g. `.foo`)."""
    _st: bool = strict
    norm_ext: str = ext.lower()
    if len(norm_ext) > 0 and not norm_ext.startswith("."):
        norm_ext = "." + norm_ext
    _TYPES_MAP[norm_ext] = mime_type


def guess_type(url: str, strict: bool = True) -> tuple[str, str]:
    """Return `(mime_type, encoding)` guessed from `url` (empty strings if unknown)."""
    _st: bool = strict
    clean: str = url
    q_pos: int = clean.find("?")
    if q_pos >= 0:
        clean = clean[:q_pos]
    h_pos: int = clean.find("#")
    if h_pos >= 0:
        clean = clean[:h_pos]
    slash_pos: int = clean.rfind("/")
    bslash_pos: int = clean.rfind("\\")
    sep_pos: int = slash_pos if slash_pos >= bslash_pos else bslash_pos
    base: str = clean[sep_pos + 1 :] if sep_pos >= 0 else clean
    enc: str = ""
    dot: int = base.rfind(".")
    if dot <= 0:
        return ("", "")
    ext: str = base[dot:]
    if ext in _ENCODINGS_MAP:
        enc = _ENCODINGS_MAP[ext]
        base = base[:dot]
        dot = base.rfind(".")
        if dot <= 0:
            return ("", enc)
        ext = base[dot:]
    elif ext.lower() == ".tgz":
        return ("application/x-tar", "gzip")
    elif ext.lower() == ".tbz2" or ext.lower() == ".tbz":
        return ("application/x-tar", "bzip2")
    elif ext.lower() == ".txz":
        return ("application/x-tar", "xz")
    low_ext: str = ext.lower()
    if low_ext in _TYPES_MAP:
        return (_TYPES_MAP[low_ext], enc)
    return ("", enc)


def guess_extension(mime_type: str, strict: bool = True) -> str:
    """Return the first registered file extension matching `mime_type`, or `""`."""
    _st: bool = strict
    target: str = mime_type.lower()
    for ext, mtype in _TYPES_MAP.items():
        if mtype.lower() == target:
            return ext
    return ""
