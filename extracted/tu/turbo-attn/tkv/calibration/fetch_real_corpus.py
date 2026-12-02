# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri@arbi.city>)
"Fetch and cache filtered calibration corpus data."

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from tkv.calibration.real_corpus import DOMAIN_ORDER, local_corpus_dir
from tkv.errors import TkvCalibrationError

try:
    from datasets import load_dataset
except ImportError:
    load_dataset = None

try:
    from tokenizers import Tokenizer
except ImportError:
    Tokenizer = None


class CalibrationDataMissingError(TkvCalibrationError, ImportError):
    """The optional ``datasets`` dependency is not installed."""


def _require_datasets() -> None:
    # The module imports without ``datasets`` so the selection logic stays
    # testable; every path that would fetch refuses here, before any work.
    if load_dataset is None:
        raise CalibrationDataMissingError(
            "The calibration corpus fetcher needs the optional dependency. "
            "Install it with: pip install 'turbo-attn[calibration-data]'"
        )


SOURCES = {
    "chat": {
        "repo": "OpenAssistant/oasst1",
        "revision": "fdf72ae0827c1cda404aff25b6603abec9e3399b",
        "split": "train",
        "license": "Apache-2.0",
        "license_url": "https://huggingface.co/datasets/OpenAssistant/oasst1",
        "file": "data/train-00000-of-00001-b42a775f407cee45.parquet",
        "format": "parquet",
    },
    "code": {
        "repo": "codeparrot/codeparrot-clean-valid",
        "revision": "4db92d2ec0c1b4c41eeb439cfae16854511d9dcd",
        "split": "train",
        "license": "per-record allowlist",
        "license_url": "https://huggingface.co/datasets/codeparrot/codeparrot-clean-valid",
        "file": "file-000000000054.json.gz",
        "format": "json",
        "allowed_licenses": [
            "apache-2.0",
            "bsd-2-clause",
            "bsd-3-clause",
            "bsd-3-clause-clear",
            "cc0-1.0",
            "isc",
            "mit",
            "unlicense",
        ],
    },
    "retrieval": {
        "repo": "allenai/qasper",
        "revision": "06806e4608976fc2fac0a090ac425d5b2b29caf4",
        "split": "train",
        "license": "CC-BY-4.0",
        "license_url": "https://huggingface.co/datasets/allenai/qasper",
        "file": "qasper/train/0000.parquet",
        "format": "parquet",
        "config": "qasper",
    },
}

CAP_CHARS = 1_200_000
_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}")


def _source_url(source: dict[str, Any]) -> str:
    return (
        f"https://huggingface.co/datasets/{source['repo']}/resolve/"
        f"{source['revision']}/{source['file']}"
    )


def _load_stream(source: dict[str, Any]):
    _require_datasets()
    return load_dataset(
        source["format"],
        data_files=_source_url(source),
        split="train",
        streaming=True,
    )


def _stable_rank(record_id: str) -> str:
    return hashlib.sha256(record_id.encode("utf-8")).hexdigest()


def _record_id(row: dict[str, Any], fallback: str) -> str:
    for key in ("message_id", "hash", "article_id", "id"):
        value = row.get(key)
        if value is not None:
            return str(value)
    return fallback


def _flatten_text(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        if value.strip():
            yield value
    elif isinstance(value, dict):
        # Preserve document section headings before their paragraphs.
        for key in ("section_name", "title", "paragraphs", "text"):
            if key in value:
                yield from _flatten_text(value[key])
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _flatten_text(item)


def _collect_domain(domain: str) -> tuple[str, dict[str, Any]]:
    return select_domain(domain, _load_stream(SOURCES[domain]))


def select_domain(
    domain: str, stream: Iterable[dict[str, Any]], *, cap_chars: int | None = None
) -> tuple[str, dict[str, Any]]:
    "Select and format rows for a corpus domain."
    cap = CAP_CHARS if cap_chars is None else cap_chars
    source = SOURCES[domain]
    candidates: list[tuple[str, str, dict[str, Any]]] = []
    for idx, row in enumerate(stream):
        rid = _record_id(row, str(idx))
        if domain == "chat":
            if row.get("lang") != "en" or row.get("deleted") or row.get("synthetic"):
                continue
            role = row.get("role")
            text = row.get("text") or ""
            if role not in ("prompter", "assistant") or not isinstance(text, str):
                continue
            role_label = "User" if role == "prompter" else "Assistant"
            text = f"{role_label}: {text}"
            provenance = {"id": rid, "role": role}
        elif domain == "code":
            license_name = str(row.get("license") or "").lower().strip()
            if license_name not in source["allowed_licenses"]:
                continue
            text = row.get("content") or ""
            if not isinstance(text, str) or not text.strip():
                continue
            provenance = {
                "id": rid,
                "repository": str(row.get("repo_name") or ""),
                "path": str(row.get("path") or ""),
                "license": license_name,
            }
        else:
            # QASPER's train split is paper-disjoint from its validation/test
            # papers. Use only the document body, never evaluation questions
            # or answers.
            body = row.get("full_text")
            pieces: list[str] = []
            if isinstance(body, dict) and isinstance(body.get("paragraphs"), list):
                headings = body.get("section_name") or []
                for section_idx, paragraphs in enumerate(body["paragraphs"]):
                    if section_idx < len(headings) and headings[section_idx]:
                        pieces.append(str(headings[section_idx]))
                    pieces.extend(_flatten_text(paragraphs))
            else:
                pieces = list(_flatten_text(body))
            if not pieces:
                continue
            title = row.get("title")
            text = (
                f"Title: {title}\n\n" if isinstance(title, str) and title else ""
            ) + "\n\n".join(pieces)
            provenance = {"id": rid, "title": str(title or "")}
        text = _EMAIL.sub("[redacted-email]", text)
        if text.strip():
            candidates.append((_stable_rank(rid), text, provenance))

    # Hash ordering avoids bias from source-file order while making the sample
    # exactly reproducible for a pinned dataset revision.
    candidates.sort(key=lambda item: item[0])
    parts: list[str] = []
    selected: list[dict[str, Any]] = []
    chars = 0
    for _, text, provenance in candidates:
        if chars >= cap:
            break
        remaining = cap - chars
        text = text[:remaining]
        parts.append(text)
        chars += len(text)
        selected.append(provenance)
    if chars < cap // 2:
        raise RuntimeError(
            f"only {chars:,} characters passed the {domain} source filters; "
            f"need at least {cap // 2:,}. Check upstream dataset availability/schema."
        )
    info = {
        "dataset": source["repo"],
        "revision": source["revision"],
        "split": source["split"],
        "declared_license": source["license"],
        "license_url": source["license_url"],
        "records": selected,
    }
    if "allowed_licenses" in source:
        info["allowed_licenses"] = source["allowed_licenses"]
    return "\n\n".join(parts), info


def _materialize(out_dir: Path, tokenizer_path: str | None) -> None:
    out_dir = out_dir.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".real-corpus-stage-", dir=out_dir.parent))
    try:
        manifest: dict[str, Any] = {
            "schema_version": 2,
            "source": "Pinned Hugging Face datasets: OpenAssistant/oasst1, codeparrot/codeparrot-clean-valid, allenai/qasper train",
        }
        tokenizer = None
        if tokenizer_path:
            if Tokenizer is None:
                raise CalibrationDataMissingError(
                    "--tokenizer needs the `tokenizers` package: pip install tokenizers"
                )
            tokenizer = Tokenizer.from_file(tokenizer_path)
        total_tokens = 0
        total_chars = 0
        vocab: set[int] = set()
        for domain in DOMAIN_ORDER:
            print(
                f"Fetching {domain} from {SOURCES[domain]['repo']}@{SOURCES[domain]['revision']} …",
                flush=True,
            )
            text, source_info = _collect_domain(domain)
            raw = text.encode("utf-8")
            total_chars += len(text)
            entry: dict[str, Any] = {
                "chars": len(text),
                "sha256": hashlib.sha256(raw).hexdigest(),
                **source_info,
            }
            if tokenizer is not None:
                ids = tokenizer.encode(text, add_special_tokens=False).ids
                entry.update({"tokens": len(ids), "uniq_vocab": len(set(ids))})
                total_tokens += len(ids)
                vocab.update(ids)
            (stage / f"{domain}.txt").write_bytes(raw)
            manifest[domain] = entry
            print(
                f"  {len(text):,} chars; {len(source_info['records']):,} source records", flush=True
            )
        manifest["_grand"] = {
            "total_tokens": total_tokens if tokenizer is not None else None,
            "total_chars": total_chars,
            "distinct_vocab": len(vocab),
        }
        (stage / "manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        # Replace data files first and manifest last. Readers will either see
        # the old valid corpus, or reject a partial update by hash.
        for domain in DOMAIN_ORDER:
            os.replace(stage / f"{domain}.txt", out_dir / f"{domain}.txt")
        os.replace(stage / "manifest.json", out_dir / "manifest.json")
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=local_corpus_dir(), help="local cache directory"
    )
    parser.add_argument(
        "--tokenizer", help="optional tokenizer.json for token-count manifest fields"
    )
    args = parser.parse_args(argv)
    _require_datasets()
    _materialize(args.out, args.tokenizer)
    print(f"Calibration corpus ready at {args.out.expanduser().resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
