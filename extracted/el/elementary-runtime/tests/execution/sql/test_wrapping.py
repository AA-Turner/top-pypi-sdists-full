import pytest

from elementary_runtime.execution.sql import (
    ELEMENTARY_CLOUD_TEST_ID,
    ELEMENTARY_TASK_ID,
    build_count,
    build_counted_sample,
    render_tags,
)
from elementary_runtime.protocol.limits import MAX_QUERY_TAG_LENGTH


def test_counted_sample_wraps_the_query() -> None:
    assert build_counted_sample(
        "select 1 as id",
        limit=101,
        tags={ELEMENTARY_CLOUD_TEST_ID: "test-sql-1"},
    ) == (
        "/* elementary_cloud_test_id: test-sql-1 */\n"
        "select *,\n"
        "       count(*) over () as elementary_row_count\n"
        "from (\n"
        "    select 1 as id\n"
        ") elementary_query\n"
        "limit 101"
    )


def test_counted_sample_strips_trailing_semicolon() -> None:
    assert build_counted_sample(
        "  select 1 as id;  \n",
        limit=5,
        tags={ELEMENTARY_CLOUD_TEST_ID: "preview"},
    ) == (
        "/* elementary_cloud_test_id: preview */\n"
        "select *,\n"
        "       count(*) over () as elementary_row_count\n"
        "from (\n"
        "    select 1 as id\n"
        ") elementary_query\n"
        "limit 5"
    )


def test_count_wraps_the_query() -> None:
    wrapped = build_count(
        "select 1 as id",
        tags={ELEMENTARY_CLOUD_TEST_ID: "test-sql-1"},
    )
    assert wrapped == (
        "/* elementary_cloud_test_id: test-sql-1 */\n"
        "select count(*)\n"
        "from (\n"
        "    select 1 as id\n"
        ") elementary_query"
    )


def test_trailing_comment_cannot_swallow_the_window() -> None:
    wrapped = build_counted_sample(
        "select 1 as id -- comment",
        limit=5,
        tags={ELEMENTARY_TASK_ID: "task-id"},
    )
    assert wrapped.endswith(") elementary_query\nlimit 5")
    assert "count(*) over () as elementary_row_count" in wrapped
    assert "-- comment\n" in wrapped


def test_both_tags_are_rendered() -> None:
    wrapped = build_count(
        "select 1",
        tags={
            ELEMENTARY_TASK_ID: "task-id",
            ELEMENTARY_CLOUD_TEST_ID: "cloud-test-id",
        },
    )
    assert wrapped.startswith(
        "/* elementary_task_id: task-id */\n"
        "/* elementary_cloud_test_id: cloud-test-id */\n"
    )


def test_tags_render_as_one_comment_per_line() -> None:
    assert render_tags(
        {ELEMENTARY_TASK_ID: "task-id", ELEMENTARY_CLOUD_TEST_ID: "cloud-test-id"}
    ) == (
        "/* elementary_task_id: task-id */\n"
        "/* elementary_cloud_test_id: cloud-test-id */"
    )


def test_tag_is_required() -> None:
    with pytest.raises(ValueError, match="at least one query tag"):
        build_count("select 1", tags={})


def test_tag_at_max_length_is_accepted() -> None:
    build_count("select 1", tags={ELEMENTARY_TASK_ID: "a" * MAX_QUERY_TAG_LENGTH})


@pytest.mark.parametrize(
    "value",
    ["", "bad tag", "test*/id", "a" * (MAX_QUERY_TAG_LENGTH + 1)],
)
def test_unsafe_tag_value_is_rejected(value: str) -> None:
    with pytest.raises(ValueError, match="unsupported characters"):
        build_count("select 1", tags={ELEMENTARY_TASK_ID: value})


def test_unsafe_tag_key_is_rejected() -> None:
    with pytest.raises(ValueError, match="unsupported characters"):
        build_count("select 1", tags={"bad key": "task-id"})
