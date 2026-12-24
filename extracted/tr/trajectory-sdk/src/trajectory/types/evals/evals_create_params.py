# File generated from our OpenAPI spec by Spotless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Literal, TypedDict

from trajectory.types.run_options_param import RunOptionsParam


class EvalsCreateParams(TypedDict, total=False):
  preset: Literal["single_turn", "long_horizon_agentic"] | None
  """
  Training preset; explicit options override its defaults.
  """
  bench_id: str | None
  """
  Benchmark ID; use instead of agent_name and benchmark_name.
  """
  spec_id: str | None
  """
  Spec ID; use instead of project_name and spec_name.
  """
  agent_name: str | None
  """
  Use with benchmark_name to select its latest benchmark version.
  """
  project_name: str | None
  """
  Use with spec_name to select its latest spec version.
  """
  benchmark_name: str | None
  """
  Use with agent_name to select the latest benchmark version.
  """
  spec_name: str | None
  """
  Use with project_name to select the latest spec version.
  """
  bypass_ownership: bool
  """
  Allow a supplied agent to differ from the benchmark owner within the same organization; run
  attribution uses the benchmark owner.
  """
  agent_id: str | None
  """
  Optional agent for ownership checks; not a benchmark selector.
  """
  project_id: str | None
  """
  Optional project for ownership checks; not a spec selector.
  """
  base_model_slug: (
    Literal[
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
    | None
  )
  """
  Registered base model; mutually exclusive with deployment_id.
  """
  options: RunOptionsParam | None
  """
  Run settings; omission, null, and an empty object preserve defaults.
  """
  parent_checkpoint_id: str | None
  """
  Checkpoint to resume training from or evaluate; must match the selected base model. Checkpoint
  evaluations inherit supported token and turn limits from the source training run unless the
  evaluation overrides them.
  """
  display_name: str | None
  deployment_id: str | None
  """
  Evaluate the exact hosted checkpoint and pool of a ready deployment.
  """
  task_split: Literal["test", "train", "all"]
  """
  Evaluate test tasks by default; train selects train tasks and all selects both.
  """
