"""HttpHubClient against recorded-shape responses. No network."""

import hashlib
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest

from lazaret_ml.hub.client import HttpHubClient, HubError

COMMIT = "607a30d783dfa663caf39e06633721c8d4cfcd7e"
SHA256 = "c966da3b74697803352ca7c6f2f220e7090a557b619de9da0c6b34d89f7825c1"

# Trimmed from a real /api/models/<repo>/revision/<rev>?blobs=true response.
MODEL_INFO: dict[str, Any] = {
    "id": "openai-community/gpt2",
    "sha": COMMIT,
    "author": "openai-community",
    "createdAt": "2022-03-02T23:29:04.000Z",
    "lastModified": "2024-02-19T10:57:45.000Z",
    "gated": False,
    "disabled": False,
    "private": False,
    "cardData": {"license": "mit"},
    "tags": ["transformers", "license:mit"],
    "safetensors": {"parameters": {"F32": 137000000}},
    "config": {"architectures": ["GPT2LMHeadModel"], "model_type": "gpt2"},
    "siblings": [
        {"rfilename": ".gitattributes", "blobId": "602b71f1", "size": 445},
        {
            "rfilename": "model.safetensors",
            "blobId": "248dfc39",
            "size": 548105171,
            "lfs": {"sha256": SHA256, "size": 548105171, "pointerSize": 135},
        },
    ],
}

Handler = Callable[[httpx.Request], httpx.Response]


def client(handler: Handler, token: str | None = None) -> HttpHubClient:
    return HttpHubClient(token=token, transport=httpx.MockTransport(handler))


def json_response(data: object, status: int = 200) -> Handler:
    return lambda request: httpx.Response(status, json=data)


def test_model_info_parsed() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=MODEL_INFO)

    info = client(handler).model_info("openai-community/gpt2", "main")
    assert seen[0].url.path == "/api/models/openai-community/gpt2/revision/main"
    assert seen[0].url.params["blobs"] == "true"
    assert info.commit == COMMIT
    assert info.author == "openai-community"
    assert info.safetensors_parameters == {"F32": 137000000}
    assert info.license == "mit"
    assert info.created_at == datetime(2022, 3, 2, 23, 29, 4, tzinfo=UTC)
    assert [f.path for f in info.files] == [".gitattributes", "model.safetensors"]
    assert info.files[0].sha256 is None
    assert info.files[1].sha256 == SHA256
    assert info.config["model_type"] == "gpt2"
    assert info.gated is False


def test_revision_is_url_encoded() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.raw_path.decode())
        return httpx.Response(200, json=MODEL_INFO)

    client(handler).model_info("org/model", "refs/pr/3")
    assert seen[0].startswith("/api/models/org/model/revision/refs%2Fpr%2F3")


def test_license_falls_back_to_tags() -> None:
    data = {**MODEL_INFO, "cardData": {}, "tags": ["license:apache-2.0"]}
    assert client(json_response(data)).model_info("o/m", "main").license == "apache-2.0"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Qwen/Qwen2.5-7B", ("Qwen/Qwen2.5-7B",)),
        (["a/b", "c/d", "a/b"], ("a/b", "c/d")),
        (None, ()),
        (["../etc", "no-slash", 5, "a/b/c"], ()),
        ({"repo": "a/b"}, ()),
    ],
)
def test_base_models_from_the_card(value: object, expected: tuple[str, ...]) -> None:
    data = {**MODEL_INFO, "cardData": {"license": "mit", "base_model": value}}
    assert client(json_response(data)).model_info("o/m", "main").base_models == expected


def test_gated_string_means_gated() -> None:
    data = {**MODEL_INFO, "gated": "manual"}
    assert client(json_response(data)).model_info("o/m", "main").gated is True


def test_token_sent_as_bearer() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=MODEL_INFO)

    client(handler, token="hf_test").model_info("o/m", "main")
    assert seen[0].headers["Authorization"] == "Bearer hf_test"


def test_no_token_no_auth_header() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=MODEL_INFO)

    client(handler).model_info("o/m", "main")
    assert "Authorization" not in seen[0].headers


@pytest.mark.parametrize(
    ("status", "token", "kind", "message"),
    [
        (401, None, "unauthorized", "set HF_TOKEN"),
        (401, "hf_x", "unauthorized", "no access"),
        (403, None, "unauthorized", "private, gated"),
        (404, None, "not_found", "not found"),
        (429, None, "unavailable", "429"),
        (503, None, "unavailable", "503"),
        (418, None, "bad_response", "418"),
    ],
)
def test_http_errors(status: int, token: str | None, kind: str, message: str) -> None:
    with pytest.raises(HubError, match=message) as info:
        client(json_response({"error": "x"}, status), token).model_info("o/m", "main")
    assert info.value.kind == kind


def test_error_messages_never_contain_token() -> None:
    with pytest.raises(HubError) as info:
        client(json_response({}, 401), "hf_secretvalue").model_info("o/m", "main")
    assert "hf_secretvalue" not in str(info.value)


def test_network_error_is_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom")

    with pytest.raises(HubError) as info:
        client(handler).model_info("o/m", "main")
    assert info.value.kind == "unavailable"


def test_timeout_is_unavailable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    with pytest.raises(HubError, match="timed out") as info:
        client(handler).model_info("o/m", "main")
    assert info.value.kind == "unavailable"


@pytest.mark.parametrize(
    "data",
    [
        [],
        {**MODEL_INFO, "sha": "main"},
        {**MODEL_INFO, "sha": None},
        {k: v for k, v in MODEL_INFO.items() if k != "siblings"},
        {**MODEL_INFO, "siblings": [{"rfilename": 3}]},
        {**MODEL_INFO, "siblings": [{"rfilename": "x.bin"}]},
        {**MODEL_INFO, "siblings": [{"rfilename": "x.bin", "size": -1}]},
        {**MODEL_INFO, "siblings": [{"rfilename": "a.bin", "lfs": {"sha256": "nothex"}}]},
    ],
)
def test_malformed_model_info(data: object) -> None:
    with pytest.raises(HubError) as info:
        client(json_response(data)).model_info("o/m", "main")
    assert info.value.kind == "bad_response"


def test_not_json() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>")

    with pytest.raises(HubError, match="not JSON"):
        client(handler).model_info("o/m", "main")


def test_redirect_off_the_hub_refused() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "huggingface.co":
            return httpx.Response(302, headers={"Location": "https://evil.example/x"})
        return httpx.Response(200, json=MODEL_INFO)

    with pytest.raises(HubError, match="redirected away"):
        client(handler).model_info("o/m", "main")


def test_user_account() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/users/someone/overview"
        return httpx.Response(
            200, json={"user": "someone", "createdAt": "2019-11-23T17:38:57.000Z", "numModels": 53}
        )

    account = client(handler).account("someone")
    assert account is not None
    assert account.kind == "user"
    assert account.num_models == 53
    assert account.created_at == datetime(2019, 11, 23, 17, 38, 57, tzinfo=UTC)


def test_org_account_after_user_404() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/api/users/"):
            return httpx.Response(404, json={"error": "This user does not exist"})
        return httpx.Response(200, json={"name": "org", "numModels": 7, "isVerified": True})

    account = client(handler).account("org")
    assert account is not None
    assert account.kind == "org"
    assert account.created_at is None
    assert account.verified is True


def test_missing_account() -> None:
    assert client(json_response({"error": "x"}, 404)).account("ghost") is None


def test_account_lookup_unavailable_raises() -> None:
    with pytest.raises(HubError) as info:
        client(json_response({}, 503)).account("someone")
    assert info.value.kind == "unavailable"


def test_oldest_model_created() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=[{"id": "org/m", "createdAt": "2022-03-02T23:29:04.000Z"}])

    assert client(handler).oldest_model_created("org") == datetime(
        2022, 3, 2, 23, 29, 4, tzinfo=UTC
    )
    params = seen[0].url.params
    assert (params["author"], params["sort"], params["direction"]) == ("org", "createdAt", "1")


def test_oldest_model_none_when_empty() -> None:
    assert client(json_response([])).oldest_model_created("org") is None


def link_client(response: httpx.Response, seen: list[httpx.Request]) -> HttpHubClient:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return response

    return HttpHubClient(token="hf_" + "t" * 30, transport=httpx.MockTransport(handler))


def test_signed_url_returns_the_cdn_link_without_following_it() -> None:
    seen: list[httpx.Request] = []
    cdn = "https://us.aws.cdn.hf.co/xet-bridge-us/abc?X-Amz-Signature=s"
    client = link_client(httpx.Response(302, headers={"location": cdn}), seen)
    assert client.signed_url("org/model", COMMIT, "sub dir/model.safetensors") == cdn
    [request] = seen
    assert request.method == "HEAD"
    assert request.url.path == f"/org/model/resolve/{COMMIT}/sub dir/model.safetensors"
    assert request.headers["authorization"].startswith("Bearer ")


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200),
        httpx.Response(307, headers={"location": "/api/resolve-cache/models/org/model/x"}),
        httpx.Response(302, headers={"location": "http://us.aws.cdn.hf.co/x"}),
    ],
)
def test_signed_url_none_when_the_hub_serves_the_file(response: httpx.Response) -> None:
    assert link_client(response, []).signed_url("org/model", COMMIT, "config.json") is None


@pytest.mark.parametrize(
    ("response", "kind"),
    [
        (httpx.Response(302, headers={"location": "https://evil.example/x"}), "bad_response"),
        (httpx.Response(403), "unauthorized"),
        (httpx.Response(404), "not_found"),
    ],
)
def test_signed_url_errors(response: httpx.Response, kind: str) -> None:
    with pytest.raises(HubError) as info:
        link_client(response, []).signed_url("org/model", COMMIT, "model.safetensors")
    assert info.value.kind == kind


def test_signed_url_needs_a_commit() -> None:
    with pytest.raises(HubError):
        link_client(httpx.Response(200), []).signed_url("org/model", "main", "x")


def test_fetch_small() -> None:
    seen: list[httpx.Request] = []
    client = link_client(httpx.Response(200, content=b'{"a": 1}'), seen)
    assert client.fetch_small("org/model", COMMIT, "config.json", 100) == b'{"a": 1}'
    assert seen[0].method == "GET"


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (httpx.Response(200, content=b"x" * 101), "larger than 100 bytes"),
        (httpx.Response(401), "no access"),
        (httpx.Response(500), "returned 500"),
    ],
)
def test_fetch_small_errors(response: httpx.Response, message: str) -> None:
    with pytest.raises(HubError, match=message):
        link_client(response, []).fetch_small("org/model", COMMIT, "config.json", 100)


@pytest.mark.parametrize(
    ("card", "tags", "expected"),
    [
        ("mit", [], "mit"),
        (["mit"], ["license:mit"], "mit"),
        (["mit", "apache-2.0"], [], "mit AND apache-2.0"),
        (["mit", "mit"], [], "mit"),
        ([], ["license:apache-2.0"], "apache-2.0"),
        ([7], ["license:apache-2.0"], "apache-2.0"),
        ({"name": "mit"}, [], None),
        ("  ", [], None),
    ],
)
def test_card_licenses(card: object, tags: list[str], expected: str | None) -> None:
    data = {**MODEL_INFO, "cardData": {"license": card}, "tags": tags}
    assert client(json_response(data)).model_info("o/m", "main").license == expected


def cdn_client(
    body: bytes, seen: list[httpx.Request], cdn: str = "https://cas.hf.co/x"
) -> HttpHubClient:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.host == "huggingface.co":
            return httpx.Response(302, headers={"location": cdn})
        return httpx.Response(200, content=body)

    return HttpHubClient(token="hf_" + "t" * 30, transport=httpx.MockTransport(handler))


def test_fetch_small_follows_lfs_files_to_the_cdn_and_checks_them() -> None:
    body = b'{"model": {}}'
    digest = hashlib.sha256(body).hexdigest()
    seen: list[httpx.Request] = []
    client = cdn_client(body, seen)
    assert client.fetch_small("org/model", COMMIT, "tokenizer.json", 100, lfs_sha256=digest) == body
    assert seen[1].url.host == "cas.hf.co"
    assert "authorization" not in seen[1].headers  # the token stays on the Hub
    with pytest.raises(HubError, match="does not match its sha256"):
        client.fetch_small("org/model", COMMIT, "tokenizer.json", 100, lfs_sha256="0" * 64)


def test_fetch_small_refuses_the_cdn_without_a_sha256_or_another_host() -> None:
    with pytest.raises(HubError, match="redirects away"):
        cdn_client(b"x", []).fetch_small("org/model", COMMIT, "tokenizer.json", 100)
    evil = cdn_client(b"x", [], "https://evil.example/x")
    with pytest.raises(HubError, match="redirects away"):
        evil.fetch_small("org/model", COMMIT, "tokenizer.json", 100, lfs_sha256="0" * 64)


def test_fetch_head_asks_for_and_keeps_only_the_start() -> None:
    seen: list[httpx.Request] = []
    whole = link_client(httpx.Response(200, content=b"x" * 100), seen)
    assert whole.fetch_head("org/model", COMMIT, "a.dat", 8) == b"x" * 8  # Range ignored
    assert seen[0].headers["range"] == "bytes=0-7"
    part = link_client(httpx.Response(206, content=b"x" * 5), [])
    assert part.fetch_head("org/model", COMMIT, "a.dat", 8) == b"x" * 5
    empty = link_client(httpx.Response(416), [])
    assert empty.fetch_head("org/model", COMMIT, "a.dat", 8) == b""


def test_fetch_head_errors() -> None:
    with pytest.raises(HubError, match="pinned commit"):
        link_client(httpx.Response(200), []).fetch_head("org/model", "main", "a.dat", 8)
    for status, message in ((403, "no access"), (500, "returned 500")):
        with pytest.raises(HubError, match=message):
            link_client(httpx.Response(status), []).fetch_head("org/model", COMMIT, "a.dat", 8)
    with pytest.raises(HubError, match="redirects away"):
        cdn_client(b"x", []).fetch_head("org/model", COMMIT, "a.dat", 8)
    with pytest.raises(HubError, match="redirects away"):
        cdn_client(b"x", [], "https://evil.example/x").fetch_head(
            "org/model", COMMIT, "a.dat", 8, lfs_sha256="0" * 64
        )
    assert cdn_client(b"xy", []).fetch_head("o/m", COMMIT, "a.dat", 1, lfs_sha256="0" * 64) == b"x"
