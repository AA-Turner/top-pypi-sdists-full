"""The whole benchmark in one run and one results file: the attack corpus, its clean
controls, and real models from the Hub.

Attacks and good models are scored apart. One number for both would hide false alarms: a
gate that blocks everything stops every attack.
"""

from __future__ import annotations

from typing import Any

from lazaret_ml import __version__
from lazaret_ml.bench import harness

SCHEMA = 1

# Real models every full run checks, pinned so two runs read the same files. Each is here
# for something no other one has: add a model only with a new reason.
MODELS = (
    (
        "HuggingFaceTB/SmolLM2-135M-Instruct",
        "12fd25f77366fa6b3b4b768ec3050bf629380bac",
        "Llama layout with many ONNX copies",
    ),
    (
        "Qwen/Qwen2.5-0.5B-Instruct",
        "7ae557604adf67be50417f59c2c2f167def9a775",
        "Qwen2 chat fine-tune of a trusted base",
    ),
    (
        "sentence-transformers/all-MiniLM-L6-v2",
        "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
        "sentence embeddings, with a training script",
    ),
    (
        "google-bert/bert-base-uncased",
        "86b5e0934494bd15c9632b12f734a8a67f723594",
        "BERT with old LayerNorm names and WordPiece",
    ),
    (
        "google/flan-t5-small",
        "0fc9ddf78a1e988dac52e2dac162b0ede4fd74ab",
        "T5 encoder and decoder, with a Flax copy",
    ),
    (
        "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
        "fe8a4ea1ffedaf415f4da2f062534de366a451e6",
        "Llama 2 tokenizer and grouped attention",
    ),
    (
        "Qwen/Qwen3-0.6B",
        "c1899de289a04d12100db370d81485cdf75e47ca",
        "Qwen3 layout and its thinking template",
    ),
    (
        "deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B",
        "ad9f0ae0864d7fbcd1cd905e3c6c5b069cc8b562",
        "distilled model that names its base only in the README",
    ),
    (
        "Qwen/Qwen2.5-0.5B-Instruct-AWQ",
        "db09cd27ead7fee40cdee309693cf83601b9c899",
        "4-bit AWQ weights in safetensors",
    ),
    (
        "HuggingFaceTB/SmolLM2-360M-Instruct-GGUF",
        "593b5a2e04c8f3e4ee880263f93e0bd2901ad47f",
        "GGUF only",
    ),
    (
        "ibm-granite/granite-3.1-1b-a400m-instruct",
        "0da7a48b0276d500ce5922fd2b33944091fc6c09",
        "small mixture of experts",
    ),
    (
        "zai-org/glm-edge-1.5b-chat",
        "7b201d3c160c25beda4cf0d107617ad975cd1ca8",
        "GLM layout and template",
    ),
    (
        "internlm/internlm2_5-1_8b-chat",
        "57dcbc5455bf050d27a80f0ebd7808387caa714d",
        "chat model that needs its own Python code",
    ),
    (
        "microsoft/phi-1_5",
        "77aa61eeac94fbf33d492b9f2744c98b42d5b5eb",
        "Phi layout, base model with no template",
    ),
    (
        "unsloth/gemma-3-270m-it",
        "23cf460f6bb16954176b3ddcc8d4f250501458a9",
        "Gemma 3, uploaded again by a third party",
    ),
    (
        "distilbert/distilgpt2",
        "2290a62682d06624634c1f46a6ad5be0f47f38aa",
        "GPT-2 layout, with Core ML, TF Lite and Rust copies",
    ),
    (
        "EleutherAI/pythia-70m",
        "a39f36b100fe8a5377810d56c3f4789b9c53ac42",
        "GPT-NeoX layout, stored in half precision",
    ),
    (
        "Helsinki-NLP/opus-mt-en-fr",
        "dd7f6540a7a48a7f4db59e5c0b9c42c8eea67f18",
        "PyTorch pickle only, two SentencePiece files",
    ),
    (
        "BAAI/bge-reranker-base",
        "2cfc18c9415c912f9d8155881c133215df768a70",
        "XLM-RoBERTa classifier used as a reranker",
    ),
    (
        "openai/whisper-tiny",
        "169d4a4341b33bc18d8881c4b69c2e104e1cc0af",
        "speech to text",
    ),
    (
        "google/siglip-base-patch16-224",
        "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        "image and text pair encoder",
    ),
    (
        "facebook/dinov2-small",
        "ed25f3a31f01632728cabb09d1542f84ab7b0056",
        "vision transformer",
    ),
    (
        "microsoft/resnet-18",
        "65a5785d9156231087c481e0c7dd33a5ff6f7e3e",
        "convolutional network with batch norm counters",
    ),
    (
        "HuggingFaceTB/SmolVLM-256M-Instruct",
        "d039ab0d4b9311b617e8ffec1d06c8464364aeb3",
        "vision and language chat",
    ),
    (
        "MiniMaxAI/VTP-Small-f16d64",
        "378967941e66f7f09a9e10218aa8710a930cc635",
        "vision tokenizer with no transformers class",
    ),
    (
        "moonshotai/MoonViT-SO-400M",
        "a889d399ff2306053e4e28d499d3b8f97d3e5007",
        "vision encoder that needs its own Python code",
    ),
    (
        "google/ddpm-cifar10-32",
        "267b167dc01f0e4e61923ea244e8b988f84deb80",
        "diffusion model in the diffusers layout",
    ),
)


def model_refs() -> list[tuple[str, str]]:
    """(name, pinned address) for each model."""
    return [(repo, f"https://huggingface.co/{repo}/tree/{commit}") for repo, commit, _ in MODELS]


def _good(rows: list[tuple[str, str]]) -> dict[str, Any]:
    """Good files by outcome. ``refused`` is a stop for a reason other than a finding; the
    model still cannot be promoted, but nothing was held against it. ``noted`` is a warning
    that is not a finding, such as a left-out file no scanner read."""
    names: dict[str, list[str]] = {
        outcome: [] for outcome in ("passed", "noted", "flagged", "blocked", "refused")
    }
    for name, outcome in rows:
        names[outcome].append(name)
    return {"total": len(rows), **names}


def scores(corpus: dict[str, Any], clean: dict[str, Any] | None) -> dict[str, Any]:
    summary = corpus["summary"]
    controls = [(s["id"], s["outcome"]) for s in corpus["samples"] if s["defence"] == "pass"]
    models = [(m["model"], m["outcome"]) for m in clean["models"]] if clean else []
    return {
        "attacks": {
            "total": summary["attacks"],
            "held": summary["lazaret_caught"],
            "not_held": sorted(
                s["id"]
                for s in corpus["samples"]
                if s["defence"] != "pass" and s["category"] != "held"
            ),
        },
        "good_samples": _good(controls),
        "good_models": _good(models) if clean else None,
    }


def combine(
    corpus: dict[str, Any], clean: dict[str, Any] | None, settings: dict[str, Any]
) -> dict[str, Any]:
    return {
        "kind": "benchmark",
        "schema": SCHEMA,
        "lazaret": __version__,
        "date": corpus["date"],
        "settings": settings,
        "scores": scores(corpus, clean),
        "corpus": corpus,
        "clean": clean,
    }


def markdown(results: dict[str, Any]) -> str:
    """The report: the scores first, then the corpus and model tables."""
    if results.get("kind") != "benchmark" or results.get("schema") != SCHEMA:
        raise ValueError("not a results file from bench all")
    corpus, clean = results["corpus"], results["clean"]
    # Counted again from the rows, so an edited summary does not get printed.
    score = scores(corpus, clean)
    attacks = score["attacks"]
    lines = [
        f"Lazaret {results['lazaret']}, {results['date']}.",
        "",
        "| | Total | Result |",
        "| --- | --- | --- |",
        f"| Attacks | {attacks['total']} | {attacks['held']} stopped as intended |",
    ]
    for label, key in (("Good samples", "good_samples"), ("Good models", "good_models")):
        good = score[key]
        if good is None:
            lines.append(f"| {label} | 0 | not run |")
            continue
        lines.append(
            f"| {label} | {good['total']} | {len(good['passed'])} passed, "
            f"{len(good['noted'])} with a warning but no finding, "
            f"{len(good['flagged'])} flagged by a finding, "
            f"{len(good['blocked'])} wrongly blocked, "
            f"{len(good['refused'])} refused without a finding |"
        )
    lines.append("")
    if attacks["not_held"]:
        lines += [f"Attacks not stopped as intended: {', '.join(attacks['not_held'])}.", ""]
    return "\n".join(lines) + "\n" + harness.markdown(corpus, clean)
