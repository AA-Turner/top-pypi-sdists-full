import json
from pathlib import Path

from mistralai.search.toolkit.evals.models import EvaluationDataset, EvaluationQuery


def load_dataset_from_jsonl(
    file_path: str | Path,
    name: str | None = None,
    description: str | None = None,
    head: int | None = None,
) -> EvaluationDataset:
    """
    Load evaluation dataset from JSONL file.

    Expected JSONL format:
    {"query": "What is machine learning?", "relevant_ids": ["id1", "id2"], "metadata": {...}}
    {"query": "How does neural networks work?", "relevant_ids": ["id3", "id4"], "metadata": {...}}

    Alternative format with relevant ID proxies:
    {"query": "What is machine learning?",
     "relevant_reference_ids": ["page_1_doc.pdf", "page_2_doc.pdf"],
     "metadata": {...}}

    Args:
        file_path: Path to the JSONL file
        name: Optional name for the dataset
        description: Optional description for the dataset
        head: If set, only load the first N queries from the file

    Returns:
        EvaluationDataset object
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    queries = []

    with open(file_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            try:
                data = json.loads(line)

                if "query" not in data:
                    raise ValueError(f"Missing 'query' field in line {line_num}")

                if "relevant_ids" not in data and "relevant_reference_ids" not in data:
                    raise ValueError(f"Missing 'relevant_ids' or 'relevant_reference_ids' field in line {line_num}")

                query = EvaluationQuery(
                    query=data["query"],
                    relevant_ids=data.get("relevant_ids", []),
                    relevant_reference_ids=data.get("relevant_reference_ids"),
                    metadata=data.get("metadata", {}),
                )
                queries.append(query)

                if head is not None and len(queries) >= head:
                    break

            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON in line {line_num}: {e}")
            except Exception as e:
                raise ValueError(f"Error processing line {line_num}: {e}")

    if not queries:
        raise ValueError("No valid queries found in dataset file")

    return EvaluationDataset(queries=queries, name=name or file_path.stem, description=description)


def create_batches(samples: list[EvaluationQuery], batch_size: int) -> list[list[EvaluationQuery]]:
    """
    Split queries into batches.

    Args:
        queries: List of queries to batch
        batch_size: Size of each batch

    Returns:
        List of batches (each batch is a list of queries)
    """
    batches = []
    for i in range(0, len(samples), batch_size):
        batch = samples[i : i + batch_size]
        batches.append(batch)
    return batches
