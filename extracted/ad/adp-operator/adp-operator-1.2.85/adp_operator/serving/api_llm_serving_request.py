import json
import os
import re
import time
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from requests.adapters import HTTPAdapter
from tqdm import tqdm

from adp_operator.core import LLMServingABC
from adp_operator.logger import get_logger


class APILLMServing_request(LLMServingABC):
    """通过 OpenAI 兼容 HTTP API 提供 LLMServingABC 能力。"""

    def start_serving(self) -> None:
        self.logger.info("APILLMServing_request: no local service to start.")

    def __init__(
        self,
        api_url: str = "https://api.openai.com/v1/chat/completions",
        key_name_of_api_key: str = "DF_API_KEY",
        model_name: str = "gpt-4o",
        temperature: float = 0.0,
        max_workers: int = 10,
        max_retries: int = 5,
        connect_timeout: float = 10.0,
        read_timeout: float = 120.0,
        **configs: dict,
    ):
        self.api_url = api_url
        self.model_name = model_name
        self.max_workers = max_workers
        self.max_retries = max_retries
        self.timeout = (connect_timeout, read_timeout)

        if "timeout" in configs:
            warnings.warn(
                "The `timeout` parameter is deprecated. Please use "
                "`connect_timeout` and `read_timeout` instead.",
                DeprecationWarning,
            )
            self.timeout = (connect_timeout, configs.pop("timeout"))

        self.configs = configs
        self.configs.update({"temperature": temperature})
        self.logger = get_logger()

        self.api_key = os.environ.get(key_name_of_api_key)
        if self.api_key is None:
            error_msg = (
                f"Lack of `{key_name_of_api_key}` in environment variables. "
                f"Please set `{key_name_of_api_key}` as your api-key to {api_url} "
                "before using APILLMServing_request."
            )
            self.logger.error(error_msg)
            raise ValueError(error_msg)

        self.session = requests.Session()
        adapter = HTTPAdapter(
            pool_connections=self.max_workers,
            pool_maxsize=self.max_workers,
            max_retries=0,
            pool_block=True,
        )
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": "Apifox/1.0.0 (https://apifox.com)",
        }

    def format_response(self, response: dict, is_embedding: bool = False):
        if is_embedding:
            return response.get("data", [{}])[0].get("embedding", [])

        message = response.get("choices", [{}])[0].get("message", {})
        content = message.get("content", "")
        if re.search(
            r"<think>.*?</think>.*?<answer>.*?</answer>", content, re.DOTALL
        ):
            return content

        reasoning_content = message.get("reasoning_content")
        if reasoning_content:
            return f"<think>{reasoning_content}</think>\n<answer>{content}</answer>"
        return content

    def _api_chat_with_id(
        self,
        id: int,
        payload,
        model: str,
        is_embedding: bool = False,
        json_schema: dict = None,
    ):
        start = time.time()
        try:
            if is_embedding:
                request_payload = {"model": model, "input": payload}
            elif json_schema is None:
                request_payload = {"model": model, "messages": payload}
            else:
                request_payload = {
                    "model": model,
                    "messages": payload,
                    "response_format": {
                        "type": "json_schema",
                        "json_schema": {
                            "name": "custom_response",
                            "strict": True,
                            "schema": json_schema,
                        },
                    },
                }

            request_payload.update(self.configs)
            response = self.session.post(
                self.api_url,
                headers=self.headers,
                data=json.dumps(request_payload),
                timeout=self.timeout,
            )
            cost = time.time() - start
            if response.status_code == 200:
                return id, self.format_response(response.json(), is_embedding)

            self.logger.error(
                "API request failed id=%s status=%s cost=%.2fs body=%s",
                id,
                response.status_code,
                cost,
                response.text[:500],
            )
            return id, None
        except requests.exceptions.ConnectTimeout as exc:
            cost = time.time() - start
            self.logger.error("API connect timeout (id=%s) cost=%.2fs: %s", id, cost, exc)
            raise RuntimeError(
                f"Cannot connect to LLM server (connect timeout): {exc}"
            ) from exc
        except requests.exceptions.ReadTimeout as exc:
            cost = time.time() - start
            warnings.warn(
                f"API read timeout (id={id}) cost={cost:.2f}s: {exc}",
                RuntimeWarning,
            )
            return id, None
        except requests.exceptions.Timeout as exc:
            cost = time.time() - start
            warnings.warn(
                f"API timeout (id={id}) cost={cost:.2f}s: {exc}", RuntimeWarning
            )
            return id, None
        except requests.exceptions.ConnectionError as exc:
            cost = time.time() - start
            message = str(exc).lower()
            if "read timed out" in message:
                warnings.warn(
                    f"API read timeout (id={id}) cost={cost:.2f}s: {exc}",
                    RuntimeWarning,
                )
                return id, None
            if "connect timeout" in message or (
                "timed out" in message and "connect" in message
            ):
                self.logger.error(
                    "API connect timeout (id=%s) cost=%.2fs: %s", id, cost, exc
                )
                raise RuntimeError(
                    f"Cannot connect to LLM server (connect timeout): {exc}"
                ) from exc
            self.logger.error(
                "API connection error (id=%s) cost=%.2fs: %s", id, cost, exc
            )
            raise RuntimeError(f"Cannot connect to LLM server: {exc}") from exc
        except Exception as exc:
            cost = time.time() - start
            self.logger.exception(
                "API request error (id=%s) cost=%.2fs: %s", id, cost, exc
            )
            return id, None

    def _api_chat_id_retry(
        self,
        id,
        payload,
        model,
        is_embedding: bool = False,
        json_schema: dict = None,
    ):
        for retry_index in range(self.max_retries):
            response_id, response = self._api_chat_with_id(
                id, payload, model, is_embedding, json_schema
            )
            if response is not None:
                return response_id, response
            time.sleep(2**retry_index)
        return id, None

    def _run_threadpool(self, task_args_list: list[dict], desc: str) -> list:
        responses = [None] * len(task_args_list)
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = [
                executor.submit(self._api_chat_id_retry, **task_args)
                for task_args in task_args_list
            ]
            for future in tqdm(as_completed(futures), total=len(futures), desc=desc):
                try:
                    response_id, response = future.result()
                    responses[response_id] = response
                except Exception:
                    self.logger.exception("Worker crashed unexpectedly in threadpool")
        return responses

    def generate_from_input(
        self,
        user_inputs: list[str],
        system_prompt: str = "You are a helpful assistant",
        json_schema: dict = None,
    ) -> list[str]:
        task_args_list = [
            {
                "id": index,
                "payload": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": question},
                ],
                "model": self.model_name,
                "json_schema": json_schema,
            }
            for index, question in enumerate(user_inputs)
        ]
        return self._run_threadpool(
            task_args_list, desc="Generating responses from prompts......"
        )

    def generate_from_conversations(
        self, conversations: list[list[dict]]
    ) -> list[str]:
        task_args_list = [
            {"id": index, "payload": dialogue, "model": self.model_name}
            for index, dialogue in enumerate(conversations)
        ]
        return self._run_threadpool(
            task_args_list, desc="Generating responses from conversations......"
        )

    def generate_embedding_from_input(self, texts: list[str]) -> list[list[float]]:
        task_args_list = [
            {
                "id": index,
                "payload": text,
                "model": self.model_name,
                "is_embedding": True,
            }
            for index, text in enumerate(texts)
        ]
        return self._run_threadpool(
            task_args_list, desc="Generating embedding......"
        )

    def cleanup(self) -> None:
        self.logger.info("Cleaning up resources in APILLMServing_request")
        if hasattr(self, "session") and self.session:
            try:
                self.session.close()
            except Exception:
                self.logger.exception("Failed to close requests session")
