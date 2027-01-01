def normalize_mimetype(mimetype: str) -> str:
    """Strip parameters and normalize casing for mimetype comparisons."""
    return mimetype.split(";", 1)[0].strip().lower()
