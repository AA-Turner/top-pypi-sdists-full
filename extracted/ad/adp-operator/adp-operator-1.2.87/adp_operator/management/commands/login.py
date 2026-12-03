import json
import logging
from typing import Any, Optional

import requests

from adp_operator.management.commands.common import ADP_DIR, OPS_URI


logger = logging.getLogger(__name__)


def login_operator(
    username: Optional[str] = None,
    password: Optional[str] = None,
    system: Optional[str] = None,
) -> dict[str, Any]:
    logger.info("开始登录操作")
    response = requests.post(
        f"{OPS_URI}/login_operator/",
        headers={"Content-Type": "application/json"},
        json={"username": username, "password": password, "system": system},
    )
    response.raise_for_status()
    result = response.json()
    if not result.get("success"):
        raise RuntimeError(f"登录失败: {result.get('error', '未知错误')}")

    cookies = {}
    for cookie_item in response.headers.get("Set-Cookie", "").split(","):
        name_value = cookie_item.strip().split(";", 1)[0]
        if "=" in name_value:
            name, value = name_value.split("=", 1)
            cookies[name.strip()] = value

    ADP_DIR.mkdir(exist_ok=True, mode=0o700)
    with (ADP_DIR / "authorization").open("w", encoding="utf-8") as file:
        json.dump(cookies, file, indent=2, ensure_ascii=False)

    licence_data = result.get("licence", "")
    if licence_data:
        (ADP_DIR / "licence.adp").write_text(licence_data, encoding="utf-8")
    else:
        logger.warning("登录响应中没有licence数据")

    token_data = result.get("token", "")
    if token_data:
        (ADP_DIR / "token.adp").write_text(token_data, encoding="utf-8")
    else:
        logger.warning("登录响应中没有token数据")

    logger.info("登录成功: %s", result.get("username", "未知用户"))
    logger.info("凭证已保存到: %s", ADP_DIR)
    return result
