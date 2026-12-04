"""将请求中的 LLM 配置转换为算子构造参数。"""

import os
import threading
from typing import Any


_api_key_lock = threading.Lock()


def configure_llm_init(init: dict[str, Any]) -> None:
    if not init.pop("use_llm", False):
        return

    model = init.pop("user_model_name", None)
    if isinstance(model, list):
        model = model[0] if model else None
    if not model:
        raise ValueError("use_llm requires user_model_name")

    api_key = init.pop("api_key", None)
    api_url = init.pop("api_url", None) or os.getenv("USER_API_URL")

    from dataflow.serving import APILLMServing_request

    kwargs = {
        "api_url": api_url,
        "model_name": model,
        "max_workers": int(os.getenv("MAX_WORKERS", 100)),
        # 上层生成算子负责结构校验重试；网络超时不能在 Serving 内重复等待。
        "max_retries": 1,
    }
    if api_key:
        # APILLMServing_request 在构造时从环境变量读取密钥；锁住写入和构造。
        with _api_key_lock:
            os.environ["USER_API_KEY"] = str(api_key)
            init["llm_serving"] = APILLMServing_request(
                key_name_of_api_key="USER_API_KEY", **kwargs
            )
    else:
        init["llm_serving"] = APILLMServing_request(**kwargs)
