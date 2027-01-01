import ast
import re
from pathlib import Path

import dagster as dg
import ibis.expr.types as ir
import pytest

import segmentstream as s
from segmentstream.authoring._declarations import AssetDeclaration

ROOT = Path(__file__).resolve().parents[3]
TOPICS = (
    "README",
    "ingestion",
    "models",
    "partitioning",
    "connections",
    "bigquery-connections",
    "evaluation-connections",
    "runtime",
    "jobs",
    "checks",
    "destinations",
    "execution",
    "warehouse",
    "warehouse-management",
    "warehouse-query",
    "native-dagster",
    "cli",
    "ontology-metrics",
)


def blocks(path):
    return re.findall(r"```python\n(.*?)```", path.read_text(), re.DOTALL)


@pytest.mark.parametrize("topic", TOPICS)
def test_concept_document_links_and_python_syntax(topic):
    path = ROOT / "docs" / f"{topic}.md"
    text = path.read_text()
    for index, block in enumerate(blocks(path)):
        ast.parse(block, filename=f"{path}:example-{index + 1}")
    for target in re.findall(r"\]\(([^)]+)\)", text):
        if "://" not in target and not target.startswith("#"):
            assert (path.parent / target.split("#")[0]).exists(), target
    assert (ROOT / "templates/workspace-app/docs" / path.name).read_text() == text


@pytest.mark.parametrize(
    ("topic", "index"),
    [
        ("ingestion", 0),
        ("ingestion", 1),
        # Found by its content: the example of a call that asks for a delay.
        ("ingestion", "def shop_refunds("),
        ("partitioning", 0),
        ("execution", 0),
        ("warehouse", 0),
        ("native-dagster", 0),
        ("runtime", 0),
        # Found by its content: connections.md gains examples with every preset.
        ("connections", "def analytics_accounts("),
    ],
)
def test_complete_documentation_examples_compile_without_execution(topic, index):
    examples = blocks(ROOT / "docs" / f"{topic}.md")
    if isinstance(index, str):
        [code] = [example for example in examples if index in example]
    else:
        code = examples[index]
    namespace = {"__name__": __name__}
    exec(compile(code, f"docs/{topic}.md", "exec"), namespace)
    if "defs" in namespace:
        defs = namespace["defs"]
    else:
        assets = [value for value in namespace.values() if isinstance(value, AssetDeclaration)]
        assert assets
        defs = s.definitions(assets=assets)
    assert isinstance(defs, dg.Definitions)
    assert s.describe(defs)["assets"]


def test_destination_example_sends_its_daily_input():
    namespace = {"__name__": __name__}
    exec(
        compile(blocks(ROOT / "docs/destinations.md")[0], "docs/destinations.md", "exec"), namespace
    )
    leads = s.external_table(
        tier=s.Tier.Gold,
        key="qualified_leads",
        partitioning=s.Partitioning.Daily(column="converted_on", start_date="2026-01-01"),
    )
    defs = s.definitions(assets=[leads, namespace["google_ads_conversions"]])
    [destination] = [
        asset
        for asset in s.describe(defs)["assets"]
        if asset["key"] == "destinations/google_ads_conversions"
    ]
    assert destination["destination"] == {"connection": "google_ads"}
    # Each day of the destination reads the same day of its input.
    assert destination["inputs"]["qualified_leads"] == {
        "assetKey": "gold/qualified_leads",
        "resolution": "inferred",
        "partitionMapping": {"type": "sameDay"},
    }


def test_model_input_override_example_compiles():
    namespace = {"__name__": __name__, "ir": ir, "s": s}
    code = next(
        block
        for block in blocks(ROOT / "docs/models.md")
        if any(
            isinstance(node, ast.FunctionDef) and node.name == "order_totals"
            for node in ast.parse(block).body
        )
    )
    exec(compile(code, "docs/models.md", "exec"), namespace)
    bronze = s.external_table(
        tier=s.Tier.Bronze, key="orders", partitioning=s.Partitioning.Unpartitioned
    )
    silver = s.external_table(
        tier=s.Tier.Silver,
        key="orders",
        partitioning=s.Partitioning.Daily(column="order_date", start_date="2026-01-01"),
    )
    defs = s.definitions(assets=[bronze, silver, namespace["order_totals"]])
    model = next(
        asset for asset in s.describe(defs)["assets"] if asset["key"] == "gold/order_totals"
    )
    assert model["inputs"]["orders"] == {
        "assetKey": "silver/orders",
        "resolution": "explicit",
        "partitionMapping": {"type": "all"},
    }


def test_allow_failure_example_compiles_on_the_engine():
    namespace = {"__name__": __name__}
    code = next(
        block for block in blocks(ROOT / "docs/models.md") if "s.AllowFailure[ir.Table]" in block
    )
    exec(compile(code, "docs/models.md", "exec"), namespace)

    def source(key):
        @s.ingestion(tier=s.Tier.Bronze, key=key, partitioning=s.Partitioning.Unpartitioned)
        def extract() -> ir.Table:
            raise AssertionError("Definition loading must not execute provider code")

        return extract

    defs = s.definitions(
        assets=[
            source("orders"),
            source("ads"),
            namespace["channel_revenue"],
            namespace["order_count"],
        ],
        engine=s.Engine.SegmentStream,
    )
    allowed = {
        asset["key"]: asset.get("allowFailureDependencies") for asset in s.describe(defs)["assets"]
    }
    assert allowed == {
        "bronze/ads": None,
        "bronze/orders": None,
        "gold/channel_revenue": ["bronze/ads"],
        "gold/order_count": ["bronze/ads"],
    }


def test_non_retryable_error_example_gives_up_on_a_rate_limit_only():
    import httpx

    namespace = {"__name__": __name__}
    code = next(
        block for block in blocks(ROOT / "docs/execution.md") if "s.NonRetryableError" in block
    )
    exec(compile(code, "docs/execution.md", "exec"), namespace)
    limited = namespace["RateLimited"]
    assert issubclass(limited, s.NonRetryableError)

    def answer(request: httpx.Request) -> httpx.Response:
        status = {"/limited": 429, "/broken": 503}.get(request.url.path, 200)
        return httpx.Response(status, json=[{"id": 1}])

    transport = httpx.MockTransport(answer)
    with httpx.Client(base_url="https://api.example.com", transport=transport) as client:
        assert namespace["fetch"](client, "/orders") == [{"id": 1}]
        with pytest.raises(limited, match="/limited: rate limited"):
            namespace["fetch"](client, "/limited")
        with pytest.raises(httpx.HTTPStatusError) as retried:
            namespace["fetch"](client, "/broken")
        assert not isinstance(retried.value, s.NonRetryableError)
    defs = s.definitions(assets=[namespace["orders"]])
    assert [asset["key"] for asset in s.describe(defs)["assets"]] == ["bronze/orders"]
