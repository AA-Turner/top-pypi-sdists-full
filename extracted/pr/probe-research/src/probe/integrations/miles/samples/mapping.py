"""One Miles `Sample` as a generator part for `run.samples.log` (RL plan §6.1 W15): its key, task,
provenance (weight-version spans, scorers), reward, result facts, engine stats and per-token arrays.
Reads by duck typing: upstream `radixark/miles@bb18e6ab7811` and the July fork both fit."""

from __future__ import annotations

import functools
import hashlib
import importlib
import json
import logging
import math
import os
import socket
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from probe.generated.samples import MESSAGE_FIELDS, CaptureField, TurnsSource
from probe.integrations.miles.samples.context_limit import ContextLimits
from probe.integrations.miles.samples.messages import MESSAGES, MESSAGES_KEY
from probe.integrations.miles.samples.tokenizer import get_decode
from probe.sdk.run.samples import to_failure_reason, to_sampling_settings
from probe.sdk.run.samples.dataset_row import PROMPT_KEY_PREFIX
from probe.sdk.run.samples.rollout import add_reply_usage, build_decoded_turns, build_turns
from probe.sdk.run.samples.tokens import count_tokens

from ...task_label import TASK_ID_FIELD, get_dataset_name, get_task_label

log = logging.getLogger(__name__)

#: The generation phases a weight-version span stands for (`types.py:24-42`: `prefill_spans`, `spans`).
PREFILL, DECODE = "prefill", "decode"
#: Miles `Sample.Status` (`utils/types.py:236-245`) as a finish reason, and the error behind a broken one.
FINISH_OF_STATUS = {"completed": "stop", "truncated": "length", "aborted": "abort", "failed": "error"}
ERROR_OF_STATUS = {"aborted": "engine_abort", "failed": "unknown"}
#: Error reasons an agent function may name itself in `metadata["error_reason"]` (`SampleErrorReason`).
ERROR_REASONS = frozenset(
    {"engine_abort", "sandbox", "verifier", "reward_fn", "timeout", "oom", "network", "tool_backend", "unknown"}
)
#: The step a train sample's group began under, stamped by its live try (`../live/`): its group and fully async step.
SCHEDULED_STEP_KEY = "probe_scheduled_step"
#: The task key its live try started under (`../live/`): a sample Miles aborted before its agent named the task (a copy
#: of its input, `agentic_tool_call.py:124-131`) keeps it, not a prompt hash (12-16 run 3ec64418, episode 992:1).
START_TASK_KEY = "probe_task_key"
#: How the sample was sampled (`SamplingSettings`), stamped by its live try (`../live/`) or the Harbor agent function.
SAMPLING_KEY = "probe_sampling"
#: The checker's reason a Harbor trial failed (`verifier/reason.txt`), stamped by the Harbor agent function.
FAILURE_REASON_KEY = "probe_failure_reason"
#: The Harbor trial's explaining exception (`<Type>: <message>`), stamped by the Harbor agent function.
EXCEPTION_KEY = "probe_exception"
#: The generate functions that keep messages (`arguments.py:500`: single_turn is Miles' default, and keeps none).
SINGLE_TURN = "miles.rollout.generate_hub.single_turn.generate"
MULTI_TURN = "miles.rollout.generate_hub.multi_turn.generate"
AGENTIC_TOOL_CALL = "miles.rollout.generate_hub.agentic_tool_call.generate"
#: The fields a structured reply holds: each call's id and arguments, each result's link, the reasoning apart.
REPLY_FIELDS = (CaptureField.TOOL_CALL_IDS, CaptureField.TOOL_CALL_ARGUMENTS, CaptureField.TOOL_RESULT_LINKS,
                CaptureField.REASONING)
#: What Miles cannot give a sample (`plan(unsupported=)`), and why.
ONE_REPLY = ("Miles' single_turn generate function sends one prompt and keeps the reply as text: it records no "
             "messages, runs no tools, and keeps no reasoning apart from the text")
OTHER_GENERATE = ("Probe reads a sample's messages only from Miles' multi_turn and agentic_tool_call generate "
                  "functions; this run generates with {path}")
NO_MESSAGES = ("Miles keeps a sample's messages only with --save-debug-trajectory-data; without it a sample holds its "
               "token ids and text")
TEXT_REPLIES = ("Miles' multi_turn keeps each reply as text: its tool calls stay inside the text, and each result's "
                "tool_call_id is one Miles made up, linked to no call")
CHILD_PROCESS = "agent functions run in a child process Probe has no context in, so a tool's files cannot reach its sample"
IN_GENERATE = ("Miles runs tools inside its generate function (multi_turn's execute_tool_calls, an inline agent "
               "function), where Probe opens no rollout context: a tool's files cannot reach its sample")
#: Why a Miles run's samples hold no GPU readings, when Probe knows up front (`gpu_readings`; DESIGN.md "GPU").
GPU_LEGACY = ("MILES_USE_LEGACY_ROLLOUT_V1=1 runs Miles' legacy rollout, whose model calls go out without Probe's "
              "wraps, so no GPU readings come back with them")
GPU_LIVE_OFF = ("PROBE_MILES_LIVE=0 turns off Probe's rollout wraps, which carry each model call's GPU readings back "
                "to its sample")
GPU_EXTERNAL = ("this run's engines were not launched by the run (external engine addresses, a custom engine "
                "provider, or a deploy that does not deploy its own engines), so Probe is not inside them to read "
                "their GPUs")
GPU_BYPASS = ("this run's generate function ({path}) sends its model calls without Miles' post or session server, so "
              "no GPU readings come back with them")
#: Deploy components that start their own engines (`DeployComponent.deploys_own_inference_engines`,
#: `utils/workers/types.py:29-30`).
ENGINE_DEPLOYS = frozenset({"all", "inference"})
_MISSING = object()
#: The fork's args field the driver publishes its registered verifiers environment's sample labels on (`miles.py`).
ENVIRONMENT_ARG = "probe_environment"


def read_environment_labels(args: Any) -> dict[str, str]:
    """The labels the driver published after registering the job's verifiers environment (`ENVIRONMENT_ARG`, the
    server's spelling). Upstream's frozen args carry none: then the name and version that registration sent, read
    from the same `VERIFIERS_CONFIG` (`read_config_labels`); none without the CLI package or a config."""
    published = getattr(args, ENVIRONMENT_ARG, None)
    if isinstance(published, Mapping):
        return {str(name): str(value) for name, value in published.items() if value}
    try:
        from probe.connectors.verifiers import read_config_labels

        return read_config_labels()
    except Exception:  # noqa: BLE001 -- no CLI package, or an unreadable config: a label never costs a sample
        return {}


@dataclass(frozen=True)
class MappingConfig:
    """What the mapping needs from Miles' args: read once per hook call (`from_args`)."""

    reward_key: str | None = None
    #: Who graded it: `--custom-rm-path`, else `--rm-type`.
    scorer_name: str | None = None
    #: On-policy distillation's teacher (`--opd-teacher-load`, `--opd-teacher-ckpt-step`).
    teacher_load: str | None = None
    teacher_step: int | None = None
    #: `{"metric name": "dotted Sample path"}`: extra per-sample numbers (`--probe-sample-metrics`).
    metric_paths: Mapping[str, str] = field(default_factory=dict)
    run_id: str | None = None
    #: The tokenizer's checkpoint (`--hf-checkpoint`): decoded turns for samples that kept no messages (D4).
    checkpoint: str | None = None
    #: A Miles + verifiers job's environment labels (`environment_name` / `environment_version`, D9).
    environment: Mapping[str, str] = field(default_factory=dict)
    #: The tools multi_turn offers every prompt (`--generate-tool-specs-path`, `generate_hub/multi_turn.py:39`).
    tool_specs: tuple = ()
    #: The run's agent function (`--custom-agent-function-path`): a sample no live try named still keeps its task.
    agent_path: str | None = None
    #: The most tokens a sample could hold (`sampling.max_context_tokens`).
    context_limits: ContextLimits = field(default_factory=ContextLimits)

    @classmethod
    def from_args(cls, args: Any, *, metric_paths: Mapping[str, str] | None = None, run_id: str | None = None):
        configured = getattr(args, "probe_sample_metrics", None)
        paths = {**(metric_paths or {}), **(dict(configured) if isinstance(configured, Mapping) else {})}
        step = getattr(args, "opd_teacher_ckpt_step", None)
        return cls(
            reward_key=getattr(args, "reward_key", None) or None,
            scorer_name=_get_text(getattr(args, "custom_rm_path", None)) or _get_text(getattr(args, "rm_type", None)),
            teacher_load=_get_text(getattr(args, "opd_teacher_load", None)),
            teacher_step=step if isinstance(step, int) and not isinstance(step, bool) and step >= 0 else None,
            metric_paths={str(k): str(v) for k, v in paths.items() if isinstance(k, str) and k and v},
            run_id=run_id,
            checkpoint=_get_text(getattr(args, "hf_checkpoint", None)),
            environment=read_environment_labels(args),
            tool_specs=load_tool_specs(getattr(args, "generate_tool_specs_path", None)),
            agent_path=read_agent_path(args),
            context_limits=ContextLimits.from_args(args, max_seq_len=read_generate_flag(args, "max_seq_len"),
                                                   is_miles_generate=get_generate_path(args).startswith("miles.")),
        )


def load_tool_specs(path: Any) -> tuple:
    """The tool list a `--generate-tool-specs-path` names, loaded as multi_turn loads it (Miles' `load_function`);
    none when unset, not a list, or not loadable here."""
    if not isinstance(path, str) or not path:
        return ()
    try:
        from miles.utils.function_registry import load_function

        specs = load_function(path)
    except Exception:  # noqa: BLE001 -- a spec Probe cannot load costs the tools, never the sample
        return ()
    return tuple(specs) if isinstance(specs, (list, tuple)) else ()


def hash_tokens(tokens: Any) -> str:
    """16 hex characters naming a token sequence, the same for a list, a numpy array or a tensor: the
    trainer side sees the same tokens (`train_data_conversion.py:113`) and nothing else that joins."""
    if hasattr(tokens, "tolist"):
        tokens = tokens.tolist()
    raw = b"".join(int(token).to_bytes(8, "little", signed=True) for token in tokens or ())
    return hashlib.sha256(raw).hexdigest()[:16]


def build_train_key(step: int, index: Any, tokens: Any) -> str:
    """A training sample's producer key, unique per attempt within an epoch. The trainer rank rebuilds
    it from `rollout_id`, `sample_indices` and `tokens` (no `group_index` reaches it); the token digest
    tells apart the leaves one rollout splits into, which share `Sample.index` (`dump_reader.py:79-94`)."""
    return join_train_key(step, index, hash_tokens(tokens))


def join_train_key(step: int, index: Any, digest: str) -> str:
    """`build_train_key` from a digest already taken (a loss hook hashes a micro-batch's tokens in one copy)."""
    return f"train:{step}:{index}:{digest}"


def build_group_key(step: Any, group_index: Any) -> str:
    """A train group's key, `train:{step}:{group_index}`: the live tries and the finished samples name it alike."""
    return f"train:{step}:{group_index}"


def read_scheduled_step(sample: Any) -> int | None:
    """The step its live try stamped (`SCHEDULED_STEP_KEY`), or None (Probe's live wrap was off)."""
    metadata = getattr(sample, "metadata", None)
    step = metadata.get(SCHEDULED_STEP_KEY) if isinstance(metadata, Mapping) else None
    return step if isinstance(step, int) and not isinstance(step, bool) and step >= 0 else None


def get_harbor_key(sample: Any) -> str | None:
    """Harbor's `external_key` when the attempt ran as a Harbor trial: the key both producers derive the
    one sample's id from (RL plan §3.5)."""
    metadata = getattr(sample, "metadata", None)
    key = metadata.get("external_key") if isinstance(metadata, Mapping) else None
    return key if isinstance(key, str) and key else None


def build_generator_part(sample: Any, *, key: str, split: str, step: int, config: MappingConfig,
                         scheduled_step: int | None = None, group_key: str | None = None,
                         drop_reason: str | None = None, events: list[dict] | None = None,
                         eval_name: str | None = None) -> dict:
    """The generator part for one sample (``eval_name``: Miles' name for its eval set). Raises only on a sample with
    no shape at all; the caller counts that and moves on."""
    metadata = getattr(sample, "metadata", None)
    metadata = metadata if isinstance(metadata, Mapping) else {}
    started = metadata.get(START_TASK_KEY)  # the task its live try started under
    # None named it (Probe's live wrap off, or a generate function Miles loads per sample): its agent's task, as a start
    agent_fields = {} if started else get_agent_task_fields(sample, metadata, config.agent_path)
    part: dict[str, Any] = {"key": key, "split": split, **build_task(sample, {**metadata, **agent_fields}, started)}
    attempt_key = metadata.get("probe_attempt_key")  # the live try it came from (rl-next W36, `../live/`)
    part["dataset_name"] = get_dataset_name(metadata, eval_name)
    if isinstance(attempt_key, str) and attempt_key:
        part["attempt_key"] = attempt_key[:512]
    if scheduled_step is not None:
        part["scheduled_step"] = scheduled_step
    if group_key:
        part["group_key"] = group_key
    _add_lineage(part, sample)
    _add_response(part, sample)
    part.update(build_turn_fields(sample, metadata, config))
    tools = metadata.get("tools")  # the dataset's `--tool-key` column (`utils/data.py:216-223`)
    if isinstance(tools, list) and tools:
        part["tools"] = tools
    elif config.tool_specs:
        part["tools"] = list(config.tool_specs)
    _add_result(part, sample, metadata, config)
    part["generated_by"] = build_generations(sample)
    part["scored_by"] = build_scorers(sample, config)
    part["metrics"] = read_sample_metrics(sample, metadata, config.metric_paths)
    _add_engine_facts(part, sample, metadata)
    part["sampling"] = to_sampling_settings(metadata.get(SAMPLING_KEY)) or {}
    if (limit := config.context_limits.get_limit(sample, metadata, split)) is not None:
        part["sampling"]["max_context_tokens"] = limit
    part["extras"] = _build_extras(sample, metadata)
    if config.environment and not get_harbor_key(sample):  # a Harbor try's own part names its dataset
        part.update(config.environment)
    if drop_reason:
        part["drop_reason"] = drop_reason
    if events:
        part["events"] = events[-256:]
    token_arrays = build_token_arrays(sample)
    if token_arrays:
        part["token_arrays"] = token_arrays
    harbor_key = get_harbor_key(sample)
    if harbor_key and config.run_id:
        from probe.sdk.capture.capture import stable_timeline_event_id

        part["timeline_event_id"] = stable_timeline_event_id(config.run_id, harbor_key)
    return {name: value for name, value in part.items() if value not in (None, [], {})}


def build_turn_fields(sample: Any, metadata: Mapping, config: MappingConfig | None = None) -> dict:
    """The sample's turns (D4): the messages Miles kept (`MESSAGES_KEY`, else the dump wrap's stash, `messages.py`)
    as sent: a session's replies hold their tool calls and `reasoning_content`, each result its `tool_call_id`. With
    none, a Harbor trial's sample gets no generator turns (its Harbor part brings them as sent); any other is rebuilt
    from its tokens and loss mask through the run's tokenizer (`decoded`, a single reply included)."""
    messages = metadata.get(MESSAGES_KEY)
    if not isinstance(messages, list):
        messages = MESSAGES.get(sample)
    if isinstance(messages, list):
        turns = build_turns(messages)
        if turns and (split := _split_tokens(sample)) is not None:
            prompt_ids, response_ids, mask = split
            add_reply_usage(turns, response_ids, mask, prompt_length=len(prompt_ids))
        return {"turns": turns, "turns_source": TurnsSource.AS_SENT} if turns else {}
    if get_harbor_key(sample) or config is None:
        return {}
    turns = _build_decoded(sample, get_decode(config.checkpoint))
    return {"turns": turns, "turns_source": TurnsSource.DECODED} if turns else {}


def _build_decoded(sample: Any, decode: Any) -> list[dict]:
    """The sample's prompt and response tokens read through the chat template, the response split by `loss_mask`."""
    split = _split_tokens(sample) if decode is not None else None
    if split is None:
        return []
    prompt_ids, response_ids, mask = split
    return build_decoded_turns(response_ids, mask, decode, prompt_ids=prompt_ids)


def _split_tokens(sample: Any) -> tuple[list[int], list[int], list | None] | None:
    """(prompt ids, response ids, loss mask): `tokens`, its last `response_length` the response (Miles' loss mask is
    over the response only); None without them."""
    tokens = getattr(sample, "tokens", None)
    length = getattr(sample, "response_length", None)
    if tokens is None or not isinstance(length, int) or isinstance(length, bool) or length <= 0:
        return None
    ids = [int(token) for token in to_list(tokens)]
    if len(ids) < length:
        return None
    mask = getattr(sample, "loss_mask", None)
    return ids[:len(ids) - length], ids[len(ids) - length:], to_list(mask) if mask is not None else None


def is_engine_external(args: Any) -> bool:
    """Miles' own rule for engines this run did not launch (`arguments.py:620-626`): external engine addresses or a
    custom engine provider (`args.rollout_external`), or a deploy component that does not deploy its own engines."""
    external = getattr(args, "rollout_external", None)
    if external is None:
        external = (getattr(args, "rollout_external_engine_addrs", None) is not None
                    or getattr(args, "custom_inference_engine_provider_path", None) is not None)  # fmt: skip
    component = getattr(args, "deploy_component", None)
    component = getattr(component, "value", component)
    return bool(external) or (isinstance(component, str) and component not in ENGINE_DEPLOYS)


def get_gpu_gap(args: Any, generate_kinds: frozenset[str] = frozenset()) -> str | None:
    """Why no sample of this run can hold GPU readings, or None when they can. ``generate_kinds``: how this process's
    generate functions send model calls (`LiveRollouts.get_generate_kinds`)."""
    from probe.integrations.miles.live import is_live_on

    if os.environ.get("MILES_USE_LEGACY_ROLLOUT_V1", "0").strip() not in ("", "0"):
        return GPU_LEGACY
    if not is_live_on():
        return GPU_LIVE_OFF
    if is_engine_external(args):
        return GPU_EXTERNAL
    if generate_kinds and not generate_kinds & {"generate", "agent"}:
        return GPU_BYPASS.format(path=get_generate_path(args))
    return None


def get_unsupported(args: Any, generate_kinds: frozenset[str] = frozenset()) -> dict[CaptureField, str]:
    """`get_message_gaps` plus `gpu_readings` when no sample can hold readings (`get_gpu_gap`)."""
    unsupported = get_message_gaps(args)
    gap = get_gpu_gap(args, generate_kinds)
    return {**unsupported, CaptureField.GPU_READINGS: gap} if gap else unsupported


def get_message_gaps(args: Any) -> dict[CaptureField, str]:
    """The capture fields this run's Miles cannot give a sample, with why, from the generate function in use: only
    multi_turn and agentic_tool_call keep messages, and only with `--save-debug-trajectory-data` (`--dump-details`
    sets it, `arguments.py:1374`); multi_turn keeps text replies; files never reach a sample (an agent function's
    own process by default, `--custom-agent-function-mode subproc`; else inside the generate function)."""
    path = get_generate_path(args)
    if path == SINGLE_TURN:
        return dict.fromkeys(MESSAGE_FIELDS, ONE_REPLY)
    is_child = read_generate_flag(args, "custom_agent_function_path") is not None and read_generate_flag(
        args, "custom_agent_function_mode", "subproc") != "inline"
    unsupported = {CaptureField.ENVIRONMENT_FILES: CHILD_PROCESS if is_child else IN_GENERATE}
    if path not in (MULTI_TURN, AGENTIC_TOOL_CALL):
        reason = OTHER_GENERATE.format(path=path)
        return {**unsupported, CaptureField.MESSAGES: reason, **dict.fromkeys(REPLY_FIELDS, reason)}
    if getattr(args, "save_debug_trajectory_data", None) is None:
        return {**unsupported, CaptureField.MESSAGES: NO_MESSAGES, **dict.fromkeys(REPLY_FIELDS, NO_MESSAGES)}
    if path == AGENTIC_TOOL_CALL:  # a session server's last record keeps them structured (v1 and v2)
        return unsupported
    return {**unsupported, **dict.fromkeys(REPLY_FIELDS, TEXT_REPLIES)}


def get_generate_path(args: Any) -> str:
    """The run's generate function: `--custom-generate-function-path` (a `CustomFunctionConfig` once Miles resolves
    it, else its path), else Miles' default single_turn (`inference_rollout_common.py:54`)."""
    value = getattr(args, "custom_generate_function_path", None)
    path = getattr(value, "path", value)
    return path if isinstance(path, str) and path else SINGLE_TURN


def read_generate_flag(args: Any, name: str, default: Any = None) -> Any:
    """A generate function's own flag (`--custom-agent-function-mode`): Miles keeps it on that function's config
    (`args.custom_generate_function_path.config`, `utils/args/custom_function.py:17-21`), not on the args a hook gets;
    an older flat Namespace has it on the args."""
    config = getattr(getattr(args, "custom_generate_function_path", None), "config", None)
    value = getattr(config, name, None)
    return value if value is not None else getattr(args, name, default)


def read_agent_path(args: Any) -> str | None:
    """The run's `--custom-agent-function-path` (a `CustomFunctionConfig` once Miles resolves it, else its path)."""
    return _read_path(read_generate_flag(args, "custom_agent_function_path"))


def _read_path(value: Any) -> str | None:
    path = getattr(value, "path", value)
    return path if isinstance(path, str) and path else None


def get_agent_task_fields(sample: Any, metadata: Mapping[str, Any], agent_path: str | None) -> dict[str, Any]:
    """The task fields Probe's Harbor agent will give this row (`local:<instance_id>`), when it is the agent the row
    runs: Miles runs `sample.agent_function_path`, else the run's flag (``agent_path``, `agentic_tool_call.py:71`).
    So the running row names the task its finished sample will. {} for any other agent; a Probe error warns once and
    gives {}."""
    try:  # a public door (tests/test_private_wheel.py): without the CLI package no row runs that agent
        from probe.connectors.miles.harbor_agent import build_task_fields
    except ImportError:
        return {}
    try:
        path = _read_path(getattr(sample, "agent_function_path", None)) or agent_path
        return build_task_fields(metadata) if path and is_harbor_agent(path) else {}
    except Exception as exc:  # noqa: BLE001 -- fail open: the try keeps the row's own task
        if not _WARNED_TASK:
            _WARNED_TASK.append(True)
            log.warning("Probe could not name a Miles agent try's task from its agent: %s", exc)
        return {}


@functools.lru_cache(maxsize=64)
def is_harbor_agent(path: str) -> bool:
    """`path` names Probe's Harbor agent, or a job's own function that calls it (12-16 run 3ec64418's
    `agent_metrics.run`), loaded as Miles loads it: the rollout process loads it anyway to run the try
    (`agentic_tool_call.py:66`). A load that raises is not cached: the next try asks again."""
    from probe.connectors.miles.harbor_agent import AGENT_FUNCTION_PATH, is_agent_function

    if path == AGENT_FUNCTION_PATH:
        return True
    try:
        from miles.utils.function_registry import load_function
    except ImportError:  # an older Miles: `load_function`'s own fallback, the module's attribute
        module_path, _, name = path.rpartition(".")
        return is_agent_function(getattr(importlib.import_module(module_path), name))
    return is_agent_function(load_function(path))


#: Set once this process warned that it could not name an agent try's task.
_WARNED_TASK: list[bool] = []


def build_task(sample: Any, metadata: Mapping, started_as: Any = None) -> dict:
    """The task fields: `metadata["task_id"]`, else the key its live try started under (``started_as``), else a hash
    of the prompt, as the key; `metadata["scenario"]` as the scenario; the prompt, Miles' `label` and the setup
    agent's name and description."""
    prompt = getattr(sample, "prompt", "")
    text = prompt if isinstance(prompt, str) else json.dumps(prompt, sort_keys=True, default=str)
    task_id = metadata.get(TASK_ID_FIELD)
    if isinstance(task_id, (str, int)) and not isinstance(task_id, bool) and str(task_id):
        task_key = str(task_id)
    elif isinstance(started_as, str) and started_as:
        task_key = started_as
    else:
        task_key = PROMPT_KEY_PREFIX + hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16]
    task: dict[str, Any] = {"task_key": task_key[:512], "prompt": text or None, **get_task_label(metadata)}
    scenario = read_scenario(metadata.get("scenario"))
    if scenario:
        task["scenario"] = scenario
    label = getattr(sample, "label", None)
    if label is not None:
        task["label"] = label if isinstance(label, (str, int, float, bool, list, dict)) else str(label)
    return task


def read_scenario(value: Any) -> dict | None:
    """The scenario as the contract checks it; one Probe cannot store is left out (never the sample)."""
    if not isinstance(value, Mapping) or not value:
        return None
    from probe.generated.samples.task import validate_scenario

    try:
        validate_scenario(dict(value))
    except (ValueError, TypeError):
        return None
    return dict(value)


def read_reward(sample: Any, reward_key: str | None) -> tuple[float | None, dict[str, float]]:
    """The grade and its parts. A dict reward's scalar is `reward_key`'s entry (`types.py:347`), else its
    `"reward"` entry; `metadata["raw_reward"]` overrides it, as Miles' trainer does (conversion :124)."""
    reward = getattr(sample, "reward", None)
    parts: dict[str, float] = {}
    if isinstance(reward, Mapping):
        parts = {str(name): number for name, value in reward.items() if (number := to_number(value)) is not None}
        reward = reward.get(reward_key) if reward_key else reward.get("reward")
    metadata = getattr(sample, "metadata", None)
    if isinstance(metadata, Mapping) and to_number(metadata.get("raw_reward")) is not None:
        reward = metadata["raw_reward"]
    return to_number(reward), parts


def build_generations(sample: Any) -> list[dict]:
    """`generated_by`: upstream's per-call spans with exact token ranges, prefill and decode apart
    (`types.py:24-31`); the fork's version list (`weight_versions: list[str]`), with no ranges."""
    policy_id = _get_text(getattr(sample, "trainer_model_id", None)) or "policy"
    pieces: list[dict] = []
    calls = getattr(sample, "weight_versions", None) or []
    legacy = [call for call in calls if isinstance(call, (str, int))]
    legacy += list(getattr(sample, "legacy_weight_versions", None) or [])
    for call in calls:
        if isinstance(call, (str, int)):
            continue
        for phase, spans in ((PREFILL, getattr(call, "prefill_spans", ())), (DECODE, getattr(call, "spans", ()))):
            for span in spans or ():
                version = _read_version(getattr(span, "version", None))
                start, end = getattr(span, "abs_start", None), getattr(span, "abs_end", None)
                if version is None or not isinstance(start, int) or not isinstance(end, int) or end <= start:
                    continue
                pieces.append(_make_piece(version, policy_id, phase, start, end - 1))
    for version in dict.fromkeys(v for v in map(_read_version, legacy) if v is not None):
        pieces.append(_make_piece(version, policy_id, DECODE, None, None))
    return pieces


def build_scorers(sample: Any, config: MappingConfig) -> list[dict]:
    """Who graded it: the reward function, and the OPD teacher when the sample carries teacher scores."""
    scorers = []
    spec = getattr(sample, "reward_spec", None)
    name = _get_text(getattr(spec, "custom_rm_path", None)) or _get_text(getattr(spec, "rm_type", None))
    name = name or config.scorer_name
    if name:
        scorers.append({"name": name[:256], "kind": "verifier"})
    has_teacher = getattr(sample, "teacher_log_probs", None) is not None or getattr(sample, "opd_reverse_kl", None) is not None
    if has_teacher and config.teacher_load:
        model = {"kind": "checkpoint", "uri": config.teacher_load[:2048]}
        if config.teacher_step is not None:
            model["step"] = config.teacher_step
        scorers.append({"name": "opd_teacher", "kind": "teacher", "model": model})
    return scorers


def read_sample_metrics(sample: Any, metadata: Mapping, paths: Mapping[str, str]) -> dict[str, float]:
    """Per-sample numbers: `metadata["probe_metrics"]`, then the configured paths (they win)."""
    metrics: dict[str, float] = {}
    declared = metadata.get("probe_metrics")
    for name, value in (declared.items() if isinstance(declared, Mapping) else ()):
        if isinstance(name, str) and name and (number := to_number(value)) is not None:
            metrics[name] = number
    for name, path in paths.items():
        value = read_path(sample, path)
        if value is not _MISSING and (number := to_number(value)) is not None:
            metrics[name] = number
    kl = getattr(sample, "opd_reverse_kl", None)
    if kl is not None and (values := [number for value in kl if (number := to_number(value)) is not None]):
        metrics["opd/reverse_kl_mean"] = sum(values) / len(values)
    return metrics


def build_token_arrays(sample: Any) -> dict | None:
    """The rollout side's per-token arrays over the response: ids, inference logprobs, loss mask and
    top-k candidates (-inf pads become null). The SDK bundles them and computes the summaries."""
    length = getattr(sample, "response_length", 0) or 0
    tokens = getattr(sample, "tokens", None)
    if not length or tokens is None:
        return None
    ids = to_list(tokens)[-length:]
    arrays: dict[str, Any] = {"token_ids": [int(token) for token in ids]}
    for name, attr in (("inference_logprobs", "rollout_log_probs"), ("loss_mask", "loss_mask"),
                       ("top_k_ids", "rollout_topk_token_ids"), ("top_k_logprobs", "rollout_topk_log_probs")):
        value = getattr(sample, attr, None)
        if value is not None:
            arrays[name] = to_finite_lists(to_list(value))
    return arrays


def build_events(raw: Iterable[Mapping]) -> list[dict]:
    """Miles' trajectory events (`dashboard/store.py:167-190`) as `SampleEvent`s."""
    kinds = {"attempt_start": "attempt_start", "attempt_end": "attempt_end", "gen_start": "generation_start",
             "gen_end": "generation_end", "tool_start": "tool_start", "tool_end": "tool_end"}
    events = []
    for event in raw:
        kind = kinds.get(str(event.get("kind")))
        at = to_number(event.get("ts"))
        if kind is None or at is None:
            continue
        item: dict[str, Any] = {"kind": kind, "at": datetime.fromtimestamp(at, tz=timezone.utc).isoformat()}
        turn = event.get("turn")
        if isinstance(turn, int) and not isinstance(turn, bool) and turn >= 0:
            item["turn"] = turn
        if (version := _read_version(event.get("weight_version"))) is not None:
            item["weight_version"] = version
        if detail := _get_text(event.get("detail")):
            item["detail"] = detail[:1024]
        events.append(item)
    return events


def to_number(value: Any) -> float | None:
    """A finite float, or None (bools, NaN, inf and non-numbers are not numbers here)."""
    if hasattr(value, "item") and callable(value.item):
        try:
            value = value.item()
        except (TypeError, ValueError, RuntimeError):
            return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def to_list(value: Any) -> list:
    return value.tolist() if hasattr(value, "tolist") else list(value)


def to_finite_lists(values: list) -> list:
    """Nested numbers with -inf / NaN as None: JSON cannot carry them."""
    return [to_finite_lists(v) if isinstance(v, list) else (v if isinstance(v, int) else to_number(v)) for v in values]


def read_path(sample: Any, path: str) -> Any:
    """A dotted path across attributes and mapping keys (`metadata.agent_metrics.turns`)."""
    value: Any = sample
    for name in path.split("."):
        if not name:
            return _MISSING
        value = value.get(name, _MISSING) if isinstance(value, Mapping) else getattr(value, name, _MISSING)
        if value is _MISSING:
            return _MISSING
    return value


def get_status(sample: Any) -> str:
    status = getattr(sample, "status", None)
    return str(getattr(status, "value", status) or "").lower()


def _add_lineage(part: dict, sample: Any) -> None:
    lineage = getattr(sample, "lineage", None)
    index, count = getattr(lineage, "output_index", None), getattr(lineage, "output_count", None)
    if isinstance(index, int) and isinstance(count, int) and count >= 1:
        part.update(segment=index, segment_count=count)


def _add_response(part: dict, sample: Any) -> None:
    response = getattr(sample, "response", None)
    if isinstance(response, str) and response:
        part["response"] = response
    length = getattr(sample, "response_length", None)
    tokens = getattr(sample, "tokens", None)
    if isinstance(length, int) and length >= 0:
        mask = getattr(sample, "loss_mask", None)
        prompt_length = len(tokens) - length if tokens is not None and len(tokens) >= length else None
        part.update(count_tokens(length, to_list(mask) if mask is not None else None, prompt_length=prompt_length))
    finish = FINISH_OF_STATUS.get(get_status(sample))
    if finish:
        part["finish_reason"] = finish


def _add_result(part: dict, sample: Any, metadata: Mapping, config: MappingConfig) -> None:
    """Reward, parts and the error facts the server derives `result` from: ABORTED is an engine abort;
    any other status takes the reason its agent function named (`metadata["error_reason"]`, since an agent
    function cannot set the status), else FAILED is `unknown` and a finished sample nothing graded is a
    reward-function error. A valid reward still decides `result`; the reason says what broke around it. With no
    reason, a Harbor trial's exception (`EXCEPTION_KEY`) is the message alone: the server reads a length
    finish's type from it (a context overflow), and `result` stays the grade's."""
    reward, parts = read_reward(sample, config.reward_key)
    part["reward"], part["reward_parts"] = reward, parts
    if reward is not None:  # the reason rides with the grade it explains; an ungraded attempt sends none
        part["failure_reason"] = to_failure_reason(metadata.get(FAILURE_REASON_KEY))
    status = get_status(sample)
    reason = ERROR_OF_STATUS.get(status)
    if reason in (None, "unknown"):
        reason = read_named_error(metadata) or reason
    if reason is None and reward is None and status in ("completed", "truncated"):
        reason = "reward_fn"
    if reason is not None:
        part["error_reason"] = reason
        part["error_message"] = read_error_message(metadata) or f"Miles sample status {status or 'unknown'}"
    elif exception := _get_text(metadata.get(EXCEPTION_KEY)):
        part["error_message"] = exception


def read_named_error(metadata: Mapping) -> str | None:
    """The error reason an agent function named in `metadata["error_reason"]`, when it is one of `ERROR_REASONS`."""
    named = metadata.get("error_reason")
    return named if isinstance(named, str) and named in ERROR_REASONS else None


def read_error_message(metadata: Mapping) -> str | None:
    return _get_text(metadata.get("error")) or _get_text(metadata.get("exception"))


def _add_engine_facts(part: dict, sample: Any, metadata: Mapping) -> None:
    stats: dict[str, float] = {}
    spec = getattr(sample, "spec_info", None)
    proposed = getattr(spec, "spec_num_proposed_drafts", getattr(spec, "spec_draft_token_num", 0))
    if spec is not None and proposed and (rate := to_number(getattr(spec, "spec_accept_rate", None))) is not None:
        stats["spec_accept_rate"] = min(1.0, max(0.0, rate))
    cache = getattr(sample, "prefix_cache_info", None)
    if getattr(cache, "total_prompt_tokens", 0) and (rate := to_number(getattr(cache, "prefix_cache_hit_rate", None))) is not None:
        stats["prefix_cache_hit_rate"] = min(1.0, max(0.0, rate))
    non_generation = to_number(getattr(sample, "non_generation_time", None))
    if non_generation is not None and non_generation > 0:
        stats["non_generation_s"] = non_generation
    part["engine_stats"] = stats
    part["host"], part["worker"] = HOST, _get_worker()
    if sandbox := _get_text(metadata.get("sandbox_id")):
        part["sandbox_id"] = sandbox[:256]
    segments = metadata.get("lifecycle")
    segments = [s for s in (segments if isinstance(segments, list) else [segments]) if isinstance(s, Mapping)]
    if segments:
        part["turn_count"] = len(segments)
        part["timing"] = _build_timing(segments)
    prompt = getattr(sample, "prompt", None)
    if isinstance(prompt, list):
        part["tool_call_count"] = sum(1 for m in prompt if isinstance(m, Mapping) and m.get("role") == "tool")


def _build_timing(segments: list[Mapping]) -> dict | None:
    starts = [at for segment in segments if (at := to_number(segment.get("t0"))) is not None]
    ends = [at for segment in segments if (at := to_number(segment.get("t1"))) is not None]
    spans = [t1 - t0 for s in segments if (t0 := to_number(s.get("t0"))) is not None
             and (t1 := to_number(s.get("t1"))) is not None and t1 >= t0]
    timing: dict[str, Any] = {}
    if starts:
        timing["started_at"] = datetime.fromtimestamp(min(starts), tz=timezone.utc).isoformat()
    if ends:
        timing["ended_at"] = datetime.fromtimestamp(max(ends), tz=timezone.utc).isoformat()
    if spans:
        timing["generation_s"] = sum(spans)
    return timing or None


def _build_extras(sample: Any, metadata: Mapping) -> dict:
    extras: dict[str, Any] = {}
    if model := _get_text(getattr(sample, "trainer_model_id", None)):
        extras["trainer_model_id"] = model
    if getattr(sample, "remove_sample", False) is True:
        extras["remove_sample"] = True
    execution = getattr(sample, "rollout_id", None)
    if isinstance(execution, int) and not isinstance(execution, bool):
        extras["rollout_execution_id"] = execution
    if (group := getattr(sample, "group_index", None)) is not None:
        extras["group_index"] = group if isinstance(group, int) else str(group)
    if (index := getattr(sample, "index", None)) is not None:
        extras["sample_index"] = index if isinstance(index, int) else str(index)
    retry_of = metadata.get("probe_retry_of")  # a retry's try names the one it replaced
    if isinstance(retry_of, str) and retry_of:
        extras["retry_of"] = retry_of[:512]
    return extras


def _make_piece(version: int, policy_id: str, phase: str, first: int | None, last: int | None) -> dict:
    piece: dict[str, Any] = {"model": {"kind": "policy", "version": version, "policy_id": policy_id[:128]},
                             "phase": phase}
    if first is not None and last is not None:
        piece.update(first_token=first, last_token=last)
    return piece


def _read_version(value: Any) -> int | None:
    """Miles' versions are digit strings (`compute_numeric_versions_of_spans`, types.py:153); others are skipped."""
    text = str(value) if value is not None else ""
    return int(text) if text.isdigit() else None


def _get_text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _get_worker() -> str:
    """The Ray actor this runs in, else the process."""
    ray = sys.modules.get("ray")
    try:
        actor = ray.get_runtime_context().get_actor_id() if ray is not None and ray.is_initialized() else None
    except Exception:  # noqa: BLE001 -- a label, never a reason to fail
        actor = None
    return f"actor:{actor}" if actor else f"pid:{os.getpid()}"


HOST = socket.gethostname()[:256]
