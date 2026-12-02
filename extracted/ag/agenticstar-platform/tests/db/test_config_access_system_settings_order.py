"""ConfigAccess.get_system_settings は連結順序 (priority) の昇順で返す (3.4 10 §14.1 の 188)。

呼び手は返った順に共通の指示をつなぐので、executor (!656) と cli-api (llm_proxy) と同じく
管理コンソールの連結順序の昇順で並べる。全体 (organization_id IS NULL) の行だけを読むのは今のまま。
"""

import pytest

from agenticstar_platform.db.config_access import ConfigAccess


class FakeDB:
    """execute_query に渡った文を控え、渡された行をそのままの順で返す最小の代わり (SQL は実行しない)。"""

    def __init__(self, rows):
        self.rows = rows
        self.queries = []

    async def execute_query(self, query, params=()):
        self.queries.append(query)
        return {"success": True, "data": list(self.rows)}


@pytest.mark.asyncio
async def test_system_settings_query_orders_by_priority_asc():
    db = FakeDB([{"user_prompt": "b", "guardrail_text": "", "is_active": True, "priority": 2}])
    result = await ConfigAccess(db).get_system_settings()

    assert result["success"] is True
    query = " ".join(db.queries[0].split())
    assert "WHERE organization_id IS NULL AND is_active = true" in query
    assert query.endswith("ORDER BY priority ASC")


@pytest.mark.asyncio
async def test_system_settings_returns_rows_in_db_order():
    # 並べるのは DB (ORDER BY) で、SDK は受け取った順と値を変えない (Python 側で並べ直さない)
    rows = [
        {"user_prompt": "late", "guardrail_text": "g1", "is_active": True, "priority": 5},
        {"user_prompt": "early", "guardrail_text": "", "is_active": True, "priority": 1},
        {"user_prompt": "none", "guardrail_text": "", "is_active": True, "priority": None},
    ]
    result = await ConfigAccess(FakeDB(rows)).get_system_settings()

    assert result["data"] == rows
