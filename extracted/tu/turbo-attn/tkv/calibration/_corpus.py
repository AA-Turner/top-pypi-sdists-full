#!/usr/bin/env python3
"Load calibration corpora and tokenize them into a blended stream."

import json
import os

import torch

# Coarse English chars-per-token estimate used to pre-filter C4 docs for
# "long enough" before tokenization (with slack). This is an English-text
# heuristic; CJK / code corpora have a very different ratio.
_CHARS_PER_TOKEN_EST = 6


def _build_long_prompts(tokenizer, num_prompts: int, full_len: int, device: str) -> torch.Tensor:
    "Build a batch of fixed-length token prompts from C4 text."
    import random

    random.seed(0)
    target_chars = full_len * _CHARS_PER_TOKEN_EST
    try:
        from datasets import load_dataset

        ds = load_dataset("allenai/c4", "en", split="validation", streaming=True)
        texts: list[str] = []
        for ex in ds:
            if len(texts) >= num_prompts:
                break
            t = ex.get("text") or ""
            if len(t) >= target_chars:
                texts.append(t)
        if len(texts) < num_prompts:
            print(
                f"  warn: only {len(texts)} long C4 docs found; padding with shorter ones",
                flush=True,
            )
            for ex in ds:
                if len(texts) >= num_prompts:
                    break
                t = ex.get("text") or ""
                if len(t) > 0:
                    texts.append(t)
    except Exception as e:
        print(f"  warn: datasets unavailable ({e}); using synthetic text.", flush=True)
        texts = ["The quick brown fox jumps over the lazy dog. " * 1000] * num_prompts

    while len(texts) < num_prompts:
        texts.append(texts[-1] if texts else "x" * target_chars)

    batches = []
    for t in texts[:num_prompts]:
        ids = tokenizer(
            t,
            return_tensors="pt",
            truncation=True,
            max_length=full_len,
            padding="max_length",
        ).input_ids
        batches.append(ids)
    return torch.cat(batches, dim=0).to(device)


def _load_wikitext_text() -> str:
    "Load training text from the wikitext-2-raw-v1 corpus."
    from datasets import load_dataset

    ds = load_dataset("wikitext", "wikitext-2-raw-v1", split="train")
    return "\n".join(t for t in ds["text"] if t.strip())


def _c4_hub_cache_roots() -> list[str]:
    "Return candidate Hugging Face cache roots for C4."
    from huggingface_hub.constants import HF_HUB_CACHE

    home = os.environ.get("HF_HOME", "")
    roots = [
        HF_HUB_CACHE,
        os.environ.get("HF_DATASETS_CACHE", ""),
        os.path.join(home, "hub") if home else "",
        os.path.expanduser("~/.cache/huggingface/hub"),
        "/root/.cache/huggingface/hub",
    ]
    seen: set[str] = set()
    out: list[str] = []
    for r in roots:
        if r and r not in seen:
            seen.add(r)
            out.append(r)
    return out


def _load_c4_text(max_chars: int = 2_000_000) -> str:
    "Load C4 English text from local Hugging Face cache shards."
    import glob
    import gzip

    roots = _c4_hub_cache_roots()
    files: list[str] = []
    for root in roots:
        en = os.path.join(root, "datasets--allenai--c4", "snapshots", "*", "en")
        files = sorted(glob.glob(os.path.join(en, "c4-validation.*.json.gz"))) or sorted(
            glob.glob(os.path.join(en, "c4-train.*.json.gz"))
        )
        if files:
            break
    if not files:
        searched = "\n  ".join(f"{r}/datasets--allenai--c4" for r in roots)
        raise RuntimeError(
            f"c4 calibration corpus not found in any HF cache. Searched:\n  "
            f"{searched}\nPoint HF_HOME or HF_DATASETS_CACHE at a cache "
            f"containing allenai/c4 — calibration never downloads from the Hub."
        )
    acc: list[str] = []
    total = 0
    for f in files:
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                t = json.loads(line).get("text") or ""
                if not t:
                    continue
                acc.append(t)
                total += len(t)
                if total >= max_chars:
                    return "\n".join(acc)
    return "\n".join(acc)


def _load_gsm8k_text(num_examples: int = 8000) -> str:
    "Load examples from the cached GSM8K training split as text."
    import glob

    from datasets import Dataset

    pats = [
        os.path.join(
            os.environ.get("HF_HOME", ""), "datasets/openai___gsm8k/main/*/*/gsm8k-train.arrow"
        ),
        "/root/.cache/huggingface/datasets/openai___gsm8k/main/*/*/gsm8k-train.arrow",
    ]
    paths = [p for pat in pats for p in glob.glob(pat)]
    if not paths:
        raise FileNotFoundError(f"No cached GSM8K train arrow matched {pats}")
    ds = Dataset.from_file(paths[0])
    n = min(num_examples, len(ds))
    return "\n\n".join(
        f"Question: {ds[i]['question']}\nAnswer: {ds[i]['answer']}" for i in range(n)
    )


def _load_code_text(max_chars: int = 2_000_000) -> str:
    "Load Python code text from the-stack dataset."
    from datasets import load_dataset

    ds = load_dataset("bigcode/the-stack", data_dir="data/python", split="train", streaming=True)
    acc, total = [], 0
    for row in ds:
        t = row.get("content") or ""
        if not t:
            continue
        acc.append(t)
        total += len(t)
        if total >= max_chars:
            break
    return "\n\n".join(acc)


#: Per-process cache of a corpus' FULL tokenized token stream, keyed by
#: ``(corpus_name, id(tokenizer))``. ``build_corpus_tokens`` is called once
#: per calibration ROW, with the same tokenizer instance reused across every
#: row — and each call otherwise reloads the corpus from disk AND retokenizes
#: the WHOLE blob from scratch just to slice out a couple thousand tokens via
#: a different seed-derived offset, so a basket pays that cost once per row
#: for identical text. Caching the tokenized stream makes it one load and one
#: tokenization per (corpus, tokenizer). ``id(tokenizer)``
#: is a safe cache key here — a fresh tokenizer object gets a fresh id, so a
#: model swap or a differently-configured tokenizer never hits a stale
#: entry; only the same object (this loop's actual pattern) does.
_CORPUS_TOKEN_CACHE: dict[tuple[str, int], torch.Tensor] = {}


def build_corpus_tokens(
    tokenizer,
    corpora: list[str],
    n_tokens_total: int,
    seed: int,
) -> torch.Tensor:
    "Load, tokenize, and concatenate the requested calibration corpora."
    per_corpus = max(64, n_tokens_total // len(corpora))
    pieces: list[torch.Tensor] = []
    for name in corpora:
        cache_key = (name, id(tokenizer))
        ids = _CORPUS_TOKEN_CACHE.get(cache_key)
        if ids is None:
            if name == "c4":
                text = _load_c4_text()
            elif name == "wikitext":  # eval corpus — control only, NOT for production calib
                text = _load_wikitext_text()
            elif name == "gsm8k":
                text = _load_gsm8k_text()
            elif name == "code":
                text = _load_code_text()
            else:
                raise ValueError(
                    f"Unknown corpus: {name}. Toy renders (chat/code-snippets/math) "
                    f"were REMOVED — use proper datasets: c4, gsm8k, code."
                )
            ids = tokenizer(text, return_tensors="pt").input_ids[0]
            _CORPUS_TOKEN_CACHE[cache_key] = ids
        # Hash-shift the start of long corpora so each (corpus, run) sees
        # a different segment without changing the corpus size budget.
        n_have = ids.shape[0]
        take = min(per_corpus, n_have)
        if n_have > take:
            offset = (seed * 7919) % (n_have - take)
        else:
            offset = 0
        pieces.append(ids[offset : offset + take])
    return torch.cat(pieces, dim=0).unsqueeze(0)
