import json

import pytest
from isolate.logger import IsolateLogger
from isolate.logs import LogLevel, LogSource


@pytest.fixture
def log_labels():
    return {
        "foo": "$MYENVVAR1",
        "bar": "$MYENVVAR2",
        "baz": "baz",
        "qux": "$NOTTHERE",
    }


def test_logger_with_env_expanded(log_labels, monkeypatch):
    monkeypatch.setenv("MYENVVAR1", "myenvvar1")
    monkeypatch.setenv("MYENVVAR2", "myenvvar2")
    logger = IsolateLogger.with_env_expanded(log_labels)
    assert logger.log_labels == {
        "foo": "myenvvar1",
        "bar": "myenvvar2",
        "baz": "baz",
        "qux": "$NOTTHERE",
    }


def test_logger_from_env(log_labels, monkeypatch):
    monkeypatch.setenv("MYENVVAR1", "myenvvar1")
    monkeypatch.setenv("MYENVVAR2", "myenvvar2")
    monkeypatch.setenv("ISOLATE_LOG_LABELS", json.dumps(log_labels))
    logger = IsolateLogger.from_env()
    assert logger.log_labels == {
        "foo": "myenvvar1",
        "bar": "myenvvar2",
        "baz": "baz",
        "qux": "$NOTTHERE",
    }


def test_logger_direct(log_labels):
    logger = IsolateLogger(log_labels=log_labels)
    # should not do env expansion
    assert logger.log_labels == log_labels


def test_logger_line_labels_cannot_override_platform_labels(capsys):
    logger = IsolateLogger(log_labels={"fal_env": "prod", "fal_app": "real"})
    logger.log(
        LogLevel.INFO,
        "hello",
        LogSource.USER,
        line_labels={
            "fal_env": "spoofed",
            "fal_app": "spoofed",
            "logged_at": "2020-01-01T00:00:00+00:00",
            "isolate_source": "BUILDER",
            "level": "ERROR",
            "message": "spoofed",
            "custom": "ok",
        },
    )
    record = json.loads(capsys.readouterr().out)
    assert record["fal_env"] == "prod"
    assert record["fal_app"] == "real"
    assert record["logged_at"] != "2020-01-01T00:00:00+00:00"
    assert record["isolate_source"] == "USER"
    # Apps such as cinder ingress set `level` on purpose; it is not attribution.
    assert record["level"] == "ERROR"
    assert record["message"] == "hello"
    assert record["custom"] == "ok"
