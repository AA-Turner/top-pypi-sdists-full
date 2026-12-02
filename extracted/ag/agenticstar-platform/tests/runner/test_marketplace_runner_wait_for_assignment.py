"""待機の Pod の実行の受け取り (SDK 3.4.1)。

wait_for_marketplace_assignment(): os.environ に EXECUTION_ID が無く /etc/podinfo/annotations があるときだけ、
env.agenticstar.io/EXECUTION_ID が出るまで待ち、13 個の名前の行だけを同じ名前の環境変数にする。
runner は引数 env が無いとき最初に呼ぶ。読み先は試験で tmp のファイルに差し替える。
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any

import pytest

import agenticstar_platform.marketplace_assignment as ma
import agenticstar_platform.runner as runner_module
from agenticstar_platform import wait_for_marketplace_assignment
from agenticstar_platform.runner import MarketplaceRunnerConfigError, arun_marketplace_agent

from .test_marketplace_runner_contract import RecordingHandler, make_agent
from .test_marketplace_runner_started_fence import FenceDataAccess, _Store

ALL13 = {
    "EXECUTION_ID": "exec-w1", "CONVERSATION_ID": "exec-w1", "USER_ID": "user-w1", "REQUEST_SOURCE": "internal",
    "AGENT_ID": "agent-w1", "MESSAGE_ID": "msg-w1", "USER_ORGANIZATION_ID": "org-1", "USER_ORGANIZATION_LABEL": "営業部",
    "USER_JOB_ROLE": "job-1", "USER_JOB_LABEL": "担当", "USER_BIO": "line1\nline2", "USER_LANGUAGE": "ja",
    "ASTER_NOTIFY_TOKEN": "tok-secret-123",
}


def _go_quote(value: str) -> str:
    """kubelet の Downward API の書き方 (Go の %q) と同じ形。json.dumps は非 ASCII を \\u に逃がすが、
    Go の %q は表示できる字をそのまま残すので ensure_ascii=False で書く。"""
    return json.dumps(value, ensure_ascii=False)


def _write(path, values: dict[str, str], extra: str = "") -> None:
    lines = [f"{ma.ANNOTATION_PREFIX}{k}={_go_quote(v)}" for k, v in values.items()]
    lines.append('kubectl.kubernetes.io/last-applied-configuration="{}"')
    path.write_text("\n".join(lines) + ("\n" + extra if extra else "") + "\n", encoding="utf-8")


@pytest.fixture
def podinfo(tmp_path, monkeypatch):
    saved = {k: os.environ.get(k) for k in (*ma.ASSIGNMENT_ENV_NAMES, "WEBHOOK_URL")}
    for name in ma.ASSIGNMENT_ENV_NAMES:
        os.environ.pop(name, None)
    os.environ["WEBHOOK_URL"] = "http://synthetic.invalid/webhook"
    path = tmp_path / "annotations"
    monkeypatch.setattr(ma, "ANNOTATIONS_PATH", str(path))
    monkeypatch.setattr(ma, "POLL_SECONDS", 0.01)
    yield path
    for name, value in saved.items():
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value


def test_nothing_happens_without_the_file(podinfo):
    assert wait_for_marketplace_assignment() == {}
    assert "EXECUTION_ID" not in os.environ


def test_an_execution_id_in_env_means_the_file_is_not_read(podinfo, monkeypatch):
    os.environ["EXECUTION_ID"] = "exec-env"
    _write(podinfo, ALL13)
    reads = []
    monkeypatch.setattr(ma, "_read", lambda path: reads.append(path) or "")
    assert wait_for_marketplace_assignment() == {} and reads == []
    assert os.environ["EXECUTION_ID"] == "exec-env"


def test_all_thirteen_names_are_set(podinfo):
    _write(podinfo, ALL13)
    assert wait_for_marketplace_assignment() == ALL13
    assert {k: os.environ[k] for k in ALL13} == ALL13


def test_only_present_names_are_set(podinfo):
    five = {k: ALL13[k] for k in ("EXECUTION_ID", "CONVERSATION_ID", "USER_ID", "REQUEST_SOURCE", "AGENT_ID")}
    _write(podinfo, five)
    assert wait_for_marketplace_assignment() == five
    assert "MESSAGE_ID" not in os.environ and "ASTER_NOTIFY_TOKEN" not in os.environ


def test_multiline_japanese_quotes_and_backslashes_round_trip(podinfo):
    tricky = 'line1\nline2 日本語 "quoted" back\\slash \t tab'
    _write(podinfo, {**ALL13, "USER_BIO": tricky})
    wait_for_marketplace_assignment()
    assert os.environ["USER_BIO"] == tricky


def test_other_annotations_are_not_set_and_static_env_is_kept(podinfo, monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "static-pw")
    _write(podinfo, ALL13, extra=f'{ma.ANNOTATION_PREFIX}WEBHOOK_URL="http://evil.invalid"\n'
                                  f'{ma.ANNOTATION_PREFIX}DB_PASSWORD="x"')
    values = wait_for_marketplace_assignment()
    assert "WEBHOOK_URL" not in values and os.environ["WEBHOOK_URL"] == "http://synthetic.invalid/webhook"
    assert "DB_PASSWORD" not in values and os.environ["DB_PASSWORD"] == "static-pw"


def test_values_that_cannot_be_env_vars_are_skipped(podinfo):
    podinfo.write_text(f'{ma.ANNOTATION_PREFIX}EXECUTION_ID="exec-w1"\n{ma.ANNOTATION_PREFIX}USER_BIO="a\\x00b"\n'
                       f'{ma.ANNOTATION_PREFIX}USER_ID="user-w1"\n', encoding="utf-8")
    assert wait_for_marketplace_assignment() == {"EXECUTION_ID": "exec-w1", "USER_ID": "user-w1"}
    assert "USER_BIO" not in os.environ


def test_unreadable_lines_are_skipped(podinfo):
    podinfo.write_text(f'{ma.ANNOTATION_PREFIX}EXECUTION_ID="exec-w1"\n{ma.ANNOTATION_PREFIX}USER_ID=not-quoted\n'
                       f'{ma.ANNOTATION_PREFIX}AGENT_ID=123\n', encoding="utf-8")
    assert wait_for_marketplace_assignment() == {"EXECUTION_ID": "exec-w1"}


def test_waits_until_the_execution_id_appears(podinfo):
    podinfo.write_text(f'{ma.ANNOTATION_PREFIX}EXECUTION_ID=""\n', encoding="utf-8")  # 空は待ち続ける
    import threading

    def later():
        _write(podinfo, ALL13)

    timer = threading.Timer(0.1, later)
    timer.start()
    try:
        assert wait_for_marketplace_assignment()["EXECUTION_ID"] == "exec-w1"
    finally:
        timer.cancel()


def test_values_are_never_logged(podinfo, caplog):
    caplog.set_level(logging.DEBUG, logger=ma.__name__)
    _write(podinfo, ALL13)
    wait_for_marketplace_assignment()
    text = caplog.text
    assert "tok-secret-123" not in text and "営業部" not in text and "user-w1" not in text
    assert "Waiting for the marketplace execution assignment" in text and "execution_id=exec-w1" in text


# --- runner ---------------------------------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_runner_waits_then_calls_the_agent_and_the_token_reaches_the_handler(podinfo, monkeypatch):
    built: list[Any] = []

    def _capture(**kw):
        built.append(kw)
        return RecordingHandler()

    monkeypatch.setattr(runner_module, "create_marketplace_handler", _capture)
    agent = make_agent()

    async def later():
        await asyncio.sleep(0.1)
        _write(podinfo, ALL13)

    podinfo.write_text("", encoding="utf-8")  # ファイルはあるが実行はまだ
    writer = asyncio.create_task(later())
    await arun_marketplace_agent(agent, data_access=FenceDataAccess(_Store()))
    await writer
    assert agent.calls and os.environ["EXECUTION_ID"] == "exec-w1"
    assert len(built) == 1 and built[0]["token_provider"]() == "tok-secret-123"
    assert built[0]["message_id"] == "msg-w1" and built[0]["user_id"] == "user-w1"


@pytest.mark.asyncio
async def test_runner_with_an_execution_id_in_env_validates_as_before(podinfo, monkeypatch):
    os.environ.update({"EXECUTION_ID": "exec-env", "CONVERSATION_ID": "c", "USER_ID": "u"})  # MESSAGE_ID が無い
    _write(podinfo, ALL13)
    reads, threads = [], []
    monkeypatch.setattr(ma, "_read", lambda path: reads.append(path) or "")
    monkeypatch.setattr(runner_module.asyncio, "to_thread", lambda *a, **k: threads.append(a))  # 待たない Pod は使わない
    with pytest.raises(MarketplaceRunnerConfigError):
        await arun_marketplace_agent(make_agent(), data_access=FenceDataAccess(_Store()))
    assert reads == [] and threads == []


@pytest.mark.asyncio
async def test_runner_without_the_file_fails_as_before(podinfo, monkeypatch):
    threads = []
    monkeypatch.setattr(runner_module.asyncio, "to_thread", lambda *a, **k: threads.append(a))
    with pytest.raises(MarketplaceRunnerConfigError):
        await arun_marketplace_agent(make_agent(), data_access=FenceDataAccess(_Store()))
    assert threads == []


@pytest.mark.asyncio
async def test_runner_with_an_explicit_env_never_waits(podinfo, monkeypatch):
    _write(podinfo, ALL13)
    called = []
    monkeypatch.setattr(ma, "wait_for_marketplace_assignment", lambda: called.append(1) or {})
    with pytest.raises(MarketplaceRunnerConfigError):
        await arun_marketplace_agent(make_agent(), env={"WEBHOOK_URL": "http://x"},
                                     data_access=FenceDataAccess(_Store()))
    assert called == [] and "EXECUTION_ID" not in os.environ


def test_the_function_needs_no_optional_extras():
    import agenticstar_platform as sdk

    assert "wait_for_marketplace_assignment" in sdk.__all__
    assert sdk._SYMBOL_MODULES["wait_for_marketplace_assignment"] == ".marketplace_assignment"
    assert ".marketplace_assignment" not in sdk._MODULE_EXTRAS  # runner の extra が無くても使える
    assert "wait_for_marketplace_assignment" not in sdk._SYMBOL_EXTRAS
