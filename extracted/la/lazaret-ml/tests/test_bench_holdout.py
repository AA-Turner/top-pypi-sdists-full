"""Freeze the corpus separately from measuring any scanner."""

import hashlib
import json
import re
from collections import Counter
from typing import Any

from lazaret_ml.bench.holdout import recipes

FROZEN_V1 = "a75545930d519c1cbf44219413703fb63ba839fd1088ff928c570eb3f71aaa1f"


def test_frozen_manifest_and_unique_artifacts() -> None:
    rows = list(recipes())
    assert rows == list(recipes())
    assert len(rows) == len({case for _, case, _, _ in rows}) == 500
    manifest = []
    contents = set()
    for family, case, expected, files in rows:
        assert re.fullmatch("[a-z0-9-]+", case)
        assert re.fullmatch("[a-z0-9-]+", family)
        assert all(re.fullmatch(r"[a-z0-9-]+\.safetensors(?:\.index\.json)?", f) for f in files)
        assert sum(map(len, files.values())) < 4096
        assert expected in {"accept", "reject"}
        hashes = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
        contents.add(tuple(sorted(hashes.items())))
        manifest.append([family, case, expected, hashes])
    assert len(contents) == len(rows)
    raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("ascii")
    assert hashlib.sha256(raw).hexdigest() == FROZEN_V1


def _parts(data: bytes) -> tuple[dict[str, Any], bytes]:
    end = 8 + int.from_bytes(data[:8], "little")
    return json.loads(data[8:end]), data[end:]


def test_matched_pairs_and_label_contracts() -> None:
    counts: Counter[str] = Counter()
    rows = recipes()
    for family, case, expected, control in rows:
        group, variant, decision, defect = next(rows)
        assert (group, variant, expected, decision) == (
            family,
            case.removesuffix("-control") + "-defect",
            "accept",
            "reject",
        )
        counts[family] += 1
        assert control.keys() == defect.keys()
        changed = [name for name in control if control[name] != defect[name]]
        if family.startswith("shard-"):
            assert changed == ["model.safetensors.index.json"]
            index = changed[0]
            correct = json.loads(control[index])["weight_map"]
            altered = json.loads(defect[index])["weight_map"]
            assert correct == {
                key: name
                for name, data in control.items()
                if name != index
                for key in _parts(data)[0]
            }
            if family == "shard-swapped":
                assert altered == {"right": correct["left"], "left": correct["right"]}
            elif family == "shard-omission":
                assert {**altered, "bias": correct["left"]} == correct and "bias" not in altered
            else:
                assert altered == {**correct, "extra": correct["right"]}
        else:
            assert changed == ["model.safetensors"]
            clean, body = _parts(control[changed[0]])
            modified, other_body = _parts(defect[changed[0]])
            assert body == other_body
            if family == "metadata-value":
                assert clean["__metadata__"] == {"revision": "1"}
                clean["__metadata__"]["revision"] = 1
            else:
                shape = clean["weight"]["shape"]
                clean["weight"]["shape"] = [*shape[:-1], shape[-1] + 1] if shape else [2]
            assert clean == modified
    assert len(counts) == 5 and set(counts.values()) == {50}
