"""UsageMeter.record の呼び出しごとの詳細 (reasoning_params・provider_model) の unit test。

DB 不要。duck-typed な DB で execute_query(query, params) を記録する。検証する契約:
  - 2 つのどちらかを渡すと 2 列を足した INSERT (reasoning_params は JSON の文字列を ::jsonb、provider_model は text)
  - 両方渡さないと従来の INSERT のまま (列の無い台帳・2 つを渡さない呼び手は今と同じ SQL)
  - {} は「渡していない」としてそのまま '{}'。dict でない値・空の名前は NULL
  - 既存の台帳への列追加は ensure_schema() の LEDGER_MIGRATIONS (冪等)。新しい台帳は LEDGER_DDL が持つ
"""
import asyncio
import json

from agenticstar_platform.metering.meter import (
    _INSERT_SQL,
    _INSERT_SQL_CALL_DETAIL,
    LEDGER_DDL,
    LEDGER_MIGRATIONS,
    UsageMeter,
)


class _DB:
    def __init__(self):
        self.calls = []

    async def execute_query(self, query, params):
        self.calls.append((query, params))
        return {"success": True, "data": []}

    def inserts(self):
        return [(q, p) for q, p in self.calls if "INSERT INTO llm_usage_ledger" in q]


def _record(**kw):
    db = _DB()
    asyncio.run(UsageMeter(db=db, cost_fn=lambda *a: 0.5).record(
        model="azure/gpt-5.5", usage={"input_tokens": 10, "output_tokens": 2}, **kw))
    return db.inserts()


def test_without_the_new_values_the_insert_is_unchanged():
    ((query, params),) = _record()
    assert query == _INSERT_SQL and len(params) == 21


def test_reasoning_params_and_provider_model_use_the_call_detail_insert():
    ((query, params),) = _record(reasoning_params={"reasoning": {"effort": "high"}, "reasoning_effort": "high"},
                                 provider_model="gpt-5.5-2026-08-01")
    assert query == _INSERT_SQL_CALL_DETAIL and len(params) == 23
    assert params[:21] == _record()[0][1]  # 前の 21 個は従来と同じ
    assert json.loads(params[21]) == {"reasoning": {"effort": "high"}, "reasoning_effort": "high"}
    assert params[22] == "gpt-5.5-2026-08-01"
    assert "$22::jsonb,$23" in query and query.count("$") == 23


def test_either_value_alone_uses_the_call_detail_insert():
    ((q1, p1),) = _record(reasoning_params={})
    assert q1 == _INSERT_SQL_CALL_DETAIL and p1[21] == "{}" and p1[22] is None  # {} = 渡していない
    ((q2, p2),) = _record(provider_model="claude-opus-5-5-20260601")
    assert q2 == _INSERT_SQL_CALL_DETAIL and p2[21] is None and p2[22] == "claude-opus-5-5-20260601"


def test_values_of_the_wrong_shape_are_stored_as_null():
    ((query, params),) = _record(reasoning_params="high", provider_model="")
    assert query == _INSERT_SQL_CALL_DETAIL and params[21] is None and params[22] is None


def test_reasoning_params_that_cannot_be_json_are_null_but_the_row_is_written():
    for bad in ({"reasoning_effort": float("nan")}, {"thinking": object()}, {"s": "a\x00b"}, {1: "x", "a": "y"}):
        ((query, params),) = _record(reasoning_params=bad, provider_model="m-1")
        assert query == _INSERT_SQL_CALL_DETAIL and params[21] is None and params[22] == "m-1"
        assert params[13:15] == (10, 2)  # トークン数は残る


def test_values_the_database_cannot_take_are_null_but_the_row_is_written():
    for rp_value, pm_value in (({"k": "\ud800"}, "m\x00-1"), ({"\ud800": 1}, "\udc00"), ({"a": 1j}, 7)):
        ((query, params),) = _record(reasoning_params=rp_value, provider_model=pm_value)
        assert query == _INSERT_SQL_CALL_DETAIL and params[21] is None and params[22] is None
        assert params[13:15] == (10, 2)


def test_a_recursion_error_while_serializing_drops_only_that_value(monkeypatch):
    """深すぎる入れ子 (Python の版によっては json.dumps が RecursionError) でも、その欄だけを捨てて行は書く。"""
    import agenticstar_platform.metering.meter as meter_mod

    def _deep(*_a, **_k):
        raise RecursionError("maximum recursion depth exceeded while encoding a JSON object")

    monkeypatch.setattr(meter_mod.json, "dumps", _deep)
    ((query, params),) = _record(reasoning_params={"n": {}}, provider_model="gpt-5.5-2026-08-01")
    assert query == _INSERT_SQL_CALL_DETAIL and params[21] is None and params[22] == "gpt-5.5-2026-08-01"


def test_a_literal_backslash_u0000_text_is_not_a_nul():
    ((_, params),) = _record(reasoning_params={"note": "\\u0000"})
    assert params[21] == '{"note": "\\\\u0000"}'


def test_new_ledgers_put_the_two_columns_after_currency_like_the_migration():
    ddl = LEDGER_DDL
    assert ddl.index("currency") < ddl.index("reasoning_params") < ddl.index("provider_model")


def test_non_ascii_reasoning_values_are_kept_as_text():
    ((_, params),) = _record(reasoning_params={"reasoning_effort": "高"})
    assert params[21] == '{"reasoning_effort": "高"}'


def test_new_tables_and_existing_tables_get_the_two_columns():
    assert "reasoning_params      jsonb" in LEDGER_DDL and "provider_model        text" in LEDGER_DDL
    assert LEDGER_MIGRATIONS[-2:] == (
        "ALTER TABLE llm_usage_ledger ADD COLUMN IF NOT EXISTS reasoning_params jsonb",
        "ALTER TABLE llm_usage_ledger ADD COLUMN IF NOT EXISTS provider_model text",
    )


def test_ensure_schema_adds_the_columns_idempotently():
    db = _DB()
    asyncio.run(UsageMeter(db=db).ensure_schema(with_rollup=False))
    run = [q for q, _ in db.calls]
    assert "ALTER TABLE llm_usage_ledger ADD COLUMN IF NOT EXISTS reasoning_params jsonb" in run
    assert "ALTER TABLE llm_usage_ledger ADD COLUMN IF NOT EXISTS provider_model text" in run


def test_a_failed_insert_with_the_new_values_is_swallowed_by_default():
    class _Down(_DB):
        async def execute_query(self, query, params):
            raise RuntimeError("column reasoning_params does not exist")

    cost = asyncio.run(UsageMeter(db=_Down(), cost_fn=lambda *a: 0.5).record(
        model="m", usage={"input_tokens": 1}, provider_model="x"))
    assert cost == 0.5  # fail_safe (既定) は呼び手を壊さない
