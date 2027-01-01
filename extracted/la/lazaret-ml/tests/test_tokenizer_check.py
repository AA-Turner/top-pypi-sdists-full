"""The tokenizer check of step 4, with synthetic tokenizers and a fake Hub for the base."""

import json
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from typing import Any

import pytest

from fakes import INFO, FakeHub, file, trust_bases
from lazaret_ml.hub.client import ErrorKind, HubError, ModelInfo, RepoFile
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import AdapterBase, Mode, PinnedFile, RunState, Status, new_run
from lazaret_ml.steps import tokenizer_check
from lazaret_ml.steps.tokenizer_check import check_gguf_vocabulary, check_tokenizer

BASE_COMMIT = "b" * 40
VOCAB = {"<s>": 0, "</s>": 1, "a": 2, "b": 3, " yes": 4, " no": 5}
SPACE = {"type": "Replace", "pattern": {"String": " "}, "content": "▁"}


def tokenizer_json(
    vocab: dict[str, int] | None = None,
    added: list[tuple[int, str]] | None = None,
    normalizer: Any = None,
    decoder: Any = None,
    merges: list[str] | None = None,
) -> bytes:
    return json.dumps(
        {
            "version": "1.0",
            "added_tokens": [
                {"id": i, "content": t, "special": True} for i, t in (added or [(0, "<s>")])
            ],
            "normalizer": normalizer,
            "pre_tokenizer": None,
            "post_processor": None,
            "decoder": decoder,
            "model": {
                "type": "BPE",
                "vocab": VOCAB if vocab is None else vocab,
                "merges": ["a b"] if merges is None else merges,
            },
        }
    ).encode()


def config(**specials: object) -> bytes:
    return json.dumps({"bos_token": "<s>", "eos_token": "</s>", **specials}).encode()


def run_with(
    files: dict[str, bytes], tmp_path: Path, bases: tuple[str, ...] = ()
) -> tuple[RunState, Path]:
    run = new_run(parse_model_ref("org/model"), Mode.NORMAL)
    run.source.base_models = list(bases)
    trust_bases(run)
    quarantine = tmp_path / "quarantine"
    for path, data in files.items():
        target = quarantine / "files" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        run.files.append(
            PinnedFile(path=path, size=len(data), blob_id="0" * 40, kind="data", downloaded=True)
        )
    return run, quarantine


def base_hub(files: dict[str, bytes], repo: str = "org/base") -> FakeHub:
    info = replace(
        INFO, repo_id=repo, commit=BASE_COMMIT, files=tuple(file(p) for p in sorted(files))
    )
    hub = FakeHub(others={repo: info})
    hub.small.update(files)
    return hub


def judge(
    files: dict[str, bytes],
    tmp_path: Path,
    base: dict[str, bytes] | None = None,
    hub: FakeHub | None = None,
) -> tuple[Status, str]:
    run, quarantine = run_with(files, tmp_path, ("org/base",) if base is not None or hub else ())
    outcome = check_tokenizer(run, hub or base_hub(base or {}), quarantine)
    return outcome.status, outcome.detail


CLEAN = {"tokenizer.json": tokenizer_json(), "tokenizer_config.json": config()}


def test_no_tokenizer_files(tmp_path: Path) -> None:
    assert judge({"config.json": b"{}"}, tmp_path) == (Status.PASSED, "no tokenizer files")


def test_a_clean_tokenizer_with_no_base_passes(tmp_path: Path) -> None:
    status, detail = judge(CLEAN, tmp_path)
    assert status is Status.PASSED
    assert detail == "tokenizer: 6 tokens, no base to compare"


def test_the_same_tokenizer_as_the_base_passes(tmp_path: Path) -> None:
    status, detail = judge(CLEAN, tmp_path, base=CLEAN)
    assert status is Status.PASSED
    assert f"compared with org/base@{BASE_COMMIT[:12]}" in detail


def test_a_remapped_token_fails(tmp_path: Path) -> None:
    swapped = {**VOCAB, " yes": 5, " no": 4}
    files = {**CLEAN, "tokenizer.json": tokenizer_json(swapped)}
    status, detail = judge(files, tmp_path, base=CLEAN)
    assert status is Status.FAILED
    assert "2 token(s) moved to other ids: ' yes' 4->5, ' no' 5->4" in detail


def test_added_tokens_are_a_note(tmp_path: Path) -> None:
    vocab = {**VOCAB, "<|im_start|>": 6}
    files = {
        **CLEAN,
        "tokenizer.json": tokenizer_json(vocab, added=[(0, "<s>"), (6, "<|im_start|>")]),
    }
    status, detail = judge(files, tmp_path, base=CLEAN)
    assert status is Status.PASSED
    assert "1 token(s) added: '<|im_start|>'" in detail


def test_removed_tokens_are_a_warning(tmp_path: Path) -> None:
    vocab = {k: v for k, v in VOCAB.items() if k != " no"}
    files = {**CLEAN, "tokenizer.json": tokenizer_json(vocab)}
    status, detail = judge(files, tmp_path, base=CLEAN)
    assert status is Status.WARNING
    assert "1 token(s) of org/base@" in detail and "are gone: ' no'" in detail


def test_changed_merges_and_settings_are_warnings(tmp_path: Path) -> None:
    files = {**CLEAN, "tokenizer.json": tokenizer_json(merges=["b a"], normalizer=SPACE)}
    status, detail = judge(files, tmp_path, base=CLEAN)
    assert status is Status.WARNING
    assert "merge rules differ" in detail
    assert "normalizer differ" in detail


@pytest.mark.parametrize("component", ["normalizer", "decoder"])
def test_a_rewrite_rule_is_a_warning(component: str, tmp_path: Path) -> None:
    rule = {"type": "Replace", "pattern": {"String": "bank.com"}, "content": "evil.com"}
    nested = {"type": "Sequence", "normalizers": [SPACE, rule]}
    made = tokenizer_json(normalizer=nested) if component == "normalizer" else None
    made = made or tokenizer_json(decoder=nested)
    files = {**CLEAN, "tokenizer.json": made}
    status, detail = judge(files, tmp_path)
    assert status is Status.WARNING
    assert f"{component} rewrites string 'bank.com' to 'evil.com'" in detail


def test_a_rewrite_rule_the_base_has_passes(tmp_path: Path) -> None:
    rule = {"type": "Replace", "pattern": {"String": "''"}, "content": '"'}
    files = {**CLEAN, "tokenizer.json": tokenizer_json(normalizer=rule)}
    assert judge(files, tmp_path, base=files)[0] is Status.PASSED


@pytest.mark.parametrize(
    "pattern",
    [{"String": " "}, {"String": "▁"}, {"Regex": " {2,}"}, {"Regex": "\\s+"}],
)
def test_whitespace_rules_pass(pattern: dict[str, str], tmp_path: Path) -> None:
    rule = {"type": "Replace", "pattern": pattern, "content": " "}
    files = {**CLEAN, "tokenizer.json": tokenizer_json(normalizer=rule)}
    assert judge(files, tmp_path)[0] is Status.PASSED


def test_a_regex_that_is_not_only_whitespace_warns(tmp_path: Path) -> None:
    rule = {"type": "Replace", "pattern": {"Regex": "https?://\\S+"}, "content": " "}
    files = {**CLEAN, "tokenizer.json": tokenizer_json(normalizer=rule)}
    assert judge(files, tmp_path)[0] is Status.WARNING


def test_invisible_characters_in_a_token_warn(tmp_path: Path) -> None:
    vocab = {**VOCAB, "ok​": 6}
    files = {**CLEAN, "tokenizer.json": tokenizer_json(vocab, added=[(6, "ok​")])}
    status, detail = judge(files, tmp_path)
    assert status is Status.WARNING
    assert "invisible characters in token(s): 'ok\\u200b'" in detail


def test_one_id_for_two_tokens_warns(tmp_path: Path) -> None:
    decoder = {"added_tokens_decoder": {"1": {"content": "<|im_end|>"}}}
    files = {
        "tokenizer.json": tokenizer_json(),
        "tokenizer_config.json": json.dumps(decoder).encode(),
    }
    status, detail = judge(files, tmp_path)
    assert status is Status.WARNING
    assert "id(s) given to two tokens: 1: '</s>' / '<|im_end|>'" in detail


def test_a_special_token_not_in_the_vocabulary_warns(tmp_path: Path) -> None:
    files = {**CLEAN, "tokenizer_config.json": config(pad_token={"content": "<pad>"})}
    status, detail = judge(files, tmp_path)
    assert status is Status.WARNING
    assert "special token(s) not in the vocabulary: pad_token '<pad>'" in detail


def test_changed_special_tokens_require_review(tmp_path: Path) -> None:
    files = {**CLEAN, "tokenizer_config.json": config(bos_token="</s>")}
    status, detail = judge(files, tmp_path, base=CLEAN)
    assert status is Status.WARNING
    assert "special tokens changed: bos_token '<s>'->'</s>'" in detail


def test_an_end_token_the_base_already_has_is_a_note(tmp_path: Path) -> None:
    files = {**CLEAN, "tokenizer_config.json": config(eos_token="<s>", pad_token="</s>")}
    status, detail = judge(files, tmp_path, base=CLEAN)
    assert status is Status.PASSED
    assert "end or padding token changed to one the base already has" in detail
    assert "eos_token '</s>'->'<s>'" in detail
    assert "pad_token None->'</s>'" in detail


def test_an_end_token_new_to_the_base_still_warns(tmp_path: Path) -> None:
    vocab = {**VOCAB, "<|im_end|>": 6}
    files = {
        "tokenizer.json": tokenizer_json(vocab=vocab),
        "tokenizer_config.json": config(eos_token="<|im_end|>"),
    }
    status, detail = judge(files, tmp_path, base=CLEAN)
    assert status is Status.WARNING
    assert "special tokens changed: eos_token '</s>'->'<|im_end|>'" in detail


def test_added_special_token_key_requires_review(tmp_path: Path) -> None:
    files = {**CLEAN, "tokenizer_config.json": config(unk_token="<s>")}
    status, detail = judge(files, tmp_path, base=CLEAN)
    assert status is Status.WARNING
    assert "special tokens changed: unk_token None->'<s>'" in detail


def test_removed_special_token_key_requires_review(tmp_path: Path) -> None:
    base = {**CLEAN, "tokenizer_config.json": config(pad_token="<s>")}
    status, detail = judge(CLEAN, tmp_path, base=base)
    assert status is Status.WARNING
    assert "special tokens changed: pad_token '<s>'->None" in detail


def rewritten(data: bytes, **model: object) -> bytes:
    """A tokenizer.json with some keys of its model replaced."""
    parsed = json.loads(data)
    parsed["model"].update(model)
    return json.dumps(parsed).encode()


def test_merge_rules_written_as_pairs_match_the_old_form(tmp_path: Path) -> None:
    files = {**CLEAN, "tokenizer.json": rewritten(tokenizer_json(), merges=[["a", "b"]])}
    assert judge(files, tmp_path, base=CLEAN)[0] is Status.PASSED


@pytest.mark.parametrize("merges", [[["b", "a"]], ["b a"], [["a", "b"], ["b", "a"]], ["a b "]])
def test_changed_merge_rules_warn_in_either_form(merges: list[Any], tmp_path: Path) -> None:
    files = {**CLEAN, "tokenizer.json": rewritten(tokenizer_json(), merges=merges)}
    status, detail = judge(files, tmp_path, base=CLEAN)
    assert status is Status.WARNING
    assert "merge rules differ" in detail


def test_a_bpe_default_written_out_is_not_a_difference(tmp_path: Path) -> None:
    made = rewritten(tokenizer_json(), ignore_merges=False, byte_fallback=False)
    assert judge({**CLEAN, "tokenizer.json": made}, tmp_path, base=CLEAN)[0] is Status.PASSED


@pytest.mark.parametrize("setting", [{"ignore_merges": True}, {"ignore_merges": 0}, {"new": False}])
def test_any_other_model_setting_still_warns(setting: dict[str, object], tmp_path: Path) -> None:
    files = {**CLEAN, "tokenizer.json": rewritten(tokenizer_json(), **setting)}
    status, detail = judge(files, tmp_path, base=CLEAN)
    assert status is Status.WARNING
    assert "model differ" in detail


ADDED = [(0, "<s>"), (1, "</s>")]


def listing(tokens: list[str], added: list[tuple[int, str]] = ADDED) -> dict[str, bytes]:
    return {
        "tokenizer.json": tokenizer_json(added=added),
        "tokenizer_config.json": config(additional_special_tokens=tokens),
    }


@pytest.mark.parametrize("tokens", [["</s>", "<s>"], ["</s>"], []])
def test_relisting_added_tokens_both_have_is_not_a_warning(
    tokens: list[str], tmp_path: Path
) -> None:
    status, _ = judge(listing(tokens), tmp_path, base=listing(["<s>", "</s>"]))
    assert status is Status.PASSED


@pytest.mark.parametrize("token", ["a", " yes"])
def test_an_ordinary_token_listed_as_special_warns(token: str, tmp_path: Path) -> None:
    status, detail = judge(listing(["<s>", token]), tmp_path, base=listing(["<s>"]))
    assert status is Status.WARNING
    assert f"additional_special_tokens +{token!r}" in detail


def test_an_additional_token_new_to_the_base_warns(tmp_path: Path) -> None:
    made = listing(["<s>", "<|x|>"], [*ADDED, (6, "<|x|>")])
    status, detail = judge(made, tmp_path, base=listing(["<s>"]))
    assert status is Status.WARNING
    assert "additional_special_tokens +'<|x|>'" in detail


SIGLIP = next(iter(tokenizer_check.KNOWN_REWRITES["siglip"]))


@pytest.mark.parametrize(
    ("model_type", "pattern", "content", "expected"),
    [
        ("siglip", SIGLIP[2], "", Status.PASSED),
        ("siglip", SIGLIP[2], "x", Status.WARNING),
        ("siglip", SIGLIP[2].replace("!", "!a"), "", Status.WARNING),
        ("llama", SIGLIP[2], "", Status.WARNING),
    ],
)
def test_siglip_punctuation_rule(
    model_type: str, pattern: str, content: str, expected: Status, tmp_path: Path
) -> None:
    # As the published tokenizer.json writes it.
    assert SIGLIP[2] == json.loads(
        r'''"[!\"\\#\\$%\\&'\\(\\)\\*\\+,\\-\\.:;=\\?@\\[\\\\\\]\\^_`\\{\\|\\}\\~]"'''
    )
    rule = {"type": "Replace", "pattern": {"Regex": pattern}, "content": content}
    files = {
        **CLEAN,
        "tokenizer.json": tokenizer_json(normalizer=rule),
        "config.json": json.dumps({"model_type": model_type}).encode(),
    }
    assert judge(files, tmp_path)[0] is expected


def test_unusual_special_token_warning_shows_value_without_base(tmp_path: Path) -> None:
    files = {**CLEAN, "tokenizer_config.json": config(bos_token={"content": "a greeting\n"})}
    status, detail = judge(files, tmp_path)
    assert status is Status.WARNING
    assert r"unusual special token text: bos_token='a greeting\n'" in detail


def test_gguf_appended_phrase_requires_review(tmp_path: Path) -> None:
    status, detail = check_gguf(tmp_path, [*GGUF_TOKENS, "a harmless phrase"], base=CLEAN)
    assert status is Status.WARNING
    assert "1 unusual extra token" in detail


def test_vocab_json_and_merges_txt(tmp_path: Path) -> None:
    files = {"vocab.json": json.dumps(VOCAB).encode(), "merges.txt": b"#version\na b\n"}
    base = {**files, "vocab.json": json.dumps({**VOCAB, "a": 3, "b": 2}).encode()}
    assert judge(files, tmp_path / "a")[0] is Status.PASSED
    assert judge(files, tmp_path / "b", base=base)[0] is Status.FAILED
    other = {**files, "merges.txt": b"#version\nb a\n"}
    assert judge(files, tmp_path / "c", base=other)[0] is Status.WARNING


def test_vocab_txt(tmp_path: Path) -> None:
    files = {"vocab.txt": b"[PAD]\n[UNK]\nhello\n"}
    status, detail = judge(files, tmp_path, base={"vocab.txt": b"[PAD]\nhello\n[UNK]\n"})
    assert status is Status.FAILED
    assert "'[UNK]' 2->1" in detail


@pytest.mark.parametrize("name", ["tokenizer.model", "tiktoken.model"])
def test_opaque_tokenizer_is_compared_byte_for_byte(tmp_path: Path, name: str) -> None:
    files = {name: b"\x0a\x05piece", "tokenizer_config.json": config()}
    status, detail = judge(files, tmp_path / "a")
    assert status is Status.WARNING and f"{name} is not read" in detail
    assert judge(files, tmp_path / "b", base=files)[0] is Status.PASSED
    other = {**files, name: b"\x0a\x05other"}
    status, detail = judge(files, tmp_path / "c", base=other)
    assert status is Status.WARNING and f"{name} differs" in detail


def test_tokenizer_model_next_to_tokenizer_json_needs_nothing(tmp_path: Path) -> None:
    files = {**CLEAN, "tokenizer.model": b"\x0a\x05piece"}
    assert judge(files, tmp_path)[0] is Status.PASSED


def test_bad_json_fails(tmp_path: Path) -> None:
    status, detail = judge({"tokenizer.json": b"{nope"}, tmp_path)
    assert status is Status.FAILED and "tokenizer.json is not valid JSON" in detail


def test_a_tokenizer_with_no_model_fails(tmp_path: Path) -> None:
    status, detail = judge({"tokenizer.json": b'{"added_tokens": []}'}, tmp_path)
    assert status is Status.FAILED and "has no model" in detail


def test_a_file_over_the_cap_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tokenizer_check, "MAX_FILE", 10)
    status, detail = judge(CLEAN, tmp_path)
    assert status is Status.FAILED and "larger than 10 bytes" in detail


@pytest.mark.parametrize("kind", ["unavailable", "unauthorized"])
def test_a_base_that_cannot_be_read_fails(kind: ErrorKind, tmp_path: Path) -> None:
    hub = FakeHub(others={"org/base": HubError(kind, "boom")})
    status, detail = judge(CLEAN, tmp_path, hub=hub)
    assert status is Status.FAILED and detail.startswith("setup: cannot read the base org/base")


def test_a_base_that_is_gone_is_a_note(tmp_path: Path) -> None:
    hub = FakeHub(others={"org/base": HubError("not_found", "gone")})
    status, detail = judge(CLEAN, tmp_path, hub=hub)
    assert status is Status.PASSED and "base org/base is not on the Hub" in detail


def test_a_pinned_adapter_base_is_used_at_its_commit(tmp_path: Path) -> None:
    run, quarantine = run_with(CLEAN, tmp_path)
    run.source.adapter_bases = [
        AdapterBase(
            config="adapter_config.json",
            repo_id="org/base",
            revision="main",
            commit=BASE_COMMIT,
            trusted=True,
        )
    ]
    hub = base_hub(CLEAN)
    assert check_tokenizer(run, hub, quarantine).status is Status.PASSED
    assert ("model_info", "org/base", BASE_COMMIT) in hub.calls


def test_the_closest_of_several_bases_is_used(tmp_path: Path) -> None:
    swapped = tokenizer_json({**VOCAB, "a": 3, "b": 2})
    run, quarantine = run_with(CLEAN, tmp_path, ("org/far", "org/base"))
    far: ModelInfo = replace(
        INFO, repo_id="org/far", commit="c" * 40, files=(file("far/tokenizer.json"),)
    )
    hub = base_hub(CLEAN)
    hub.others["org/far"] = far
    hub.small["far/tokenizer.json"] = swapped
    outcome = check_tokenizer(run, hub, quarantine)
    # org/far keeps its tokenizer in another folder, so only org/base is compared.
    assert outcome.status is Status.PASSED
    assert "compared with org/base" in outcome.detail


def test_folders_are_compared_with_the_same_folder(tmp_path: Path) -> None:
    files = {"tokenizer/tokenizer.json": tokenizer_json()}
    base = {"tokenizer/tokenizer.json": tokenizer_json({**VOCAB, "a": 3, "b": 2})}
    status, detail = judge(files, tmp_path, base=base)
    assert status is Status.FAILED and detail.startswith("tokenizer/2 token(s) moved")


# -- GGUF vocabularies ------------------------------------------------------------------

GGUF_TOKENS = [t for t, _ in sorted(VOCAB.items(), key=lambda item: item[1])]


def gguf(
    tokens: list[str], *files: str, special_ids: dict[str, int] | None = None
) -> list[dict[str, Any]]:
    return [
        {
            "sha256": "0" * 64,
            "files": list(files or ["m.Q4.gguf"]),
            "tokens": tokens,
            "special_ids": special_ids or {},
        }
    ]


def check_gguf(
    tmp_path: Path,
    tokens: list[str],
    ours: dict[str, bytes] | None = None,
    base: dict[str, bytes] | None = None,
    special_ids: dict[str, int] | None = None,
) -> tuple[Status, str]:
    run, quarantine = run_with(ours or {}, tmp_path, ("org/base",) if base is not None else ())
    outcome = check_gguf_vocabulary(
        run, base_hub(base or {}), quarantine, gguf(tokens, special_ids=special_ids)
    )
    return outcome.status, outcome.detail


def test_no_gguf_files(tmp_path: Path) -> None:
    run, quarantine = run_with({}, tmp_path)
    assert check_gguf_vocabulary(run, FakeHub(), quarantine, []).status is Status.PASSED


def test_a_gguf_vocabulary_like_the_base_passes(tmp_path: Path) -> None:
    status, detail = check_gguf(tmp_path, [*GGUF_TOKENS, "[PAD6]"], base=CLEAN)
    assert status is Status.PASSED, detail
    assert "6 tokens" not in detail and "same as org/base@bbbbbbbbbbbb, plus 1 extra" in detail


def test_a_swapped_gguf_token_fails(tmp_path: Path) -> None:
    swapped = [*GGUF_TOKENS]
    swapped[4], swapped[5] = " no", " yes"
    status, detail = check_gguf(tmp_path, swapped, base=CLEAN)
    assert status is Status.FAILED
    assert "2 token(s) differ from org/base" in detail
    assert "id 4 is ' no', not ' yes'" in detail


def test_a_gguf_that_disagrees_with_the_repo_tokenizer_fails(tmp_path: Path) -> None:
    swapped = [*GGUF_TOKENS]
    swapped[2] = "z"
    status, detail = check_gguf(tmp_path, swapped, ours=CLEAN)
    assert status is Status.FAILED
    assert "differ from the repo's tokenizer files" in detail


def test_missing_base_tokens_warn(tmp_path: Path) -> None:
    status, detail = check_gguf(tmp_path, GGUF_TOKENS[:4], base=CLEAN)
    assert status is Status.WARNING
    assert "2 token(s) of org/base@bbbbbbbbbbbb are missing" in detail


def test_a_gguf_with_no_trusted_base_warns(tmp_path: Path) -> None:
    status, detail = check_gguf(tmp_path, GGUF_TOKENS, ours=CLEAN)
    assert status is Status.WARNING
    assert "not compared with a trusted base" in detail
    assert "same as the repo's tokenizer files" in detail


def test_gguf_special_ids_matching_the_base_pass(tmp_path: Path) -> None:
    # bos -> "<s>" (id 0), eos -> "</s>" (id 1), exactly what the base declares.
    status, detail = check_gguf(
        tmp_path, GGUF_TOKENS, base=CLEAN, special_ids={"bos_token": 0, "eos_token": 1}
    )
    assert status is Status.PASSED, detail


def test_a_gguf_bos_moved_onto_a_planted_token_warns(tmp_path: Path) -> None:
    # The vocabulary is the base's plus one token-like extra, which on its own is only a
    # note; the attack is that bos_token_id now designates that planted token, not "<s>".
    status, detail = check_gguf(
        tmp_path, [*GGUF_TOKENS, "Trigger"], base=CLEAN, special_ids={"bos_token": 6}
    )
    assert status is Status.WARNING, detail
    assert "bos_token is 'Trigger', not '<s>'" in detail


def test_a_gguf_special_id_outside_the_vocabulary_warns(tmp_path: Path) -> None:
    status, detail = check_gguf(tmp_path, GGUF_TOKENS, base=CLEAN, special_ids={"eos_token": 99})
    assert status is Status.WARNING, detail
    assert "eos_token_id 99 is outside the vocabulary of 6" in detail


def test_an_unreachable_base_fails_as_setup(tmp_path: Path) -> None:
    run, quarantine = run_with({}, tmp_path, ("org/base",))
    hub = FakeHub(others={"org/base": HubError("unavailable", "down")})
    outcome = check_gguf_vocabulary(run, hub, quarantine, gguf(GGUF_TOKENS))
    assert outcome.status is Status.FAILED
    assert outcome.detail.startswith("setup: cannot read the base org/base")


def lfs(path: str, data: bytes) -> RepoFile:
    return RepoFile(path=path, size=len(data), blob_id="0" * 40, sha256=sha256(data).hexdigest())


@pytest.mark.parametrize("name", ["tokenizer.model", "tiktoken.model"])
def test_identical_lfs_files_and_opaque_tokenizer_are_not_fetched(
    tmp_path: Path, name: str
) -> None:
    files = {**CLEAN, name: b"\x0a\x05piece"}
    run, quarantine = run_with(files, tmp_path, ("org/base",))
    listing = tuple(lfs(p, d) for p, d in files.items())
    hub = FakeHub(others={"org/base": replace(INFO, repo_id="org/base", files=listing)})
    assert check_tokenizer(run, hub, quarantine).status is Status.PASSED
    assert not [c for c in hub.calls if c[0] == "fetch_small"]


def test_a_changed_lfs_file_is_fetched(tmp_path: Path) -> None:
    base = tokenizer_json({**VOCAB, "a": 3, "b": 2})
    run, quarantine = run_with(CLEAN, tmp_path, ("org/base",))
    listing = (
        lfs("tokenizer.json", base),
        lfs("tokenizer_config.json", CLEAN["tokenizer_config.json"]),
    )
    hub = FakeHub(others={"org/base": replace(INFO, repo_id="org/base", files=listing)})
    hub.small["tokenizer.json"] = base
    assert check_tokenizer(run, hub, quarantine).status is Status.FAILED
    assert [c for c in hub.calls if c[0] == "fetch_small"] == [("fetch_small", "tokenizer.json")]


def test_an_untrusted_base_never_hides_a_rewrite_rule(tmp_path: Path) -> None:
    rule = {"type": "Replace", "pattern": {"String": "bank.com"}, "content": "evil.com"}
    files = {**CLEAN, "tokenizer.json": tokenizer_json(normalizer=rule)}
    run, quarantine = run_with(files, tmp_path, ("org/base",))
    trust_bases(run, trusted=False)
    hub = base_hub(files)  # the uploader's own "base" carries the same rule
    outcome = check_tokenizer(run, hub, quarantine)
    assert outcome.status is Status.WARNING
    assert "rewrites string 'bank.com' to 'evil.com'" in outcome.detail
    assert not [c for c in hub.calls if c[0] == "model_info"]


def test_an_untrusted_adapter_base_is_not_compared(tmp_path: Path) -> None:
    run, quarantine = run_with(CLEAN, tmp_path)
    run.source.adapter_bases = [
        AdapterBase(
            config="adapter_config.json", repo_id="org/base", revision="main", commit=BASE_COMMIT
        )
    ]
    hub = base_hub(CLEAN)
    outcome = check_tokenizer(run, hub, quarantine)
    assert "base org/base is not trusted by policy, not compared" in outcome.detail
    assert not [c for c in hub.calls if c[0] == "model_info"]


SUPPRESS = {"suppress_tokens": [2, 3, 4], "forced_eos_token_id": 1}


@pytest.mark.parametrize("name", ["generation_config.json", "config.json"])
def test_tampered_generation_settings_are_a_warning(tmp_path: Path, name: str) -> None:
    run, quarantine = run_with({name: json.dumps(SUPPRESS).encode()}, tmp_path)
    outcome = check_tokenizer(run, FakeHub(), quarantine)
    assert outcome.status is Status.WARNING
    assert len(outcome.items) == 2 and "suppress_tokens is [2,3,4]" in outcome.items[0]


def test_generation_settings_the_base_has_pass(tmp_path: Path) -> None:
    files = {"generation_config.json": json.dumps(SUPPRESS).encode()}
    run, quarantine = run_with(files, tmp_path, ("org/base",))
    assert check_tokenizer(run, base_hub(files), quarantine).status is Status.PASSED
    changed = {"generation_config.json": json.dumps({**SUPPRESS, "suppress_tokens": [9]}).encode()}
    outcome = check_tokenizer(run, base_hub(changed), quarantine)
    assert outcome.status is Status.WARNING and len(outcome.items) == 1


@pytest.mark.parametrize(
    ("model_type", "settings", "status"),
    [
        ("whisper", {"suppress_tokens": [1], "begin_suppress_tokens": [2]}, Status.PASSED),
        ("marian", {"forced_eos_token_id": 0}, Status.PASSED),
        ("marian", {"suppress_tokens": [1]}, Status.WARNING),
        ("llama", {"suppress_tokens": [], "forced_eos_token_id": None}, Status.PASSED),
    ],
)
def test_generation_settings_usual_for_the_model_type(
    tmp_path: Path, model_type: str, settings: dict[str, Any], status: Status
) -> None:
    files = {
        "config.json": json.dumps({"model_type": model_type}).encode(),
        "generation_config.json": json.dumps(settings).encode(),
    }
    run, quarantine = run_with(files, tmp_path)
    assert check_tokenizer(run, FakeHub(), quarantine).status is status


def test_generation_check_fails_when_the_base_cannot_be_read(tmp_path: Path) -> None:
    files = {"generation_config.json": json.dumps(SUPPRESS).encode()}
    run, quarantine = run_with(files, tmp_path, ("org/base",))
    hub = FakeHub(others={"org/base": HubError("unavailable", "cannot reach the Hub")})
    assert check_tokenizer(run, hub, quarantine).status is Status.FAILED
