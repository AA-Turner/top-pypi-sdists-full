"""将工作流和 C2C 的配置字段转换为算子构造参数。"""

import inspect
import logging
import os
import threading
from typing import Any

from adp_operator.core.llm_config import configure_llm_init


logger = logging.getLogger(__name__)
_vlm_api_key_lock = threading.Lock()
_prompt_lock = threading.Lock()


def _first(value: Any) -> Any:
    return value[0] if isinstance(value, list) and value else value


def configure_operator_init(init: dict[str, Any]) -> None:
    configure_llm_init(init)
    configure_vlm_init(init)
    configure_embedding_init(init)
    configure_allowed_prompts_init(init)
    configure_db_init(init)


def configure_vlm_init(init: dict[str, Any]) -> None:
    if not init.pop("use_vlm", False):
        return

    model = _first(init.pop("vlm_model_name", None))
    if not model:
        raise ValueError("use_vlm requires vlm_model_name")
    api_key = init.pop("api_key", None)
    api_url = init.pop("api_url", None) or os.getenv("VLM_API_URL") or os.getenv("API_URL", "")
    api_url = api_url.split("/chat/completions")[0].rstrip("/") + "/v1"

    from dataflow.serving import APIVLMServing_openai

    if api_key:
        with _vlm_api_key_lock:
            os.environ["VLM_API_KEY"] = str(api_key)
            init["vlm_serving"] = APIVLMServing_openai(
                api_url=api_url, key_name_of_api_key="VLM_API_KEY", model_name=model
            )
    else:
        init["vlm_serving"] = APIVLMServing_openai(
            api_url=api_url, key_name_of_api_key="DF_API_KEY", model_name=model
        )

    for key in ("vlm_model_name", "api_key", "api_url", "user_model_name"):
        init.pop(key, None)


def configure_embedding_init(init: dict[str, Any]) -> None:
    if not init.pop("need_embedding", False):
        return

    from dataflow.serving import APILLMServing_request

    init["embedding_serving"] = APILLMServing_request(
        api_url=os.getenv("EMBEDDING_API_URL"),
        key_name_of_api_key="EMBEDDING_API_KEY",
        model_name=os.getenv("EMBEDDING_MODEL_NAME"),
        max_workers=int(os.getenv("EMBEDDING_MAX_WORKERS", 100)),
    )
    logger.info("embedding_serving configured with api_url: %s", os.getenv("EMBEDDING_API_URL"))


def configure_allowed_prompts_init(init: dict[str, Any]) -> None:
    if "allowed_prompts" not in init:
        return

    allowed_prompts = init.pop("allowed_prompts")
    logger.info("检测到 allowed_prompts 字段: %s", allowed_prompts)
    if not isinstance(allowed_prompts, list) or not allowed_prompts:
        logger.info("allowed_prompts 为空或格式不正确，已被移除")
        return

    selected = allowed_prompts[0]
    if isinstance(selected, dict):
        prompt_name = selected.get("label", selected.get("value", ""))
    else:
        prompt_name = selected
    if "." in prompt_name:
        prompt_name = prompt_name.split(".")[-1]
    if not prompt_name:
        return

    from adp_operator.core.operator_utils import lazyload_prompt_name

    with _prompt_lock:
        prompt_cls = lazyload_prompt_name(prompt_name)
        if prompt_cls is None:
            raise ValueError(f"提示词模板 '{prompt_name}' 未在 PROMPT_REGISTRY 中注册")

        operator_lang = init.get("lang")
        try:
            supports_lang = "lang" in inspect.signature(prompt_cls.__init__).parameters
        except Exception as error:
            logger.warning("无法获取提示词模板 %s 的签名: %s", prompt_name, error)
            supports_lang = False
        if operator_lang is not None and supports_lang:
            init["prompt_template"] = prompt_cls(lang=operator_lang)
        else:
            if operator_lang and not supports_lang:
                logger.warning("提示词模板 %s 不支持 lang 参数，使用默认值", prompt_name)
            init["prompt_template"] = prompt_cls()


def configure_db_init(init: dict[str, Any]) -> None:
    if not init.pop("need_db", False):
        return

    from dataflow.utils.text2sql.database_manager import DatabaseManager

    init["database_manager"] = DatabaseManager(
        db_type="sqlite", config={"root_path": os.getenv("DB_ROOT_PATH")}
    )
