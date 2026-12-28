"""Tokenizer loading helpers for River model aliases."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from huggingface_hub import hf_hub_download
from huggingface_hub.errors import StrictDataclassClassValidationError
from tokenizers import AddedToken
from transformers import AutoTokenizer, PreTrainedTokenizerFast

# Canonical model roots. Any deployment name of the form "<root>-<suffix>"
# resolves to the root's tokenizer (see resolve_tokenizer_name), so a new
# canonical model whose own name extends an existing root with a hyphen
# (e.g. a hypothetical "<root>-Instruct" with a different tokenizer) MUST be
# added here as its own root — longest-root matching then keeps it distinct.
MODEL_TOKENIZER_ALIASES: dict[str, str] = {
    # The River serving alias uses FP8 weights but the published tokenizer is
    # attached to the underlying public Qwen checkpoint, not a separate FP8
    # Hugging Face repository.
    "Qwen/Qwen3.6-35B-A3B-FP8": "Qwen/Qwen3.6-35B-A3B",
    "Qwen/Qwen3.5-397B-A17B-FP8": "Qwen/Qwen3.5-397B-A17B-FP8",
    "Qwen/Qwen3.8-Flash-Next": "Qwen/Qwen3.8-Flash-Next",
    # Self-mappings so context-suffixed deployment names resolve cleanly, and
    # BF16/FP8 stay separate roots so offline caches holding only FP8 never
    # fetch BF16.
    "Qwen/Qwen4-35B-A3B": "Qwen/Qwen4-35B-A3B",
    "Qwen/Qwen4-35B-A3B-FP8": "Qwen/Qwen4-35B-A3B-FP8",
    "nvidia/Kimi-K2.6-NVFP4": "nvidia/Kimi-K2.6-NVFP4",
    "moonshotai/Kimi-K3": "moonshotai/Kimi-K3",
    "moonshotai/Kimi-K3.1-Pro": "moonshotai/Kimi-K3.1-Pro",
    "kimi-k31-pro": "moonshotai/Kimi-K3.1-Pro",
    "nvidia/GLM-5.1-NVFP4": "nvidia/GLM-5.1-NVFP4",
    "nvidia/GLM-5.2-NVFP4": "nvidia/GLM-5.2-NVFP4",
    "GLM-5.3": "nvidia/GLM-5.3-NVFP4",
    "GLM-5.3-Flash": "zai-org/GLM-5.3-Flash",
    "nvidia/GLM-5.3-NVFP4": "nvidia/GLM-5.3-NVFP4",
    "zai-org/GLM-5.3": "zai-org/GLM-5.3-BF16",
    "zai-org/GLM-5.3-BF16": "zai-org/GLM-5.3-BF16",
    "zai-org/GLM-5.3-Flash": "zai-org/GLM-5.3-Flash",
    "zai-org/GLM-5.3-Flash-BF16": "zai-org/GLM-5.3-Flash-BF16",
    # Self-mapping so context-suffixed deployment names load GLM-5.4's own
    # tokenizer rather than asking the hub for a repo that does not exist.
    "zai-org/GLM-5.4": "zai-org/GLM-5.4",
    # Maps to itself so dedicated-deployment suffixes resolve here rather than
    # being passed to the hub as a repo that does not exist.
    "deepseek-ai/DeepSeek-V4.1-Flash": "deepseek-ai/DeepSeek-V4.1-Flash",
    # Its own root, not a suffix of the line above: the 1017 refresh publishes
    # its own (today byte-identical) tokenizer, and longest-root matching keeps
    # a run against 1017 off the base repo -- which an offline cache holding
    # only the 1017 snapshot does not have.
    "deepseek-ai/DeepSeek-V4.1-Flash-1017": "deepseek-ai/DeepSeek-V4.1-Flash-1017",
    # Its own root for the same reason as 1017.
    "deepseek-ai/DeepSeek-V4.1-Flash-1214": "deepseek-ai/DeepSeek-V4.1-Flash-1214",
    # Self-mapping for the same reason as the DeepSeek root above.
    "nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4": (
        "nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4"
    ),
    # Self-mappings so context-suffixed deployment names load these
    # tokenizers. NVFP4 is its own root, not a suffix of the BF16 line: it is
    # a separate repository with its own revisions, and an offline cache may
    # hold only its snapshot.
    "ricursiveAI/Ripple-65B-Preview": "ricursiveAI/Ripple-65B-Preview",
    "ricursiveAI/Ripple-65B-Preview-NVFP4": "ricursiveAI/Ripple-65B-Preview-NVFP4",
    # Self-mappings for the same reason as the Ripple roots above.
    "meta-models/Muse-Spark-Open-816B-A42B": "meta-models/Muse-Spark-Open-816B-A42B",
    "meta-models/Muse-Spark-Open-816B-A42B-NVFP4": (
        "meta-models/Muse-Spark-Open-816B-A42B-NVFP4"
    ),
    # Amazon Ergo canonical root and short config keys so suffixed aliases
    # (e.g. ``Amazon-FMR/Ergo-bf16``, ``Amazon-FMR/Ergo-262k``) resolve to the
    # base tokenizer repo.
    "Amazon-FMR/Ergo": "Amazon-FMR/Ergo",
    "ergo_mxfp4": "Amazon-FMR/Ergo",
    "ergo_bf16": "Amazon-FMR/Ergo",
    # Mistral 5 / NemoChonk canonical root and short config key (ships tekken.json).
    "mistralai/NemoChonk-Flash-422B-A24B-Preview": (
        "mistralai/NemoChonk-Flash-422B-A24B-Preview"
    ),
    "nemochonk_flash_422b_a24b": "mistralai/NemoChonk-Flash-422B-A24B-Preview",
}


def resolve_tokenizer_name(model_name: str) -> str:
    """Return the tokenizer for a canonical River model or one of its aliases.

    Deployment aliases must append a hyphen-delimited suffix to a canonical
    model name. Longest-root matching keeps the result deterministic if a
    future canonical model name extends another root.
    """
    matches = (
        (model_root, tokenizer_name)
        for model_root, tokenizer_name in MODEL_TOKENIZER_ALIASES.items()
        if model_name == model_root or model_name.startswith(f"{model_root}-")
    )
    match = max(matches, key=lambda candidate: len(candidate[0]), default=None)
    return model_name if match is None else match[1]


def _is_glm5_model(model_name: str) -> bool:
    lowered = model_name.lower()
    return "glm-5" in lowered or "glm5" in lowered


def _is_qwen4_model(model_name: str) -> bool:
    lowered = model_name.lower()
    return "qwen4" in lowered and "qwen3.8" not in lowered


def _has_local_qwen4_compat(tokenizer_name: str) -> bool:
    path = Path(tokenizer_name)
    if not path.is_dir():
        return False
    return (path / "tokenizer-compat" / "tokenizer.json").is_file() or (
        (path / "tokenization_qwen4.py").is_file()
        and (path / "tokenizer.json").is_file()
    )


def _is_qwen4_tokenizer_source(tokenizer_name: str) -> bool:
    return _is_qwen4_model(tokenizer_name) or _has_local_qwen4_compat(tokenizer_name)


def _is_nemochonk_model(model_name: str) -> bool:
    segments = [seg for seg in re.split(r"[^a-z0-9]+", model_name.lower()) if seg]
    return any(
        "".join(segments[start : start + width]) in ("nemochonk", "mistral5flash")
        for width in range(1, 5)
        for start in range(len(segments) - width + 1)
    )


def _is_tekken_tokenizer_source(tokenizer_name: str) -> bool:
    path = Path(tokenizer_name)
    if path.exists():
        if path.is_file():
            return "tekken" in path.name and path.suffix == ".json"
        if path.is_dir():
            return (path / "tekken.json").is_file() and not (
                path / "tokenizer.json"
            ).is_file()
    return _is_nemochonk_model(tokenizer_name)


def _load_tekken_tokenizer(
    tokenizer_name: str,
    *,
    revision: str | None = None,
    local_files_only: bool = False,
):
    from river_client.renderers.mistral5 import TekkenTokenizer

    path = Path(tokenizer_name)
    if path.is_file():
        if revision is not None:
            raise ValueError("revision cannot be combined with a local tokenizer path")
        tekken_path = path
    else:
        tekken_path = _tokenizer_asset_path(
            tokenizer_name,
            "tekken.json",
            revision=revision,
            local_files_only=local_files_only,
        )
    return TekkenTokenizer.from_file(tekken_path, name_or_path=tokenizer_name)


def _tokenizer_asset_path(
    tokenizer_name: str,
    filename: str,
    *,
    revision: str | None = None,
    local_files_only: bool = False,
) -> Path:
    tokenizer_path = Path(tokenizer_name)
    if tokenizer_path.exists():
        if revision is not None:
            raise ValueError("revision cannot be combined with a local tokenizer path")
        if tokenizer_path.is_file():
            return (
                tokenizer_path
                if filename == "tokenizer.json"
                else tokenizer_path.parent / filename
            )
        return tokenizer_path / filename
    kwargs: dict[str, Any] = {"revision": revision} if revision is not None else {}
    if local_files_only:
        kwargs["local_files_only"] = True
    return Path(hf_hub_download(tokenizer_name, filename, **kwargs))


def _load_glm5_tokenizer(
    tokenizer_name: str,
    *,
    revision: str | None = None,
    local_files_only: bool = False,
):
    tokenizer = PreTrainedTokenizerFast(
        tokenizer_file=str(
            _tokenizer_asset_path(
                tokenizer_name,
                "tokenizer.json",
                revision=revision,
                local_files_only=local_files_only,
            )
        ),
        eos_token="<|endoftext|>",
        pad_token="<|endoftext|>",
        # Preserve the upstream vocabulary without validating model weights.
        additional_special_tokens=[
            "[MASK]",
            "[gMASK]",
            "[sMASK]",
            "<sop>",
            "<eop>",
            "<|system|>",
            "<|user|>",
            "<|assistant|>",
            "<|observation|>",
            "<|begin_of_image|>",
            "<|end_of_image|>",
            "<|begin_of_video|>",
            "<|end_of_video|>",
            "<|begin_of_audio|>",
            "<|end_of_audio|>",
            "<|begin_of_transcription|>",
            "<|end_of_transcription|>",
        ],
    )
    tokenizer.chat_template = _tokenizer_asset_path(
        tokenizer_name,
        "chat_template.jinja",
        revision=revision,
        local_files_only=local_files_only,
    ).read_text(encoding="utf-8")
    # ``PreTrainedTokenizerFast`` is initialized from a local tokenizer.json,
    # so retain the resolved Hugging Face source for callers that attest a
    # tokenizer object they already constructed.
    tokenizer.name_or_path = tokenizer_name
    return tokenizer


def _load_qwen4_compat_tokenizer(
    tokenizer_name: str,
    *,
    revision: str | None = None,
    local_files_only: bool = False,
):
    """Load Qwen4's fast compat tokenizer when ``Qwen4Tokenizer`` cannot load.

    Qwen4 checkpoints ship ``tiktoken.model`` + ``tokenization_qwen4.py`` at the
    root alongside a Hugging Face ``tokenizer-compat/`` bundle
    (``tokenizer.json``, ``tokenizer_config.json``, ``chat_template.jinja``).
    When ``AutoTokenizer.from_pretrained`` fails (missing ``tiktoken.model`` in
    a compat-only staging directory, missing ``tiktoken``, unsupported
    ``qwen4_moe`` config validation, or ``TokenizersBackend``), initialize a
    standard ``PreTrainedTokenizerFast`` from the compat assets.
    """
    tokenizer_path = Path(tokenizer_name)
    cfg_path: Path | None = None
    template_path: Path | None = None
    if tokenizer_path.exists():
        if revision is not None:
            raise ValueError("revision cannot be combined with a local tokenizer path")
        if tokenizer_path.is_file():
            tok_json = tokenizer_path
            asset_dir = tokenizer_path.parent
        elif (tokenizer_path / "tokenizer-compat" / "tokenizer.json").is_file():
            asset_dir = tokenizer_path / "tokenizer-compat"
            tok_json = asset_dir / "tokenizer.json"
        elif (tokenizer_path / "tokenizer.json").is_file():
            asset_dir = tokenizer_path
            tok_json = asset_dir / "tokenizer.json"
        else:
            raise FileNotFoundError(
                f"Qwen4 compat tokenizer.json not found under {tokenizer_name}"
            )
        candidate_cfg = asset_dir / "tokenizer_config.json"
        if candidate_cfg.is_file():
            cfg_path = candidate_cfg
        candidate_tmpl = asset_dir / "chat_template.jinja"
        if candidate_tmpl.is_file():
            template_path = candidate_tmpl
    else:
        prefix = "tokenizer-compat/"
        try:
            tok_json = _tokenizer_asset_path(
                tokenizer_name,
                f"{prefix}tokenizer.json",
                revision=revision,
                local_files_only=local_files_only,
            )
        except Exception:
            prefix = ""
            tok_json = _tokenizer_asset_path(
                tokenizer_name,
                "tokenizer.json",
                revision=revision,
                local_files_only=local_files_only,
            )
        try:
            cfg_path = _tokenizer_asset_path(
                tokenizer_name,
                f"{prefix}tokenizer_config.json",
                revision=revision,
                local_files_only=local_files_only,
            )
        except Exception:
            cfg_path = None
        try:
            template_path = _tokenizer_asset_path(
                tokenizer_name,
                f"{prefix}chat_template.jinja",
                revision=revision,
                local_files_only=local_files_only,
            )
        except Exception:
            template_path = None

    cfg: dict[str, Any] = (
        json.loads(cfg_path.read_text(encoding="utf-8"))
        if cfg_path is not None and cfg_path.is_file()
        else {}
    )
    added_decoder: dict[int, AddedToken] = {}
    for raw_id, spec in (cfg.get("added_tokens_decoder") or {}).items():
        if isinstance(spec, dict) and "content" in spec:
            added_decoder[int(raw_id)] = AddedToken(
                content=str(spec["content"]),
                lstrip=bool(spec.get("lstrip", False)),
                rstrip=bool(spec.get("rstrip", False)),
                single_word=bool(spec.get("single_word", False)),
                normalized=bool(spec.get("normalized", False)),
                special=bool(spec.get("special", False)),
            )

    fast_kwargs: dict[str, Any] = {
        "tokenizer_file": str(tok_json),
        "bos_token": cfg.get("bos_token"),
        "eos_token": cfg.get("eos_token", "<|im_end|>"),
        "unk_token": cfg.get("unk_token"),
        "pad_token": cfg.get("pad_token", "<|endoftext|>"),
        "clean_up_tokenization_spaces": bool(
            cfg.get("clean_up_tokenization_spaces", False)
        ),
    }
    if "model_max_length" in cfg:
        fast_kwargs["model_max_length"] = cfg["model_max_length"]
    if added_decoder:
        fast_kwargs["added_tokens_decoder"] = added_decoder

    tokenizer = PreTrainedTokenizerFast(**fast_kwargs)
    if template_path is not None and template_path.is_file():
        tokenizer.chat_template = template_path.read_text(encoding="utf-8")
    tokenizer.name_or_path = tokenizer_name
    return tokenizer


def _load_tokenizer_name(
    tokenizer_name: str,
    *,
    revision: str | None = None,
    local_files_only: bool = False,
):
    if _is_tekken_tokenizer_source(tokenizer_name):
        return _load_tekken_tokenizer(
            tokenizer_name,
            revision=revision,
            local_files_only=local_files_only,
        )
    try:
        kwargs: dict[str, Any] = {"revision": revision} if revision is not None else {}
        if local_files_only:
            kwargs["local_files_only"] = True
        tokenizer = AutoTokenizer.from_pretrained(
            tokenizer_name,
            trust_remote_code=True,
            **kwargs,
        )
    except StrictDataclassClassValidationError:
        # Transformers validates newer model configurations before it
        # resolves the tokenizer implementation. River only needs the tokenizer assets,
        # including the checkpoint's tool and multimodal chat template.
        if _is_glm5_model(tokenizer_name):
            return _load_glm5_tokenizer(
                tokenizer_name,
                revision=revision,
                local_files_only=local_files_only,
            )
        if _is_qwen4_tokenizer_source(tokenizer_name):
            return _load_qwen4_compat_tokenizer(
                tokenizer_name,
                revision=revision,
                local_files_only=local_files_only,
            )
        raise
    except (ImportError, KeyError, OSError, TypeError, ValueError) as exc:
        # Observed with the locked transformers 4.57.1/5.6.0 paths when GLM-5
        # returns a TokenizersBackend object instead of a PreTrainedTokenizer.
        if (
            isinstance(exc, ValueError)
            and _is_glm5_model(tokenizer_name)
            and "TokenizersBackend" in str(exc)
        ):
            return _load_glm5_tokenizer(
                tokenizer_name,
                revision=revision,
                local_files_only=local_files_only,
            )
        if _is_qwen4_tokenizer_source(tokenizer_name):
            return _load_qwen4_compat_tokenizer(
                tokenizer_name,
                revision=revision,
                local_files_only=local_files_only,
            )
        raise

    # The same locked transformers paths can also return TokenizersBackend
    # successfully, so normalize that case before River uses chat templating.
    if type(tokenizer).__name__ == "TokenizersBackend":
        if _is_glm5_model(tokenizer_name):
            return _load_glm5_tokenizer(
                tokenizer_name,
                revision=revision,
                local_files_only=local_files_only,
            )
        if _is_qwen4_tokenizer_source(tokenizer_name):
            return _load_qwen4_compat_tokenizer(
                tokenizer_name,
                revision=revision,
                local_files_only=local_files_only,
            )
    return tokenizer


def load_tokenizer(
    tokenizer: str | Any | None = None,
    *,
    base_model: str | None = None,
    revision: str | None = None,
    local_files_only: bool = False,
    resolve_aliases: bool = True,
):
    """Load or return a tokenizer for River client result parsing.

    ``base_model`` remains the public River model name used for routing. When
    it is a hyphen-suffixed deployment alias of a known canonical model, this
    helper resolves it to the underlying Hugging Face tokenizer id before
    loading. ``local_files_only`` keeps sealed jobs from reaching Hugging Face
    after their tokenizer revision has been frozen. ``resolve_aliases=False``
    retains a deployment's own tokenizer source for unpinned compatibility
    paths.
    """
    if tokenizer is None:
        if base_model is None:
            raise ValueError("base_model is required when tokenizer is not provided")
        tokenizer_name = base_model
    elif isinstance(tokenizer, str):
        tokenizer_name = tokenizer
    else:
        if revision is not None:
            raise ValueError("revision cannot be combined with a pre-loaded tokenizer")
        return tokenizer

    if revision is not None and Path(tokenizer_name).exists():
        raise ValueError("revision cannot be combined with a local tokenizer path")
    if revision is not None and not resolve_aliases:
        resolved_name = resolve_tokenizer_name(tokenizer_name)
        if resolved_name != tokenizer_name:
            raise ValueError("immutable revisions require the resolved tokenizer alias")
    return _load_tokenizer_name(
        resolve_tokenizer_name(tokenizer_name) if resolve_aliases else tokenizer_name,
        revision=revision,
        local_files_only=local_files_only,
    )
