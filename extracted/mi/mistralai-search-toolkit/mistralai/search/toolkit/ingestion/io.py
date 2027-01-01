import json
from pathlib import Path

from structlog import get_logger

from mistralai.search.toolkit.common.io import create_safe_filename
from mistralai.search.toolkit.document import DocumentChunk

logger = get_logger(__name__)


def save_chunks_to_jsonl(chunks: list[DocumentChunk], jsonl_path: Path, append: bool = True) -> bool:
    """Save chunks to a JSONL file"""

    try:
        chunks_file = jsonl_path.parent / create_safe_filename(Path(jsonl_path.name))
        chunks_file.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if append else "w"
        with open(chunks_file, mode, encoding="utf-8") as f:
            for chunk in chunks:
                json.dump(chunk.model_dump(), f, default=str, ensure_ascii=False)
                f.write("\n")
        return True
    except Exception as e:
        raise ValueError(f"Failed to save chunks to {jsonl_path}: {e}")


def load_chunks_from_jsonl(jsonl_path: Path) -> list[DocumentChunk]:
    """Load all chunks from a JSONL file"""

    chunks_file = jsonl_path.parent / create_safe_filename(Path(jsonl_path.name))
    if not chunks_file.exists():
        raise FileNotFoundError(f"JSONL file not found: {jsonl_path}")

    chunks = []
    try:
        with open(chunks_file, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue

                try:
                    chunk_data = json.loads(line)
                    chunk = DocumentChunk.model_validate(chunk_data)
                    chunks.append(chunk)
                except Exception as e:
                    raise ValueError(f"Failed to parse chunk on line {line_num} in {jsonl_path}: {e}")

        return chunks
    except Exception as e:
        raise ValueError(f"Failed to load chunks from {jsonl_path}: {e}")
