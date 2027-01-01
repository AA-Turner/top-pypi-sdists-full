"""Choosing and pricing the GPU machine, and asking before it is rented."""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from fakes import FakeHub, FakeSandbox
from lazaret_ml import cli, notes, overview
from lazaret_ml.config import DigitalOceanGpu, GpuTestConfig, Secrets, load_config
from lazaret_ml.gpu.machine import GpuSetupError
from lazaret_ml.gpu.provisioning import GpuCapacityUnavailable
from lazaret_ml.gpu.rental import (
    GIB,
    Need,
    Offer,
    Quote,
    RentalWaits,
    context_gib,
    model_need,
    rental_quote,
    served_bytes,
)
from lazaret_ml.progress import Progress
from lazaret_ml.providers import digitalocean
from lazaret_ml.runs import Check, PinnedFile, Reason, RunState, Status, Step
from lazaret_ml.steps.gpu_test import expected_need, run_gpu_test
from test_gpu_test import FakeHost, gpu_config, ready_run

ROOT = Path(__file__).resolve().parent.parent


def row(slug: str, regions: list[str], count: int, vram: int, model: str, usd: float) -> Any:
    gpu = {"count": count, "vram": {"amount": vram, "unit": "gib"}, "model": model}
    disk = 2046 if count == 8 else 500 if vram < 80 else 720
    return {
        "slug": slug,
        "regions": regions,
        "available": True,
        "price_hourly": usd,
        "disk": disk,
        **({"gpu_info": gpu} if count else {}),
    }


# The shape and prices of GET /v2/sizes in December 2026, trimmed.
ROWS = [
    row("s-4vcpu-8gb", ["nyc3", "tor1"], 0, 0, "", 0.07143),
    row("gpu-4000adax1-20gb", [], 1, 20, "nvidia_rtx4000_ada", 0.76),
    row("gpu-6000adax1-48gb", ["tor1"], 1, 48, "nvidia_rtx6000_ada", 1.57),
    row("gpu-mi300x1-192gb", ["atl1"], 1, 192, "amd_mi300x", 2.59),
    row("gpu-h100x1-80gb", ["nyc2", "ams3"], 1, 80, "nvidia_h100", 4.41),
    row("gpu-h200x1-141gb", ["atl1"], 1, 141, "nvidia_h200", 4.47),
    row("gpu-b300x1-288gb-lc-spot", ["mkc1"], 1, 288, "nvidia_b300", 6.17),
    row("gpu-h100x8-640gb", [], 8, 640, "nvidia_h100", 35.28),
]
OFFERS = [digitalocean._offer(r) for r in ROWS]


def catalogue(_: Secrets) -> list[Offer]:
    return OFFERS


def settings(**digitalocean_: Any) -> GpuTestConfig:
    data = {"provider": "digitalocean", "dedicated_gpu": True, "digitalocean": digitalocean_}
    return GpuTestConfig.model_validate(data)


def pick(gib: float, offers: list[Offer] = OFFERS, need: Need | None = None, **do: Any) -> Quote:
    gpu = settings(**({"size": "auto"} | do))
    return rental_quote(gpu, need or Need(gib), Secrets(), lambda _: offers)


@pytest.mark.parametrize(
    ("gib", "size", "region"),
    [
        (1, "gpu-6000adax1-48gb", "tor1"),  # the 20 GB card would do, but none is free
        (41, "gpu-6000adax1-48gb", "tor1"),
        (42, "gpu-h100x1-80gb", "ams3"),
        (100, "gpu-h200x1-141gb", "atl1"),
    ],
)
def test_the_cheapest_free_nvidia_machine_that_fits(gib: float, size: str, region: str) -> None:
    found = pick(gib)
    assert (found.machine, found.region) == (size, region)
    assert found.config.digitalocean.size == size and found.config.digitalocean.region == region
    assert found.config.digitalocean.image == "gpu-h100x1-base"


def test_nothing_that_fits_waits_and_says_what_is_free() -> None:
    with pytest.raises(RentalWaits, match=r"about 240 GB.*sold out: gpu-h100x8-640gb"):
        pick(0, need=Need(200, gpus=8))
    with pytest.raises(RentalWaits, match=r"no NVIDIA machine that fits.*largest free: 141 GB"):
        pick(5000)
    with pytest.raises(RentalWaits, match="disk"):
        pick(0, need=Need(1, disk_gb=3000))


def test_eight_gpus_get_their_own_image_and_must_divide_the_heads() -> None:
    offers = [digitalocean._offer(r | {"regions": ["nyc2"]}) for r in ROWS]
    found = pick(300, offers)
    assert found.machine == "gpu-h100x8-640gb" and found.config.gpus == 8
    assert found.config.digitalocean.image == "gpu-h100x8-base"
    with pytest.raises(RentalWaits):
        pick(0, offers, Need(300, heads=30))


def test_a_region_or_a_size_can_be_fixed_alone() -> None:
    assert pick(1, region="atl1").machine == "gpu-h200x1-141gb"
    with pytest.raises(RentalWaits, match="in lon1"):
        pick(1, region="lon1")
    assert pick(1, size="gpu-h100x1-80gb", region="auto").region == "ams3"
    with pytest.raises(RentalWaits, match="no gpu-h100x8-640gb free"):
        pick(1, size="gpu-h100x8-640gb", region="auto")


def test_auto_settings() -> None:
    assert DigitalOceanGpu.model_validate({"size": "auto"}).region == "auto"
    assert DigitalOceanGpu.model_validate({"size": "auto", "region": "tor1"}).region == "tor1"
    assert DigitalOceanGpu().region == "tor1"
    with pytest.raises(ValidationError, match="sizes_by_gpu_count has no effect"):
        settings(size="auto", sizes_by_gpu_count={8: {"size": "a", "image": "b"}})


def test_price_and_limit() -> None:
    gpu = settings(size="auto")
    found = rental_quote(gpu, Need(1), Secrets(), catalogue)
    assert found.cost == pytest.approx(1.57 * 1.5)
    limited = gpu.model_copy(update={"max_cost_usd": 2.0})
    with pytest.raises(RentalWaits, match=r"\$2\.35, over gpu_test\.max_cost_usd \(\$2\.00\)"):
        rental_quote(limited, Need(1), Secrets(), catalogue)


def test_an_unknown_price_does_not_pass_a_limit() -> None:
    gpu = GpuTestConfig.model_validate(
        {"provider": "lambda", "lambda_cloud": {"ssh_key_name": "k"}, "max_cost_usd": 50}
    )
    with pytest.raises(RentalWaits, match="is not known"):
        rental_quote(gpu, Need(1), Secrets())
    free = rental_quote(gpu.model_copy(update={"max_cost_usd": None}), Need(1), Secrets())
    assert free.cost is None and "price not known" in overview.price(free)


def test_an_unreadable_list_fails_an_automatic_choice_only() -> None:
    def broken(_: Secrets) -> list[Offer]:
        raise GpuSetupError("cannot read")

    with pytest.raises(GpuSetupError):
        rental_quote(settings(size="auto"), Need(1), Secrets(), broken)
    fixed = rental_quote(settings(), Need(1), Secrets(), broken)
    assert fixed.machine == "gpu-h100x1-80gb" and fixed.cost is None


class SizesClient:
    def __init__(self, pages: list[Any]) -> None:
        self.pages = pages
        self.sizes = self

    def list(self, per_page: int, page: int) -> Any:
        return self.pages[page - 1]


def test_reading_the_list() -> None:
    more = {"pages": {"next": "x"}}
    client = SizesClient([{"sizes": ROWS[:2], "links": more}, {"sizes": ROWS[2:], "links": {}}])
    assert digitalocean.sizes(Secrets(), client) == OFFERS
    unavailable = [ROWS[2] | {"available": False}]
    assert digitalocean.sizes(Secrets(), SizesClient([{"sizes": unavailable}]))[0].regions == ()
    for bad in ([{"nope": 1}], [{"sizes": [{"slug": "x"}]}], []):
        with pytest.raises(GpuSetupError, match="cannot read"):
            digitalocean.sizes(Secrets(), SizesClient(bad))
    with pytest.raises(GpuSetupError, match="DIGITALOCEAN_TOKEN"):
        digitalocean.sizes(Secrets())


LLAMA_8B = {
    "num_hidden_layers": 32,
    "num_attention_heads": 32,
    "num_key_value_heads": 8,
    "hidden_size": 4096,
    "max_position_embeddings": 131072,
}


def test_memory_for_the_full_context() -> None:
    assert context_gib(LLAMA_8B) == 16
    assert context_gib({"text_config": LLAMA_8B}) == 16
    latent = LLAMA_8B | {"kv_lora_rank": 512, "qk_rope_head_dim": 64}
    assert context_gib(latent) == pytest.approx(4.5)
    for bad in ({}, LLAMA_8B | {"hidden_size": "4096"}, LLAMA_8B | {"num_hidden_layers": True}):
        assert context_gib(bad) == 0
    need = model_need(10 * GIB, 10 * GIB, LLAMA_8B)
    assert need.memory_gib == pytest.approx(27) and need.heads == 32
    assert model_need(10 * GIB, 0, LLAMA_8B, full_context=False).memory_gib == pytest.approx(11)
    assert model_need(900 * GIB, 0, LLAMA_8B, shard=True).memory_gib == 16


def test_second_copies_of_the_weights_are_not_counted() -> None:
    files = [("model.safetensors", 5), ("consolidated.safetensors", 5), ("x/y.safetensors", 9)]
    assert served_bytes([*files, ("tokenizer.json", 3)]) == 5
    assert served_bytes([("consolidated.safetensors", 5)]) == 5
    assert served_bytes([("x/y.safetensors", 9)]) == 9


def test_need_from_the_file_list(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    gpu = settings(size="auto")

    def listed(*files: tuple[str, str, int]) -> Need | None:
        run.files = [PinnedFile(path=p, size=s, blob_id="b", kind=k) for p, k, s in files]
        return expected_need(run, gpu, {})

    config = ("config.json", "data", 10)
    pickled = listed(config, ("pytorch_model.bin", "pytorch-pickle", 10 * GIB))
    tensors = listed(config, ("model.safetensors", "safetensors", 10 * GIB))
    assert pickled == tensors and pickled is not None
    assert pickled.memory_gib == pytest.approx(11)
    gguf = listed(("a.gguf", "gguf", GIB), ("b.gguf", "gguf", GIB))
    assert gguf is not None and gguf.memory_gib == pytest.approx(1.1, abs=3)
    assert listed(("model.onnx", "onnx", GIB)) is None


# -- the step ---------------------------------------------------------------------------


def rented_step(tmp_path: Path, run: RunState, made: list[GpuTestConfig], **kw: Any) -> None:
    """Run the step with a provider that has no machine to give."""

    class NoMachine:
        ssh_user = "root"

        def create(self, name: str, user_data: str) -> str:
            raise GpuCapacityUnavailable(1, "digitalocean", "taken")

    def machines(gpu: GpuTestConfig, _: Secrets) -> Any:
        made.append(gpu)
        return NoMachine()

    extra = {"digitalocean": {"size": "auto"}} | kw.pop("extra", {})
    config = gpu_config(tmp_path, "digitalocean", **extra)
    quarantine, runs = tmp_path / "quarantine", tmp_path / "runs"
    run_gpu_test(
        run, config, Secrets(), quarantine, runs, machines=machines, catalogue=catalogue, **kw
    )


def test_no_leaves_the_earlier_result_as_it_was(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    step = run.step("gpu-test")
    step.checks = [
        Check(name="shard-probe", status=Status.FAILED, detail="odd", reason=Reason.FINDING)
    ]
    step.status = Status.FAILED
    before = run.model_dump_json()
    made: list[GpuTestConfig] = []
    asked: list[Quote] = []

    def no(found: Quote) -> bool:
        asked.append(found)
        return False

    with pytest.raises(RentalWaits):
        rented_step(tmp_path, run, made, approve=no)
    assert asked[0].machine == "gpu-6000adax1-48gb" and not made
    assert run.model_dump_json() == before


def test_too_dear_waits_without_asking(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    before = run.model_dump_json()
    made: list[GpuTestConfig] = []
    with pytest.raises(RentalWaits, match="max_cost_usd"):
        rented_step(
            tmp_path,
            run,
            made,
            extra={"max_cost_usd": 1},
            approve=lambda _: pytest.fail("asked"),
        )
    assert not made and run.model_dump_json() == before


def test_yes_rents_the_machine_that_was_shown(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    made: list[GpuTestConfig] = []
    # It was taken between the list and the request: the step waits for another try.
    with pytest.raises(RentalWaits, match="taken"):
        rented_step(tmp_path, run, made, approve=lambda _: True)
    assert made[0].digitalocean.size == "gpu-6000adax1-48gb"
    assert made[0].digitalocean.region == "tor1"
    assert run.step("gpu-test").status is Status.PENDING


def test_a_fixed_machine_that_is_taken_is_still_a_warning(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    fixed = {"digitalocean": {"size": "gpu-h100x1-80gb", "region": "ams3"}}
    rented_step(tmp_path, run, [], extra=fixed, approve=lambda _: True)
    assert run.step("gpu-test").status is Status.WARNING


def test_a_missing_token_fails_an_automatic_choice(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    config = gpu_config(tmp_path, "digitalocean", digitalocean={"size": "auto"})
    run_gpu_test(run, config, Secrets(), tmp_path / "quarantine", tmp_path / "runs")
    check = run.step("gpu-test").checks[0]
    assert check.status is Status.FAILED and check.reason is Reason.SETUP
    assert "DIGITALOCEAN_TOKEN" in check.detail


def test_this_machine_is_not_asked_about(tmp_path: Path) -> None:
    run = ready_run(tmp_path)
    run_gpu_test(
        run,
        gpu_config(tmp_path),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "runs",
        local_host=lambda _: FakeHost(),
        approve=lambda _: pytest.fail("asked"),
    )
    assert run.step("gpu-test").status is Status.PASSED


# -- the question -----------------------------------------------------------------------


def renter(yes: bool = False, asks: bool = False) -> cli._Renter:
    return cli._Renter(yes=yes, asks=asks, progress=Progress(1, shown=False))


def test_nobody_to_ask_is_a_no() -> None:
    assert renter().ask(pick(1)) is False
    assert renter().approve(pick(1)) is False
    assert renter(yes=True).approve(pick(1)) is True


def test_one_yes_covers_a_machine_that_costs_no_more(monkeypatch: pytest.MonkeyPatch) -> None:
    answers = iter([True, False])
    questions: list[str] = []

    def confirm(text: str, **_: Any) -> bool:
        questions.append(text)
        return next(answers)

    monkeypatch.setattr("typer.confirm", confirm)
    desk = renter(asks=True)
    assert desk.ask(pick(42)) and desk.approve(pick(1))
    assert len(questions) == 1 and "gpu-h100x1-80gb" in questions[0]
    assert desk.approve(pick(100)) is False  # dearer: asked again, and refused
    assert len(questions) == 2
    assert desk.approve(pick(1)) is False  # a no stands for the rest of the run


CONFIG = """
storage: {trusted_bucket: "s3://bucket/models/", region: us-west-2}
policy: {allowed_formats: [safetensors], allowed_licenses: [mit]}
gpu_test:
  provider: digitalocean
  dedicated_gpu: true
  digitalocean: {size: auto}
"""


@pytest.fixture
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "lazaret.yaml"
    path.write_text(CONFIG, encoding="utf-8")
    monkeypatch.setattr(digitalocean, "sizes", catalogue)
    return path


def run_cli(config: Path, *args: str, stdin: str = "") -> Any:
    from typer.testing import CliRunner

    base = ["--config", str(config), "--env-file", str(config.parent / ".env")]
    return CliRunner().invoke(cli.app, [*base, *args], input=stdin)


@pytest.mark.parametrize(
    ("person", "flags", "stdin", "rents"),
    [
        (True, [], "y\ny\n", True),
        (True, ["--yes"], "", True),
        (True, [], "y\n\n", False),
        (False, [], "", False),
        (False, ["--yes"], "", True),
        (False, ["--json"], "", False),
        (False, ["--json", "--yes"], "", True),
    ],
)
def test_request_shows_the_plan_and_asks_once(
    config: Path,
    fake_hub: FakeHub,
    monkeypatch: pytest.MonkeyPatch,
    person: bool,
    flags: list[str],
    stdin: str,
    rents: bool,
) -> None:
    answers: list[bool] = []

    def step(run: RunState, *_: Any, approve: Any) -> None:
        answers.append(approve(pick(1)))
        if not answers[-1]:
            raise RentalWaits("no machine was rented")

    monkeypatch.setattr(cli, "_interactive", lambda: person)
    monkeypatch.setattr(cli, "run_gpu_test", step)
    result = run_cli(config, "request", "org/model", *flags, stdin=stdin)
    assert answers == [rents], result.output
    assert result.stderr.count("Rent gpu-6000adax1-48gb") == (1 if stdin else 0)
    assert ("The GPU test is waiting" in result.stderr) is not rents
    if "--json" in flags:
        json.loads(result.stdout)
        return
    for text in ("org/model @", "gpu-6000adax1-48gb in tor1 (1 GPU, 48 GB)", "$1.57 an hour"):
        assert text in result.stderr
    assert "Stored at    s3://bucket/models/org/model/" in result.stderr
    assert "this machine (Docker and gVisor)" in result.stderr
    if not person and not rents:
        assert "add --yes" in result.stderr


@pytest.mark.parametrize("answer", ["n\n", "\n", ""])
def test_nothing_starts_without_a_yes(
    config: Path,
    fake_hub: FakeHub,
    fake_sandbox: FakeSandbox,
    monkeypatch: pytest.MonkeyPatch,
    answer: str,
) -> None:
    monkeypatch.setattr(cli, "_interactive", lambda: True)
    monkeypatch.setattr(cli, "run_gpu_test", lambda *_, **__: pytest.fail("ran the GPU test"))
    result = run_cli(config, "request", "org/model", stdin=answer)
    assert result.exit_code == 1 and "Start this run? [y/N]" in result.stderr
    assert "Rent " not in result.stderr
    assert fake_sandbox.jobs == []
    if answer:
        assert "Nothing was downloaded or rented" in result.stderr
        report = json.loads(run_cli(config, "status", "latest", "--json").stdout)
        assert report["decision"] == "stopped"


def test_request_asks_for_a_model(
    config: Path, fake_hub: FakeHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    refused = run_cli(config, "request")
    assert refused.exit_code == 2 and "name a model" in refused.stderr
    monkeypatch.setattr(cli, "_interactive", lambda: True)
    result = run_cli(config, "request", stdin="org/model\nn\n")
    assert "for org/model @ main" in result.stderr


def test_plan_shows_the_machine_and_rents_nothing(config: Path, fake_hub: FakeHub) -> None:
    text = run_cli(config, "plan", "org/model")
    assert "gpu-6000adax1-48gb in tor1" in text.stdout and "$1.57 an hour" in text.stdout
    report = json.loads(run_cli(config, "plan", "org/model", "--json").stdout)
    assert report["gpu_test"]["machine"] == "gpu-6000adax1-48gb"
    assert report["gpu_test"]["max_usd"] == pytest.approx(2.35, abs=0.01)
    assert report["destination"].startswith("s3://bucket/models/org/model/")


def test_the_digitalocean_sample_loads() -> None:
    sample = load_config(ROOT / "do_lazaret.example.yaml")
    assert sample.sandbox.provider == sample.gpu_test.provider == "digitalocean"
    assert sample.storage.provider == "digitalocean"
    assert sample.gpu_test.dedicated_gpu and sample.gpu_test.digitalocean.size == "auto"


# -- live progress ----------------------------------------------------------------------


def test_the_live_line_says_what_the_step_is_doing(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("lazaret_ml.progress.TICK", 0.01)
    monkeypatch.setenv("COLUMNS", "300")
    step = Step(
        id="scan",
        status=Status.WARNING,
        checks=[Check(name=n, status=Status.WARNING, detail="") for n in "ab"],
    )
    progress = Progress(8, shown=True, live=True)
    with progress.step("scan", lambda: step):
        notes.note("scanner \x1b[31m1")
        wait_for(capsys, "scanner ?[31m1")
        notes.note(lambda: "3 of 9 MB")
        wait_for(capsys, "3 of 9 MB")
        with progress.paused():
            capsys.readouterr()
            threading_sleep(0.05)
            assert capsys.readouterr().err == ""
    assert "2 checks, 2 to review" in capsys.readouterr().err
    notes.note("nobody listens")


def test_the_live_line_never_wraps(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COLUMNS", "60")
    progress = Progress(8, shown=True, live=True)
    progress._set_note("x" * 500)
    assert len(progress._line("[1/8] scan", 0)) == 59


def threading_sleep(seconds: float) -> None:
    import time

    time.sleep(seconds)


def wait_for(capsys: pytest.CaptureFixture[str], text: str) -> None:
    seen = ""
    for _ in range(300):
        seen += capsys.readouterr().err
        if text in seen:
            return
        threading_sleep(0.01)
    pytest.fail(f"{text!r} not in {seen!r}")
