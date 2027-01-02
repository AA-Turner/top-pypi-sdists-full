"""Corpus configuration: the generic layer that makes one document intelligence core serve any domain.

A *profile* holds defaults for a kind of corpus (a government portal, an enterprise document store). A *corpus* names a
profile, lists its sources and overrides whatever it needs. Profiles ship with the SDK (documents/profiles/*.yaml);
corpora live with the service that owns them (or in the tenant's config), e.g.:

    name: mdoner
    profile: government-portal
    sources:
      - id: mdoner
        seeds: [https://mdoner.gov.in]
        facets: {organisation: [MDoNER]}
    retrieval: {final_k: 6}
"""

from __future__ import annotations

import copy
from importlib import resources
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator

from guardianhub.documents.models import SourceSpec


class FacetRule(BaseModel):
    """Gives a document this label when it comes from one of the sources and has one of the words (documents/labels.py)."""
    value: str = Field(min_length=1, max_length=80)
    sources: List[str] = Field(default_factory=list)  # source ids (empty: any)
    words: List[str] = Field(default_factory=list)    # in the address or title; whole words, * for any letters

    @field_validator("value")
    @classmethod
    def _value_says_something(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("a rule needs a name for its label")
        return v.strip()

    @model_validator(mode="after")
    def _has_a_condition(self) -> "FacetRule":
        self.words = [w.strip() for w in self.words if w.strip()]
        self.sources = [s for s in self.sources if s]
        if not self.sources and not self.words:
            raise ValueError(f"rule for '{self.value}' needs a source or a word")
        for w in self.words:
            if len(w) > 100 or not any(ch.isalnum() for ch in w):
                raise ValueError(f"'{w[:40]}' is not a word to look for")
        return self


class FacetSpec(BaseModel):
    """A metadata dimension documents are tagged with and searches can filter on (state, scheme, department ...)."""
    name: str
    label: str = ""
    values: List[str] = Field(default_factory=list)   # known values (empty: open vocabulary)
    filterable: bool = True
    from_url: List[str] = Field(default_factory=list) # regexes with one group, read from the URL (e.g. /state/(\w+)/)
    rules: List[FacetRule] = Field(default_factory=list)   # the first that fits gives the document's one label

    @model_validator(mode="after")
    def _values_come_from_the_rules(self) -> "FacetSpec":
        if self.rules:
            self.values = list(dict.fromkeys(r.value for r in self.rules))
        return self


class ChunkingSettings(BaseModel):
    max_tokens: int = 380
    min_tokens: int = 40
    overlap_tokens: int = 50
    keep_tables_whole: bool = True
    max_table_tokens: int = 900     # larger tables are split by rows, repeating the header row
    join_tables_across_pages: bool = True    # parts of one table on following pages become one (documents/tables.py)


class EmbeddingSettings(BaseModel):
    model: str = "bge-m3"           # LiteLLM model group name
    dim: int = 1024
    max_input_tokens: int = 1024    # the model reads no further: passages are cut to fit
    sparse: bool = False            # the embedder also returns lexical (sparse) weights
    sparse_dim: int = 250002        # BGE-M3 vocabulary
    batch_size: int = 32            # most passages in one embedding request
    batch_chars: int = 20_000       # and most characters: big table passages go in smaller groups (0: no limit)
    query_prefix: str = ""          # e5-style models want "query: " / "passage: "
    passage_prefix: str = ""


class RetrievalSettings(BaseModel):
    dense_k: int = 40
    sparse_k: int = 40
    keyword_k: int = 40
    rrf_k: int = 60                 # reciprocal rank fusion constant
    weights: Dict[str, float] = Field(default_factory=lambda: {"dense": 1.0, "sparse": 1.0, "keyword": 0.8})
    rerank: bool = True
    rerank_model: str = "bge-reranker-v2-m3"
    rerank_top_n: int = 30
    final_k: int = 8
    recency_half_life_days: float = 365.0   # 0: no recency preference
    recency_weight: float = 0.15
    authority_weight: float = 0.10
    superseded_penalty: float = 0.5         # multiply a superseded document's score
    keyword_language: str = "simple"        # Postgres text search config ("simple" works for Devanagari)


class AnswerSettings(BaseModel):
    model: str = "judge"            # LiteLLM model group for answers
    min_support: float = 0.35       # below this top score, refuse instead of answering
    require_citations: bool = True
    max_context_chunks: int = 8
    refusal_message: str = "I could not find this in the official sources I have."
    fallback_contacts: List[str] = Field(default_factory=list)
    disclaimer: str = ""


class CrawlSettings(BaseModel):
    user_agent: str = "YantramOps-DocumentIntelligence/1.0"
    timeout_seconds: float = 30.0
    max_document_mb: float = 50.0
    document_types: List[str] = Field(default_factory=lambda: [
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".odt", ".csv"])
    withdraw_after_missed_runs: int = 2   # gone from the source this many runs in a row: withdraw from the index


class CorpusConfig(BaseModel):
    """Everything one corpus needs. Built from a profile plus the corpus's own overrides."""
    name: str
    profile: str = "default"
    description: str = ""
    languages: List[str] = Field(default_factory=lambda: ["en"])
    facets: List[FacetSpec] = Field(default_factory=list)
    sources: List[SourceSpec] = Field(default_factory=list)
    chunking: ChunkingSettings = Field(default_factory=ChunkingSettings)
    embedding: EmbeddingSettings = Field(default_factory=EmbeddingSettings)
    retrieval: RetrievalSettings = Field(default_factory=RetrievalSettings)
    answer: AnswerSettings = Field(default_factory=AnswerSettings)
    crawl: CrawlSettings = Field(default_factory=CrawlSettings)

    @field_validator("name")
    @classmethod
    def _name_is_an_identifier(cls, v: str) -> str:
        import re
        if not re.fullmatch(r"[a-z][a-z0-9_-]{1,62}", v):
            raise ValueError("corpus name: lowercase letters, digits, '-' or '_', starting with a letter")
        return v

    def source(self, source_id: str) -> SourceSpec:
        for s in self.sources:
            if s.id == source_id:
                return s
        raise KeyError(f"corpus '{self.name}' has no source '{source_id}'")

    def facet_names(self) -> List[str]:
        return [f.name for f in self.facets]


# ----------------------------------------------------------------------------- loading
def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    """Dicts merge key by key; lists and scalars in the override replace the base."""
    out = copy.deepcopy(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def builtin_profiles() -> List[str]:
    root = resources.files("guardianhub.documents") / "profiles"
    return sorted(p.name[:-5] for p in root.iterdir() if p.name.endswith(".yaml"))


def load_profile(name: str) -> Dict[str, Any]:
    """A built-in profile's settings (as a dict, so a corpus can override any part)."""
    if name == "default":
        return {}
    path = resources.files("guardianhub.documents") / "profiles" / f"{name}.yaml"
    if not path.is_file():
        raise KeyError(f"no document profile '{name}' (have: {', '.join(builtin_profiles())})")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    parent = data.pop("extends", None)
    return _deep_merge(load_profile(parent), data) if parent else data


def build_corpus(spec: Dict[str, Any]) -> CorpusConfig:
    """A corpus from its spec: the named profile's defaults with the spec laid over them."""
    spec = dict(spec)
    profile = spec.get("profile", "default")
    merged = _deep_merge(load_profile(profile), {k: v for k, v in spec.items()})
    merged["profile"] = profile
    return CorpusConfig.model_validate(merged)


def load_corpus(source: Union[str, Path, Dict[str, Any]]) -> CorpusConfig:
    """A corpus from a YAML file path, YAML text or an already-parsed dict."""
    if isinstance(source, dict):
        return build_corpus(source)
    text: Optional[str] = None
    if isinstance(source, Path) or (isinstance(source, str) and "\n" not in source and Path(source).is_file()):
        text = Path(source).read_text(encoding="utf-8")
    else:
        text = str(source)
    return build_corpus(yaml.safe_load(text) or {})
