import re
import textwrap
from collections.abc import Mapping

from elementary_runtime.protocol.base import QUERY_TAG_PATTERN
from elementary_runtime.protocol.limits import MAX_QUERY_TAG_LENGTH

ELEMENTARY_TASK_ID = "elementary_task_id"
ELEMENTARY_CLOUD_TEST_ID = "elementary_cloud_test_id"
ELEMENTARY_ROW_COUNT = "elementary_row_count"

_SUBQUERY_ALIAS = "elementary_query"
_TAG_PATTERN = re.compile(
    QUERY_TAG_PATTERN.replace("*", f"{{0,{MAX_QUERY_TAG_LENGTH - 1}}}")
)


def build_counted_sample(sql: str, *, limit: int, tags: Mapping[str, str]) -> str:
    stripped_sql = _strip_sql(sql)
    return textwrap.dedent(f"""
        {render_tags(tags)}
        select *,
               count(*) over () as {ELEMENTARY_ROW_COUNT}
        from (
            {stripped_sql}
        ) {_SUBQUERY_ALIAS}
        limit {limit}
    """).strip()


def build_count(sql: str, *, tags: Mapping[str, str]) -> str:
    stripped_sql = _strip_sql(sql)
    return textwrap.dedent(f"""
        {render_tags(tags)}
        select count(*)
        from (
            {stripped_sql}
        ) {_SUBQUERY_ALIAS}
    """).strip()


def render_tags(tags: Mapping[str, str]) -> str:
    if not tags:
        raise ValueError("at least one query tag is required")
    comments: list[str] = []
    for key, value in tags.items():
        _validate_tag(key)
        _validate_tag(value)
        comments.append(f"/* {key}: {value} */")
    return "\n".join(comments)


def _validate_tag(value: str) -> None:
    if _TAG_PATTERN.fullmatch(value) is None:
        raise ValueError("query tag contains unsupported characters")


def _strip_sql(sql: str) -> str:
    return sql.strip().rstrip(";").strip()
