"""
AGENTICSTAR Platform SDK - Marketplace assignment (SDK 3.4.1+)

Marketplace の待機台数を 1 以上にした Agent の Pod は、実行が決まる前から起動して待っている。
実行ごとの値（EXECUTION_ID など）は環境変数ではなく、Pod の annotation
``env.agenticstar.io/<名前>`` として executor が渡し、Downward API の
``/etc/podinfo/annotations`` に現れる。``wait_for_marketplace_assignment()`` はそれを待ち、
同じ名前の環境変数に入れる。

- ``os.environ`` に ``EXECUTION_ID`` がある（今までどおり env で渡された Pod・ローカル）か、
  ``/etc/podinfo/annotations`` が無いときは、何もせずに返す
- 待つ間はほかに何もしない（DB にもつながない）。待つ時間に上限は無い（待機の Pod は pool から
  消されれば Pod ごと終わる）
- 入れるのは決まった 13 個の名前だけ（Agent 登録の静的な env を上書きしない）
- ファイルの中身と値はログに出さない（完了の知らせのトークンが入る）
"""

from __future__ import annotations

import ast
import logging
import os
import time

logger = logging.getLogger(__name__)

#: Downward API の annotation のファイル（executor が全部の Agent の template に付ける予約の場所）
ANNOTATIONS_PATH = "/etc/podinfo/annotations"
#: 実行ごとの値の annotation の接頭
ANNOTATION_PREFIX = "env.agenticstar.io/"
#: 読み直す間隔（秒）
POLL_SECONDS = 1.0
#: executor が渡す実行ごとの値の名前（これ以外の annotation は環境変数にしない）
ASSIGNMENT_ENV_NAMES = (
    "EXECUTION_ID",
    "CONVERSATION_ID",
    "USER_ID",
    "REQUEST_SOURCE",
    "AGENT_ID",
    "MESSAGE_ID",
    "USER_ORGANIZATION_ID",
    "USER_ORGANIZATION_LABEL",
    "USER_JOB_ROLE",
    "USER_JOB_LABEL",
    "USER_BIO",
    "USER_LANGUAGE",
    "ASTER_NOTIFY_TOKEN",
)


def _parse(content: str) -> dict[str, str]:
    """annotation のファイルの中身から、13 個の名前に当たる値だけを返す。

    行の形は kubelet の ``key="値"``（値は Go の ``%q``。複数行の値は ``\\n`` になって 1 行）。
    値を戻せない行は読み飛ばす。
    """
    values: dict[str, str] = {}
    for line in content.splitlines():
        key, sep, raw = line.partition("=")
        if not sep or not key.startswith(ANNOTATION_PREFIX):
            continue
        name = key[len(ANNOTATION_PREFIX):]
        if name not in ASSIGNMENT_ENV_NAMES:
            continue
        try:
            value = ast.literal_eval(raw)
        except (ValueError, SyntaxError, MemoryError, RecursionError):
            continue
        if isinstance(value, str) and _env_ok(value):
            values[name] = value
    return values


def _env_ok(value: str) -> bool:
    """環境変数に入れられる値か (NUL・符号化できない字を含む行は読み飛ばす)。"""
    if "\x00" in value:
        return False
    try:
        os.fsencode(value)
    except UnicodeError:
        return False
    return True


def assignment_pending() -> bool:
    """待つ必要があるか: ``os.environ`` に ``EXECUTION_ID`` が無く (空の値も「ある」)、annotation のファイルがある。"""
    return "EXECUTION_ID" not in os.environ and os.path.isfile(ANNOTATIONS_PATH)


def _read(path: str) -> str | None:
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def wait_for_marketplace_assignment() -> dict[str, str]:
    """実行が決まるまで待ち、実行ごとの値を環境変数に入れる（待機の Pod 用。SDK 3.4.1+）。

    ``os.environ`` に ``EXECUTION_ID`` が無く、``/etc/podinfo/annotations`` があるときだけ、そのファイルを
    1 秒ごとに読み、``env.agenticstar.io/EXECUTION_ID`` が空でない行が出るまで待つ。出たら、13 個の名前
    （``ASSIGNMENT_ENV_NAMES``）に当たる行だけを同じ名前の環境変数として ``os.environ`` に入れる。

    ``run_marketplace_agent`` / ``arun_marketplace_agent`` は引数 ``env`` が無いとき最初に呼ぶ。runner を
    呼ぶ前に実行の値を読むコードと、runner に ``env`` を組み立てて渡すコードは、先にこれを呼ぶ。

    Returns:
        環境変数に入れた名前と値（何もしなかったときは空の dict）
    """
    # EXECUTION_ID を持つ Pod（空の値を含む）は今までどおり env だけで検証する
    if not assignment_pending():
        return {}
    logger.info("Waiting for the marketplace execution assignment")
    while True:
        content = _read(ANNOTATIONS_PATH)
        values = _parse(content) if content else {}
        if values.get("EXECUTION_ID"):
            for name, value in values.items():
                os.environ[name] = value
            logger.info("Received the marketplace execution assignment (execution_id=%s)", values["EXECUTION_ID"])
            return values
        time.sleep(POLL_SECONDS)


__all__ = ["wait_for_marketplace_assignment", "ASSIGNMENT_ENV_NAMES", "ANNOTATIONS_PATH"]
