"""A folder's ``tokenizer.json`` as transformers loads it, its config applied.

The platform loads the shipped ``tokenizer.json`` alone, so a config beside the
original that changes the ids is only seen by loading the folder whole.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast


def folder_reference(
    folder: Path, config: Mapping[str, Any], alone: Any, sidecars: Sequence[str]
) -> tuple[str, Any, list[str]]:
    """The tokenizer ``AutoTokenizer`` builds from ``folder``: its name for the
    finding, the tokenizer, and the tokens to sample.

    ``alone`` is the folder's ``tokenizer.json`` loaded with no config. It stands
    in, under a name that says so, for a tokenizer that is the model's own code,
    which tracebloc does not run. A token neither the file nor a ``sidecars`` file
    names is a default the class invents, not the peer's, so it is not sampled.
    """
    from transformers import AutoTokenizer

    shipped: dict[str, int] = alone.get_vocab()
    try:
        # transformers leaves ``from_pretrained`` untyped.
        read = AutoTokenizer.from_pretrained(str(folder), trust_remote_code=False)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
        loaded = cast(Any, read)
    except ValueError:
        if not config.get("auto_map"):
            raise
        name = "tokenizer.json alone (its tokenizer class is the model's own code)"
        return name, alone, list(shipped)
    paths = [folder / name for name in sidecars if (folder / name).is_file()]
    declared = json.dumps([json.loads(p.read_text(encoding="utf-8")) for p in paths])
    vocab: dict[str, int] = loaded.get_vocab()
    tokens = [t for t in vocab if t in shipped or json.dumps(t) in declared]
    return "AutoTokenizer", loaded, tokens
