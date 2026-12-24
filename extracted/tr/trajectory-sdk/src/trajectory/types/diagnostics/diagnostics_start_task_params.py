# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Literal, Required, TypedDict

from trajectory.types.run_options_param import RunOptionsParam


class DiagnosticsStartTaskParams(TypedDict, total=False):
  bench_id: Required[str]
  base_model_slug: Literal[
    "meta-models/Muse-Glimmer-30B",
    "meta-models/Muse-Spark-1.2-816B-A42B-NVFP4-open",
    "typesafe/jev-1.14",
    "google/gemini-decision-1",
    "google/gemini-decision-2",
    "baseten/joey-1",
    "baseten/elephant-1",
    "baseten/mammoth-1",
    "baseten/groundhog-1",
    "baseten/bison-1",
    "thinkingmachines/Inkling-2-Small",
    "thinkingmachines/Inkling-2-Mini",
    "deepseek-ai/DeepSeek-V4.1-Flash",
    "thinkingmachines/Inkling-Small",
    "Qwen/Qwen3.5-4B",
    "Qwen/Qwen3.5-9B",
    "Qwen/Qwen3.5-397B-A17B",
    "Qwen/Qwen3.6-35B-A3B",
    "Qwen/Qwen4-35B-A3B",
    "Qwen/Qwen3.8-27B",
    "nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16",
    "nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-BF16",
    "nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16",
    "nvidia/NVIDIA-Nemotron-3.5-Super-120B-A12B-BF16",
    "openai/gpt-6.1-sol",
    "openai/gpt-6-luna",
    "openai/gpt-6-sol",
    "openai/gpt-6-astra",
    "openai/gpt-5.6-sol",
    "openai/gpt-5.6-luna",
    "anthropic/claude-opus-5.5",
    "anthropic/claude-sonnet-5.5",
    "openai/gpt-5-mini",
    "openai/gpt-5.4-mini",
    "openai/gpt-5.5",
    "anthropic/claude-sonnet-4.6",
    "google/gemini-3.1-pro-preview",
    "z-ai/glm-5.3",
    "z-ai/glm-5.3-flash",
    "moonshotai/kimi-k3",
  ]
  options: RunOptionsParam | None
  """
  Evaluation settings, as for createEvalRun, such as reasoning_effort and
  max_output_tokens_per_turn; the diagnostic sets its own sample counts.
  """
