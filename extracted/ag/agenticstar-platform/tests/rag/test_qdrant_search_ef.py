"""ef を渡さない検索は、件数に比例した小さい値ではなく Qdrant の既定 (ef_construct) で探すこと。"""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

pytest.importorskip("qdrant_client")

from agenticstar_platform.rag.qdrant_manager import QdrantManager  # noqa: E402


@pytest.mark.parametrize("kwargs, expected", [({}, None), ({"ef": 0}, None), ({"ef": 64}, 64)])
def test_hnsw_ef(kwargs, expected):
    manager = QdrantManager.__new__(QdrantManager)
    manager.config = SimpleNamespace(collection_name="c", distance="cosine")
    manager.client = MagicMock()
    manager.client.query_points.return_value.points = []
    manager.embedding_generator = SimpleNamespace(generate=AsyncMock(return_value=[0.1]))
    manager.collection_name = "c"
    manager._initialized = True
    result = asyncio.run(manager.search("q", limit=5, **kwargs))
    assert result["success"], result
    assert manager.client.query_points.call_args.kwargs["search_params"].hnsw_ef == expected
