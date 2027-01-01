import json
from pathlib import Path
from typing import Any


def create_safe_filename(doc_path: Path) -> str:
    """Create a safe filename from a document path."""
    return str(doc_path).replace("/", "_").replace("\\", "_").replace(":", "_")


def read_jsonl_line(jsonl_path: Path) -> dict[str, Any] | None:
    """Read and parse a single line from a JSONL file."""
    with open(jsonl_path, "r", encoding="utf-8") as f:
        line = f.readline().strip()
        if not line:
            return None
        result: dict[str, Any] = json.loads(line)
        return result


def find_pdf_files(path: Path | str) -> list[Path]:
    """Find all PDF files in the given path.
    If path is a file, return it.
    If path is a directory, recursively find all PDF files.
    """
    path_obj = Path(path)

    if not path_obj.exists():
        raise FileNotFoundError(f"Path does not exist: {path}")

    if path_obj.is_file():
        return [path_obj]
    elif path_obj.is_dir():
        # recursively find all PDF files
        pdf_files = list(path_obj.rglob("*.pdf"))
        return pdf_files if pdf_files else []
    else:
        raise ValueError(f"Path is neither a file nor a directory: {path}")
