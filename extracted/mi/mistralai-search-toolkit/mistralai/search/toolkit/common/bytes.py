from typing import BinaryIO

BlobLike = bytes | bytearray | memoryview | BinaryIO


def blob_to_bytes(blob: BlobLike) -> bytes:
    """Normalize different blob inputs to raw bytes."""
    if isinstance(blob, (bytes, bytearray)):
        return bytes(blob)
    if isinstance(blob, memoryview):
        return blob.tobytes()

    data = blob.read()
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("Blob readers must return bytes-like content")

    return bytes(data)
