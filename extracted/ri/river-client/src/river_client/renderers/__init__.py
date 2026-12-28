"""Renderer module for formatting chat conversations for River's API.

Usage:
    from river_client.renderers import get_renderer, image_part

    renderer = get_renderer("Qwen/Qwen3.6-35B-A3B-FP8")

    # Text-only
    prompt = renderer.build_prompt_str(messages)

    # Multimodal SFT (vision-enabled renderers)
    messages = [
        {"role": "user", "content": [
            image_part(png_bytes, format="png", height=224, width=224),
            {"type": "text", "text": "What is this?"},
        ]},
        {"role": "assistant", "content": "A red circle."},
    ]
    example = renderer.build_training_example(messages)
    model.forward_backward(data=[example.to_dict()], loss_fn="cross_entropy")

    # Multimodal sampling
    sp = renderer.build_sample_prompt(messages[:-1])  # drop the target assistant turn
    samples = model.sample(**sp.to_kwargs())
"""

from __future__ import annotations

import re

from river_client.renderers.base import (
    ContentPart,
    EncodedTextChunk,
    ImageChunk,
    ImagePart,
    Message,
    ModelInputChunk,
    ParsedResponse,
    Renderer,
    SamplePrompt,
    TextPart,
    ThinkingPart,
    Tokenizer,
    ToolCall,
    ToolSpec,
    TrainOnWhat,
    TrainingExample,
    UnparsedToolCall,
    get_text_content,
    image_part,
    image_part_size,
    remove_thinking,
)
from river_client.renderers.deepseek import (
    DeepSeekV4Renderer,
    dsml_tools_block,
    parse_deepseek_content_blocks,
    strip_deepseek_thinking_from_text,
)
from river_client.renderers.ergo import ErgoRenderer, parse_ergo_content_blocks
from river_client.renderers.glm52 import Glm52Renderer
from river_client.renderers.harmony_v1 import (
    HARMONY_V1_TOKENS,
    HarmonyV1Renderer,
    HarmonyV1StreamParser,
    is_harmony_v1_tokenizer,
)
from river_client.renderers.glm53_text import Glm53Renderer
from river_client.renderers.nemotron import Nemotron35Renderer, NemotronSuperVLRenderer
from river_client.renderers.glm53 import Glm53FlashRenderer, parse_glm53_content_blocks
from river_client.renderers.kimi import (
    KimiRenderer,
    kimi_image_token_count,
    parse_kimi_k2_content_blocks,
)
from river_client.renderers.kimi_k3 import KimiK3Renderer
from river_client.renderers.mistral5 import (
    Mistral5Renderer,
    TekkenImageConfig,
    TekkenTokenizer,
    parse_mistral5_content_blocks,
    pixtral_image_grid,
    pixtral_image_token_count,
    pixtral_image_token_ids,
)
from river_client.renderers.muse_spark import MuseSparkRenderer
from river_client.renderers.qwen3 import (
    QWEN38_REASONING_EFFORT_INSTRUCTIONS,
    Qwen35DisableThinkingRenderer,
    Qwen35Renderer,
)
from river_client.renderers.qwen3_vl import Qwen35VLRenderer
from river_client.renderers.qwen4 import (
    QWEN4_REASONING_EFFORT_INSTRUCTIONS,
    Qwen4Renderer,
    Qwen4VLRenderer,
    parse_qwen4_content_blocks,
    parse_qwen4_response_ids,
)
from river_client.renderers.ripple import RippleRenderer, parse_ripple_content_blocks


def _is_qwen35_template(name_lower: str) -> bool:
    """Detect checkpoints sharing Qwen3.5's text and tool rendering."""
    if "qwen3-vl" in name_lower:
        return True
    # Chat-template reuse does not imply support for image inputs.
    # Enumerate versions so a new minor cannot silently inherit the template.
    if "qwen3.5" in name_lower or "qwen3_5" in name_lower:
        return True
    if "qwen3.6" in name_lower or "qwen3_6" in name_lower:
        return True
    if _is_qwen38_template(name_lower):
        return True
    return False


def _is_qwen38_template(name_lower: str) -> bool:
    """Detect checkpoints using the revised Qwen3.8 chat template.

    The 27B and Flash-Next checkpoints share these rendering contracts,
    independent of their different model architectures:

    * ``reasoning_effort`` (new, default ``xhigh``) prepends a fixed
      instruction to the system turn — see
      ``qwen3.QWEN38_REASONING_EFFORT_INSTRUCTIONS``.
    * ``preserve_thinking`` flipped to default-on, i.e. reasoning blocks
      from earlier assistant turns stay in the rendered history.

    Rendering a 3.8 checkpoint with the 3.6 defaults yields a prompt prefix
    the model was never post-trained on, so this is a correctness gate, not
    a cosmetic one.
    """
    return "qwen3.8" in name_lower or "qwen3_8" in name_lower


def _is_qwen4(name_lower: str) -> bool:
    """Detect Qwen4 checkpoints (``Qwen/Qwen4-35B-A3B`` and aliases)."""
    return _has_joined_segments(name_lower, "qwen4")


def _is_kimi(name_lower: str) -> bool:
    """Detect Kimi K2.x checkpoints by segment-anchored name matching.

    Covers ``nvidia/Kimi-K2.6-NVFP4`` (and hyphen-suffixed deployment
    aliases like ``-131K``), ``moonshotai/Kimi-K2.6``, and the K2.5
    generation, which shares the chat template, ``<|media_pad|>`` id and
    MoonViT processor. The rule is identical to the api-server's
    ``image_placeholder_token_id_for_model`` anchoring — a segment of
    ``kimi`` or ``kimi<digit>…`` — so client-side renderer selection and
    server-side ingress can never disagree on family membership
    (``kimiko`` is rejected by both; a future ``kimi2`` is accepted by
    both).
    """
    segments = re.split(r"[^a-z0-9]", name_lower)
    return any(
        seg == "kimi" or (seg.startswith("kimi") and seg[4:5].isdigit())
        for seg in segments
    )


def _is_kimi_k3(name_lower: str) -> bool:
    return _has_joined_segments(name_lower, "kimik3") or _has_joined_segments(
        name_lower, "kimik31"
    )


def _has_joined_segments(name_lower: str, target: str) -> bool:
    """Whether adjacent name segments join to ``target``.

    This matches River API ingress: separators and common deployment suffixes
    are accepted, while a longer unrelated segment such as paglm53flash is
    not.
    """
    segments = [segment for segment in re.split(r"[^a-z0-9]+", name_lower) if segment]
    return any(
        "".join(segments[start : start + width]) == target
        for width in range(1, 5)
        for start in range(len(segments) - width + 1)
    )


def _is_harmony_template(template: object) -> bool:
    """Whether a checkpoint's chat template writes harmony-v1 messages.

    The same rule River's serving stack applies.
    """
    return isinstance(template, str) and all(
        marker in template for marker in ("<|start|>", "<|channel|>", "<|message|>")
    )


def _is_glm53_flash(name_lower: str) -> bool:
    """Detect GLM-5.3 Flash deployment aliases by normalized name segments."""
    return _has_joined_segments(name_lower, "glm53flash")


def _is_glm54(name_lower: str) -> bool:
    """Detect GLM-5.4 deployment aliases by normalized name segments.

    GLM-5.4 ships GLM-5.3 Flash's chat template, image tokens and image
    processor, so it renders with ``Glm53FlashRenderer``.
    """
    return _has_joined_segments(name_lower, "glm54")


def _is_ripple_65b(name_lower: str) -> bool:
    """Detect Ripple-65B (``ricursiveAI/Ripple-65B-Preview`` and its aliases)."""
    return _has_joined_segments(name_lower, "ripple65b")


def _is_deepseek_v4(name_lower: str) -> bool:
    """Detect DeepSeek V4 checkpoints by name.

    Same substring rule as river-serve's ``model_family.detect_family``, so
    client-side renderer selection and server-side family dispatch can never
    disagree. Covers ``deepseek-ai/DeepSeek-V4-Flash-0731`` and quantized
    twins that keep the ``DeepSeek-V4`` infix.

    V3-lineage checkpoints are deliberately excluded: they share the
    ``<｜User｜>``/``<｜Assistant｜>`` markers but have no thinking mode and no
    DSML tools, so rendering them as V4 would put tokens in the prompt that
    the model was never trained on.
    """
    return "deepseek-v4" in name_lower


def _is_deepseek_v41(name_lower: str) -> bool:
    """Detect DeepSeek V4.1 checkpoints by name (``deepseek-ai/DeepSeek-V4.1-Flash``).

    Checked before :func:`_is_deepseek_v4`, whose substring it also matches:
    V4.1 needs its own encoder format (spaced DSML tags, the numeric effort
    prefix, ``<｜System｜>`` framing), and rendering it as V4 silently builds
    prompts the model was never trained on.
    """
    return "deepseek-v4.1" in name_lower


_DSV41_1214 = "deepseek-ai/deepseek-v4.1-flash-1214"


def _is_deepseek_v41_1214(name_lower: str) -> bool:
    """Detect ``deepseek-ai/DeepSeek-V4.1-Flash-1214`` by its exact name.

    1214 renders V4.1's text but tokenizes only template-written control
    tokens as control tokens. It takes no deployment aliases and is never
    selected for 1017 or the base V4.1-Flash.
    """
    return name_lower == _DSV41_1214


def _reject_deepseek_v41_1214_variant(model_name: str) -> None:
    """Refuse any other name that names 1214.

    Such a name would otherwise fall back to the V4.1 text renderer, which
    reads control-token spellings that a 1214 reply quotes as structure.
    """
    name_lower = model_name.lower()
    if _DSV41_1214.rsplit("/", 1)[-1] in name_lower and not _is_deepseek_v41_1214(
        name_lower
    ):
        raise ValueError(
            f"Unsupported model: {model_name}. DeepSeek-V4.1-Flash-1214 is "
            "selected only by its exact name, deepseek-ai/DeepSeek-V4.1-Flash-1214."
        )


def _is_muse_spark(name_lower: str) -> bool:
    """Detect Muse Spark checkpoints (``meta-models/Muse-Spark-Open-816B-A42B``)."""
    segments = [segment for segment in re.split(r"[^a-z0-9]+", name_lower) if segment]
    return any(
        segments[index : index + 2] == ["muse", "spark"]
        for index in range(len(segments) - 1)
    )


def _is_ergo(name_lower: str) -> bool:
    """Detect Amazon Ergo checkpoints (``Amazon-FMR/Ergo`` and its aliases).

    Anchored to alphanumeric segments so unrelated words such as
    ``org/ergonomic-model`` never match.
    """
    segments = [segment for segment in re.split(r"[^a-z0-9]+", name_lower) if segment]
    return "ergo" in segments


def _is_nemochonk(name_lower: str) -> bool:
    """Detect Mistral 5 / NemoChonk checkpoints by joined alphanumeric segments."""
    return _has_joined_segments(name_lower, "nemochonk") or _has_joined_segments(
        name_lower, "mistral5flash"
    )


def get_renderer(
    model_name: str,
    *,
    thinking: bool | None = None,
    strip_thinking_from_history: bool | None = None,
    tokenizer: Tokenizer | None = None,
    tokenizer_revision: str | None = None,
    reasoning_effort: str | None = None,
) -> Renderer:
    """Create a renderer by auto-detecting the model family.

    Loads the tokenizer (if not provided) and selects the correct
    renderer class based on the model name.

    Args:
        model_name: HuggingFace model name (e.g., "Qwen/Qwen3.6-35B-A3B-FP8").
        thinking: Whether to enable thinking mode. None (default) auto-detects
            from model naming heuristics. Explicitly set to override.
        strip_thinking_from_history: For thinking-enabled renderers, whether
            to strip <think> blocks from non-last assistant messages. None
            (default) takes the model family's own default — True for
            Qwen3.5/3.6, Kimi K2 and Nemotron, False for GLM5.2, Qwen3.8, Kimi K3
            and Ripple.
            RL continuations preserve the already sampled token prefix.
        tokenizer: Pre-loaded tokenizer. If None, loads via AutoTokenizer.
        tokenizer_revision: Optional immutable Hugging Face revision used when
            loading the tokenizer.
        reasoning_effort: Qwen3.8 accepts ``xhigh`` (default), ``medium`` or
            ``low``. GLM5.2 accepts ``max`` (default) or ``high``.
            GLM-5.3 Flash, GLM-5.4 and Kimi K3 accept ``max`` (default), ``high``
            or ``low``.
            DeepSeek V4.1 accepts ``low``, ``high`` (default) or ``max``.
            Muse Spark accepts ``low``, ``medium``, ``high`` or ``xhigh``
            (default).
            None takes the family default. Passing it
            for a family whose template has no such control is an error
            rather than a silent no-op.

    Returns:
        Configured Renderer instance.

    Raises:
        ValueError: If the model family is not supported, or if
            ``reasoning_effort`` is set for a family that does not have it.
    """
    _reject_deepseek_v41_1214_variant(model_name)
    if tokenizer is None:
        # Route through the River tokenizer loader so hyphen-suffixed
        # deployment aliases (e.g. ``nvidia/Kimi-K2.6-NVFP4-131K``)
        # resolve to their canonical tokenizer repo instead of 404ing.
        from river_client.tokenizers import load_tokenizer

        tokenizer = load_tokenizer(
            base_model=model_name,
            revision=tokenizer_revision,
        )

    name_lower = model_name.lower()
    # harmony-v1 is a format, not a model family. Its markers share the
    # tokenizer's special block with other formats' markers, so the pinned
    # vocabulary selects it only with a harmony-v1 chat template or name.
    if is_harmony_v1_tokenizer(tokenizer) and (
        _is_harmony_template(getattr(tokenizer, "chat_template", None))
        or _has_joined_segments(name_lower, "harmonyv1")
    ):
        return HarmonyV1Renderer(
            tokenizer,
            thinking=True if thinking is None else thinking,
            reasoning_effort=reasoning_effort,
            strip_thinking_from_history=bool(strip_thinking_from_history),
        )
    is_qwen38 = _is_qwen38_template(name_lower)
    is_k3 = _is_kimi_k3(name_lower)
    is_dsv41 = _is_deepseek_v41(name_lower)
    is_glm53 = _is_glm53_flash(name_lower) or _is_glm54(name_lower)

    model_stem = name_lower.rsplit("/", 1)[-1]
    if not is_glm53 and (model_stem == "glm-5.3" or model_stem.startswith("glm-5.3-")):
        return Glm53Renderer(
            tokenizer,
            thinking=True if thinking is None else thinking,
            strip_thinking_from_history=False
            if strip_thinking_from_history is None
            else strip_thinking_from_history,
            reasoning_effort="max" if reasoning_effort is None else reasoning_effort,
        )

    is_glm52 = "glm-5.2" in name_lower or "glm52" in name_lower
    if is_glm52:
        return Glm52Renderer(
            tokenizer,
            thinking=True if thinking is None else thinking,
            strip_thinking_from_history=False
            if strip_thinking_from_history is None
            else strip_thinking_from_history,
            reasoning_effort=reasoning_effort or "max",
        )

    if _is_ripple_65b(name_lower):
        if reasoning_effort is not None or thinking is False:
            raise ValueError(
                f"{model_name}'s chat template has no reasoning_effort or "
                f"thinking switch; the model decides whether to reason."
            )
        return RippleRenderer(
            tokenizer,
            strip_thinking_from_history=bool(strip_thinking_from_history),
        )

    if _is_muse_spark(name_lower):
        if thinking is False:
            raise ValueError(
                "Muse Spark has no thinking switch; use reasoning_effort='low' "
                "for short reasoning."
            )
        return MuseSparkRenderer(
            tokenizer,
            reasoning_effort=reasoning_effort or "xhigh",
            strip_thinking_from_history=bool(strip_thinking_from_history),
        )

    if _is_nemochonk(name_lower):
        if thinking is False:
            raise ValueError(
                "Mistral 5 / NemoChonk has no thinking=False switch; use "
                "reasoning_effort='low', 'high', or 'max'."
            )
        return Mistral5Renderer(
            tokenizer,
            reasoning_effort=reasoning_effort or "high",
            strip_thinking_from_history=bool(strip_thinking_from_history),
        )

    if _is_qwen4(name_lower):
        return Qwen4VLRenderer(
            tokenizer,
            thinking=thinking,
            reasoning_effort=reasoning_effort,
            strip_thinking_from_history=(
                False
                if strip_thinking_from_history is None
                else strip_thinking_from_history
            ),
        )

    if reasoning_effort is not None and not (
        is_qwen38 or is_k3 or is_glm53 or is_dsv41
    ):
        raise ValueError(
            f"reasoning_effort is not supported for {model_name}. Only the "
            f"Qwen3.8, GLM-5.2, GLM-5.3 Flash, GLM-5.4, Kimi K3 and DeepSeek V4.1 chat "
            f"templates define it; Qwen3.5/3.6, Kimi K2 and DeepSeek V4 have no "
            f"equivalent control, so setting it here would be silently dropped."
        )

    if _is_ergo(name_lower):
        return ErgoRenderer(
            tokenizer,
            thinking=True if thinking is None else thinking,
            strip_thinking_from_history=(
                False
                if strip_thinking_from_history is None
                else strip_thinking_from_history
            ),
        )

    if "nemotron-3.5-lightning" in name_lower or "nemotron-3.5-super-vl" in name_lower:
        renderer = (
            NemotronSuperVLRenderer
            if "nemotron-3.5-super-vl" in name_lower
            else Nemotron35Renderer
        )
        return renderer(
            tokenizer,
            thinking=True if thinking is None else thinking,
            strip_thinking_from_history=True
            if strip_thinking_from_history is None
            else strip_thinking_from_history,
        )

    if _is_qwen35_template(name_lower):
        return Qwen35VLRenderer(
            tokenizer,
            # 3.8 defaults ``preserve_thinking`` on, which is the inverse of
            # this flag; 3.5/3.6 default it off.
            strip_thinking_from_history=(
                not is_qwen38
                if strip_thinking_from_history is None
                else strip_thinking_from_history
            ),
            thinking=True if thinking is None else thinking,
            reasoning_effort=((reasoning_effort or "xhigh") if is_qwen38 else None),
        )

    if is_glm53:
        if _is_glm54(name_lower) and thinking is False:
            raise ValueError(
                f"{model_name}'s chat template always opens a reasoning block "
                "and has no thinking switch; use reasoning_effort instead."
            )
        return Glm53FlashRenderer(
            tokenizer,
            reasoning_effort="max" if reasoning_effort is None else reasoning_effort,
            thinking=True if thinking is None else thinking,
            strip_thinking_from_history=(
                False
                if strip_thinking_from_history is None
                else strip_thinking_from_history
            ),
        )

    if is_k3:
        return KimiK3Renderer(
            tokenizer,
            thinking=True if thinking is None else thinking,
            strip_thinking_from_history=(
                False
                if strip_thinking_from_history is None
                else strip_thinking_from_history
            ),
            reasoning_effort="max" if reasoning_effort is None else reasoning_effort,
        )

    if _is_kimi(name_lower):
        return KimiRenderer(
            tokenizer,
            strip_thinking_from_history=(
                True
                if strip_thinking_from_history is None
                else strip_thinking_from_history
            ),
            thinking=True if thinking is None else thinking,
        )

    if _is_deepseek_v4(name_lower):
        return DeepSeekV4Renderer(
            tokenizer,
            # The reference encoders drop history reasoning by default.
            strip_thinking_from_history=(
                True
                if strip_thinking_from_history is None
                else strip_thinking_from_history
            ),
            thinking=True if thinking is None else thinking,
            v41=is_dsv41,
            v41_1214=_is_deepseek_v41_1214(name_lower),
            reasoning_effort=reasoning_effort if is_dsv41 else None,
        )

    raise ValueError(
        f"Unsupported model: {model_name}. "
        f"Supported families: Qwen3.5 / Qwen3.6 / Qwen3.8 (e.g. "
        f"Qwen/Qwen3.8-27B-FP8), Kimi K2.5/K2.6 (e.g. "
        f"nvidia/Kimi-K2.6-NVFP4), Kimi K3 (moonshotai/Kimi-K3), GLM-5.3 Flash (e.g. "
        f"zai-org/GLM-5.3-Flash), GLM-5.4, DeepSeek V4 / V4.1 (e.g. "
        f"deepseek-ai/DeepSeek-V4.1-Flash), GLM-5.2, Muse Spark (e.g. "
        f"meta-models/Muse-Spark-Open-816B-A42B) and Nemotron 3.5 Lightning. Construct a renderer "
        f"directly, e.g., Qwen35VLRenderer(tokenizer) / Glm53FlashRenderer(tokenizer) / "
        f"KimiRenderer(tokenizer) / DeepSeekV4Renderer(tokenizer)."
    )


__all__ = [
    # Content types
    "ContentPart",
    "ImagePart",
    "Message",
    "ParsedResponse",
    "Renderer",
    "TextPart",
    "ThinkingPart",
    # Chunk types for the multimodal wire format
    "EncodedTextChunk",
    "ImageChunk",
    "ModelInputChunk",
    # Training/inference output types
    "SamplePrompt",
    "TrainingExample",
    # Tooling
    "Tokenizer",
    "ToolCall",
    "ToolSpec",
    "TrainOnWhat",
    "UnparsedToolCall",
    # Concrete renderers
    "DeepSeekV4Renderer",
    "ErgoRenderer",
    "Glm53FlashRenderer",
    "Glm52Renderer",
    "Glm53Renderer",
    "HARMONY_V1_TOKENS",
    "HarmonyV1Renderer",
    "HarmonyV1StreamParser",
    "is_harmony_v1_tokenizer",
    "Nemotron35Renderer",
    "NemotronSuperVLRenderer",
    "KimiRenderer",
    "KimiK3Renderer",
    "Mistral5Renderer",
    "MuseSparkRenderer",
    "TekkenImageConfig",
    "TekkenTokenizer",
    "QWEN38_REASONING_EFFORT_INSTRUCTIONS",
    "QWEN4_REASONING_EFFORT_INSTRUCTIONS",
    "Qwen35DisableThinkingRenderer",
    "Qwen35Renderer",
    "Qwen35VLRenderer",
    "Qwen4Renderer",
    "Qwen4VLRenderer",
    "RippleRenderer",
    "dsml_tools_block",
    "parse_deepseek_content_blocks",
    "parse_ergo_content_blocks",
    "parse_glm53_content_blocks",
    "parse_kimi_k2_content_blocks",
    "parse_mistral5_content_blocks",
    "parse_qwen4_content_blocks",
    "parse_qwen4_response_ids",
    "parse_ripple_content_blocks",
    "strip_deepseek_thinking_from_text",
    # Factory
    "get_renderer",
    # Construction helpers
    "image_part",
    "image_part_size",
    "kimi_image_token_count",
    "pixtral_image_grid",
    "pixtral_image_token_count",
    "pixtral_image_token_ids",
    # Generic content utilities
    "get_text_content",
    "remove_thinking",
]
