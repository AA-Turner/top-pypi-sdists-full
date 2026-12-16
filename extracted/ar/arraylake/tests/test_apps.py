"""`al apps` and arraylake.apps, against a fake of the API's apps routes (no server needed)."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import pytest
from typer.testing import CliRunner

from arraylake import config
from arraylake.apps import (
    AppsError,
    AppsHttpClient,
    apply,
    check_thumbnail,
    collect,
    parse_app_name,
    parse_kind,
    parse_reads,
    parse_scopes,
    parse_visibility,
    plan,
)
from arraylake.cli import apps as cli
from arraylake.cli.main import app as al

runner = CliRunner()


class FakeHttp(AppsHttpClient):
    """The client, with requests answered by a FakeApi instead of the network."""

    def __init__(self, fake: FakeApi) -> None:
        super().__init__("https://api.test", token="ema_test")
        self.fake = fake

    async def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        sent = {k: v for k, v in kwargs.items() if k in ("json", "content", "params", "data", "files")}
        return self.fake.handle(httpx.Request(method, f"https://api.test{path}", **sent))


@dataclass
class FakeApi:
    enrolled: bool = True
    domain: str | None = "apps.test"
    apps: dict[str, dict[str, Any]] = field(default_factory=dict)
    deploys: dict[str, dict[str, Any]] = field(default_factory=dict)
    uploads: dict[str, bytes] = field(default_factory=dict)
    calls: list[tuple[str, str]] = field(default_factory=list)
    repos: list[str] = field(default_factory=lambda: ["gfs", "era5"])
    public_repos: set[str] = field(default_factory=lambda: {"gfs"})
    vccs: dict[str, dict[str, str]] = field(
        default_factory=lambda: {"era5": {"s3://acme-private/": "private", "gs://open-data/": "open", "vcc://__al_source/": "x"}}
    )
    buckets: list[dict[str, Any]] = field(
        default_factory=lambda: [
            {"nickname": "private", "auth_config": {"method": "customer_managed_role"}},
            {"nickname": "open", "auth_config": {"method": "anonymous"}},
        ]
    )

    def client(self) -> FakeHttp:
        return FakeHttp(self)

    def handle(self, request: httpx.Request) -> httpx.Response:
        method, path = request.method, request.url.path
        self.calls.append((method, path))
        if path == "/public-assets/uploads":
            self.uploads["thumbnail"] = request.read()
            return httpx.Response(201, json={"url": "https://cdn.test/uploads/app_thumbnail/1/cover.png"})
        parts = path.strip("/").split("/")  # orgs, org, apps, app, deploys, id, ...
        if parts[:2] == ["repos", "icechunk"]:
            found_vccs = self.vccs.get(parts[3])
            return httpx.Response(200, json=found_vccs) if found_vccs is not None else httpx.Response(404, json={})
        org = parts[1]
        if not self.enrolled:
            return httpx.Response(403, json={"detail": f"Org {org!r} is not enrolled in Arraylake Apps."})
        body = json.loads(request.content) if request.content and method != "PUT" else {}
        if parts[2] == "buckets":
            return httpx.Response(200, json=self.buckets)
        if parts[2] == "repos":
            return httpx.Response(
                200, json=[{"name": r, "visibility": "PUBLIC" if r in self.public_repos else "PRIVATE"} for r in self.repos]
            )
        if len(parts) == 3:
            if method == "GET":
                return _page(list(self.apps.values()))
            app = {
                "name": body["name"],
                "org": org,
                "url": f"https://{body['name']}--{org}.{self.domain}" if self.domain else None,
                "bucket": body.get("bucket", "default"),
                "kind": body.get("kind", "oauth"),
                "reads": body.get("reads"),
                "visibility": body.get("visibility", "PUBLIC" if body.get("kind") == "owned" else "PRIVATE"),
                "scopes": body.get("scopes", ["read:data"]),
                "current_deploy_id": None,
                "updated_at": "2026-11-16T12:00:00Z",
            }
            self.apps[app["name"]] = app
            return httpx.Response(201, json=app)
        found = self.apps.get(parts[3])
        if found is None:
            return httpx.Response(404, json={"detail": f"App {parts[3]!r} not found in org {org!r}"})
        app = found
        if len(parts) == 4:
            if method == "DELETE":
                del self.apps[parts[3]]
                return httpx.Response(204)
            if method == "PATCH":
                if "current_deploy_id" in body and self.deploys.get(body["current_deploy_id"], {}).get("status") != "ready":
                    return httpx.Response(400, json={"detail": "No ready deploy"})
                app.update(body)
            return httpx.Response(200, json=app)
        mine = [d for d in self.deploys.values() if d["app"] == app["name"]]
        if len(parts) == 5:
            if method == "GET":
                return _page([_public(d) for d in reversed(mine)])
            current = self.deploys.get(app["current_deploy_id"] or "", {"files": {}})
            have = {(f["sha256"], f["size"]) for f in current["files"].values()}
            deploy = {
                "id": f"d{len(self.deploys) + 1}",
                "app": app["name"],
                "status": "uploading",
                "files": {f["path"]: f for f in body["files"]},
                "created_at": f"2026-11-16T12:0{len(self.deploys)}:00Z",
            }
            self.deploys[deploy["id"]] = deploy
            upload = sorted(p for p, f in deploy["files"].items() if (f["sha256"], f["size"]) not in have)
            return httpx.Response(201, json={**_public(deploy), "upload": upload})
        deploy = self.deploys[parts[5]]
        if parts[6] == "files":
            self.uploads[f"{deploy['id']}/{'/'.join(parts[7:])}"] = request.content
            return httpx.Response(204)
        if parts[6] == "manifest":
            return httpx.Response(200, json={"deploy_id": deploy["id"], "files": deploy["files"]})
        deploy["status"] = "ready"
        if request.url.params.get("activate") == "true":
            app["current_deploy_id"] = deploy["id"]
        return httpx.Response(200, json=_public(deploy))


def _public(deploy: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": deploy["id"],
        "status": deploy["status"],
        "file_count": len(deploy["files"]),
        "total_bytes": sum(f["size"] for f in deploy["files"].values()),
        "created_at": deploy["created_at"],
        "finalized_at": deploy["created_at"] if deploy["status"] == "ready" else None,
    }


def _page(items: list[Any]) -> httpx.Response:
    return httpx.Response(200, json={"items": items, "total": len(items), "page": 1, "size": 100, "pages": 1})


@pytest.fixture
def fake_api(monkeypatch: pytest.MonkeyPatch) -> FakeApi:
    """A FakeApi that `al apps` commands talk to."""
    fake = FakeApi()
    monkeypatch.setattr(cli, "AppsHttpClient", lambda url, token=None: FakeHttp(fake))
    return fake


@pytest.fixture
def small_site(tmp_path: Path) -> Path:
    folder = tmp_path / "small-site"  # tmp_path also holds the test login's token file
    folder.mkdir()
    (folder / "index.html").write_text("<h1>app</h1>")
    (folder / "app.js").write_text("1;")
    return folder


def test_parse_app_name() -> None:
    assert parse_app_name("acme/viewer") == ("acme", "viewer")
    assert parse_app_name("my-org/my-app-2") == ("my-org", "my-app-2")
    for bad in ("viewer", "acme/", "/viewer", "acme/Viewer", "acme/a--b", "acme/-a", "acme/a/b", f"acme/{'a' * 60}"):
        with pytest.raises(AppsError):
            parse_app_name(bad)


@pytest.fixture
def site(tmp_path: Path) -> Path:
    folder = tmp_path / "site"  # tmp_path also holds the test login's token file
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text("<h1>app</h1>")
    (folder / "assets" / "app.js").write_text("console.log(1)")
    (folder / ".DS_Store").write_text("x")
    (folder / ".git").mkdir()
    (folder / ".git" / "HEAD").write_text("ref")
    (folder / ".env").write_text("SECRET=1")
    (folder / "assets" / ".cache").mkdir()
    (folder / "assets" / ".cache" / "x.js").write_text("1")
    return folder


def test_collect_skips_litter_and_hidden_files(site: Path) -> None:
    files = collect(site)
    assert [f.path for f in files] == ["assets/app.js", "index.html"]
    assert files[1].sha256 == hashlib.sha256(b"<h1>app</h1>").hexdigest()
    (site / "index.html").unlink()
    with pytest.raises(AppsError) as e:
        collect(site)
    assert e.value.error == "no_index"


def test_collect_keeps_well_known(site: Path) -> None:
    (site / ".well-known").mkdir()
    (site / ".well-known" / "security.txt").write_text("Contact: x")
    assert ".well-known/security.txt" in [f.path for f in collect(site)]


def test_collect_refuses_symlinks_out_of_the_folder(site: Path, tmp_path: Path) -> None:
    (site / "copy.js").symlink_to(site / "assets" / "app.js")  # inside: deployed as a file
    assert "copy.js" in [f.path for f in collect(site)]
    (tmp_path / "credentials").write_text("secret")
    (site / "creds.txt").symlink_to(tmp_path / "credentials")
    with pytest.raises(AppsError) as e:
        collect(site)
    assert (e.value.error, "creds.txt" in e.value.detail) == ("invalid", True)


def test_check_thumbnail(tmp_path: Path) -> None:
    video = tmp_path / "Demo.MP4"
    video.write_bytes(b"\x00\x00\x00\x18ftypmp42")
    assert check_thumbnail(video) == video
    (tmp_path / "notes.txt").write_text("x")
    with pytest.raises(AppsError, match="png"):
        check_thumbnail(tmp_path / "notes.txt")
    with pytest.raises(AppsError, match="not a file"):
        check_thumbnail(tmp_path / "missing.png")


def test_deploy_uploads_the_thumbnail_after_the_files(fake_api: FakeApi, small_site: Path, tmp_path: Path) -> None:
    cover = tmp_path / "cover.png"
    cover.write_bytes(b"\x89PNG\r\n\x1a\n")
    code, _, _ = al_json("deploy", "acme/viewer", str(small_site), "--thumbnail", str(cover))
    assert code == 0
    assert b"\x89PNG" in fake_api.uploads["thumbnail"]
    assert fake_api.apps["viewer"]["thumbnail_url"] == "https://cdn.test/uploads/app_thumbnail/1/cover.png"
    methods = [m for m, p in fake_api.calls if p == "/public-assets/uploads" or p.endswith("/finalize")]
    assert methods == ["POST", "POST"]


def test_parse_scopes() -> None:
    assert parse_scopes(None) == {}
    assert parse_scopes("write:data") == {"scopes": ["read:data", "write:data"]}
    assert parse_scopes("read:data, write:data") == {"scopes": ["read:data", "write:data"]}
    assert parse_scopes("run:compute") == {"scopes": ["read:data", "run:compute"]}
    assert parse_scopes("read:compute") == {"scopes": ["read:compute", "read:data"]}
    assert parse_scopes("read:data,run:compute,write:data") == {"scopes": ["read:data", "run:compute", "write:data"]}
    with pytest.raises(AppsError):
        parse_scopes("manage:org")


def test_parse_reads() -> None:
    assert parse_reads(None) == {}
    assert parse_reads("org") == {"reads": "org"}
    assert parse_reads("public") == {"reads": "public"}
    assert parse_reads("gfs, era5,gfs") == {"reads": ["era5", "gfs"]}
    with pytest.raises(AppsError):
        parse_reads(" , ")


def test_parse_kind() -> None:
    assert parse_kind(None) == {}
    assert parse_kind("owned") == {"kind": "owned"}
    with pytest.raises(AppsError):
        parse_kind("public")


def test_parse_visibility() -> None:
    assert parse_visibility(None) == {}
    assert parse_visibility("PRIVATE") == {"visibility": "PRIVATE"}
    assert parse_visibility("AUTHENTICATED_PUBLIC") == {"visibility": "AUTHENTICATED_PUBLIC"}
    assert parse_visibility("PUBLIC") == {"visibility": "PUBLIC"}
    for bad in ("team:analysts", "repo:era5", "Public", ""):
        with pytest.raises(AppsError):
            parse_visibility(bad)
    # The old words now mean something else: refused, naming what to use instead.
    for old in ("org", "private", "public"):
        with pytest.raises(AppsError, match="is gone; use"):
            parse_visibility(old)


async def test_first_deploy_creates_the_app_and_uploads_everything(site: Path) -> None:
    fake = FakeApi()
    api = fake.client()
    planned = await plan(api, "acme", "viewer", site, bucket="b", visibility="AUTHENTICATED_PUBLIC", scopes="write:data")
    assert planned.create == {"name": "viewer", "bucket": "b", "visibility": "AUTHENTICATED_PUBLIC", "scopes": ["read:data", "write:data"]}
    assert planned.upload == ["assets/app.js", "index.html"]
    result = await apply(api, planned, activate=True, log=lambda _: None)
    assert (result["created"], result["uploaded"], result["unchanged"]) == (True, 2, 0)
    assert result["url"] == "https://viewer--acme.apps.test"
    assert result["app"]["current_deploy_id"] == result["deploy"]["id"] == "d1"
    assert fake.uploads == {"d1/index.html": b"<h1>app</h1>", "d1/assets/app.js": b"console.log(1)"}


async def test_redeploy_uploads_only_changed_files_and_settings(site: Path) -> None:
    fake = FakeApi()
    api = fake.client()
    await apply(api, await plan(api, "acme", "viewer", site), activate=True, log=print)
    (site / "index.html").write_text("<h1>v2</h1>")
    planned = await plan(api, "acme", "viewer", site, bucket=None, visibility="PRIVATE", scopes="write:data")
    assert planned.create is None
    assert planned.changes == {"scopes": ["read:data", "write:data"]}  # visibility is already PRIVATE
    assert (planned.unchanged, planned.upload) == (["assets/app.js"], ["index.html"])
    result = await apply(api, planned, activate=False, log=lambda _: None)
    assert (result["uploaded"], result["unchanged"]) == (1, 1)
    assert set(fake.uploads) == {"d1/index.html", "d1/assets/app.js", "d2/index.html"}
    assert result["app"]["current_deploy_id"] == "d1"  # not activated
    assert result["app"]["scopes"] == ["read:data", "write:data"]


async def test_api_errors_have_stable_codes(site: Path) -> None:
    fake = FakeApi(enrolled=False)
    with pytest.raises(AppsError) as e:
        await plan(fake.client(), "acme", "viewer", site)
    assert (e.value.error, e.value.status) == ("apps_not_enabled", 403)
    assert "support@earthmover.io" in e.value.detail


# --------------------------------------------------------------------- cli


def al_json(*args: str) -> tuple[int, Any, str]:
    """Run `al apps ... --output json`: the exit code, stdout as JSON, and stderr."""
    result = runner.invoke(al, ["apps", *args, "--output", "json"])
    out = json.loads(result.stdout) if result.stdout.strip() else None
    return result.exit_code, out, result.stderr


@pytest.fixture
def execs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[tuple[list[str], dict[str, str]]]:
    calls: list[tuple[list[str], dict[str, str]]] = []
    monkeypatch.setattr(cli, "gateway_binary", lambda: "/bin/gw")
    monkeypatch.setattr(os, "execve", lambda path, argv, env: calls.append((argv, env)))
    monkeypatch.setattr(os, "name", "posix")
    monkeypatch.delenv("ARRAYLAKE_TOKEN", raising=False)
    monkeypatch.setitem(config.config, "service", {"uri": "https://dev.api.earthmover.io", "token_path": str(tmp_path / "t.json")})
    monkeypatch.setitem(config.config, "token", None)
    return calls


def test_al_has_the_apps_commands() -> None:
    result = runner.invoke(al, ["apps", "--help"])
    assert result.exit_code == 0, result.output
    for command in ("preview", "dev", "deploy", "list", "status", "deploys", "rollback", "delete"):
        assert command in result.output


# ------------------------------------------------------------------- local


def test_local_commands_run_the_gateway_against_the_configured_api(execs, tmp_path: Path) -> None:
    assert runner.invoke(al, ["apps", "preview", "acme/viewer", "dist"]).exit_code == 0
    assert runner.invoke(al, ["apps", "dev", "acme/viewer", "--port", "0", "--output", "json", "--", "npm", "run", "dev"]).exit_code == 0
    api = ["--api", "https://dev.api.earthmover.io"]
    assert [argv for argv, _ in execs] == [
        ["/bin/gw", "preview", "acme/viewer", "dist", *api, "--port", "8787", "--output", "text"],
        ["/bin/gw", "dev", "acme/viewer", "--upstream-timeout", "120", *api, "--port", "0", "--output", "json", "--", "npm", "run", "dev"],
    ]
    env = execs[0][1]
    assert env["ARRAYLAKE_SERVICE__TOKEN_PATH"] == str(tmp_path / "t.json")
    assert "ARRAYLAKE_TOKEN" not in env


def test_a_configured_token_goes_to_the_gateway(execs, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(config.config, "token", "ema_abc")
    assert runner.invoke(al, ["apps", "preview", "acme/viewer", "dist"]).exit_code == 0
    assert execs[0][1]["ARRAYLAKE_TOKEN"] == "ema_abc"


def test_bad_names_are_refused_with_a_code(execs) -> None:
    code, out, err = al_json("preview", "viewer", "dist")
    assert (code, out) == (1, None)
    assert json.loads(err)["error"] == "invalid"
    assert execs == []


def test_missing_gateway_says_how_to_install_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "gateway_binary", lambda: None)
    result = runner.invoke(al, ["apps", "preview", "acme/viewer", "dist"])
    assert result.exit_code == 1
    assert "pip install arraylake-apps-gateway" in " ".join(result.output.split())


# ------------------------------------------------------------------ deploy


def test_deploy_prints_the_url_and_json(fake_api: FakeApi, small_site: Path) -> None:
    result = runner.invoke(al, ["apps", "deploy", "acme/viewer", str(small_site)])
    assert result.exit_code == 0, result.output
    # It prints the app's URL, where people open and share it.
    assert result.stdout.strip().endswith("https://viewer--acme.apps.test")

    (small_site / "index.html").write_text("<h1>v2</h1>")
    code, out, _ = al_json("deploy", "acme/viewer", str(small_site))
    assert code == 0
    assert isinstance(out, dict)
    assert (out["url"], out["created"], out["uploaded"], out["unchanged"]) == ("https://viewer--acme.apps.test", False, 1, 1)
    assert out["app"]["current_deploy_id"] == out["deploy"]["id"] == "d2"


def test_deploy_dry_run_changes_nothing(fake_api: FakeApi, small_site: Path) -> None:
    code, out, _ = al_json("deploy", "acme/viewer", str(small_site), "--visibility", "AUTHENTICATED_PUBLIC", "--dry-run")
    assert code == 0
    assert out == {
        "dry_run": True,
        "org": "acme",
        "app": "viewer",
        "create": True,
        "app_settings": {"name": "viewer", "visibility": "AUTHENTICATED_PUBLIC"},
        "url": None,
        "files": 2,
        "bytes": len("<h1>app</h1>") + 2,
        "unchanged": [],
        "upload": ["app.js", "index.html"],
        "thumbnail": None,
    }
    assert [m for m, _ in fake_api.calls] == ["GET"]
    assert fake_api.apps == {}


def test_failures_are_json_on_stderr(fake_api: FakeApi, small_site: Path) -> None:
    fake_api.enrolled = False
    code, out, err = al_json("deploy", "acme/viewer", str(small_site))
    assert (code, out) == (1, None)
    assert json.loads(err)["error"] == "apps_not_enabled"
    code, _, err = al_json("deploy", "acme/viewer", str(small_site / "missing"))
    assert json.loads(err)["error"] == "no_dir"


# ------------------------------------------------------------------ manage


def test_list_status_deploys_rollback_delete(fake_api: FakeApi, small_site: Path) -> None:
    for version in ("v1", "v2"):
        (small_site / "index.html").write_text(version)
        assert runner.invoke(al, ["apps", "deploy", "acme/viewer", str(small_site)]).exit_code == 0

    code, apps, _ = al_json("list", "acme")
    assert [a["name"] for a in apps] == ["viewer"]
    code, status, _ = al_json("status", "acme/viewer")
    assert status["current_deploy"]["id"] == "d2"
    assert status["url"] == "https://viewer--acme.apps.test"
    code, history, _ = al_json("deploys", "acme/viewer")
    assert [(d["id"], d["current"]) for d in history] == [("d2", True), ("d1", False)]

    code, rolled, _ = al_json("rollback", "acme/viewer")
    assert (rolled["current_deploy_id"], rolled["previous_deploy_id"]) == ("d1", "d2")
    code, _, err = al_json("rollback", "acme/viewer")
    assert json.loads(err)["error"] == "no_earlier_deploy"
    code, rolled, _ = al_json("rollback", "acme/viewer", "d2")
    assert rolled["current_deploy_id"] == "d2"

    assert runner.invoke(al, ["apps", "status", "acme/viewer"]).exit_code == 0  # the table renders
    code, _, err = al_json("delete", "acme/viewer")
    assert json.loads(err)["error"] == "confirm_required"
    code, out, _ = al_json("delete", "acme/viewer", "--confirm")
    assert (code, out) == (0, {"deleted": "acme/viewer"})
    code, _, err = al_json("status", "acme/viewer")
    assert (code, json.loads(err)["error"]) == (1, "not_found")


def test_owned_dry_run_shows_what_anyone_can_read(fake_api: FakeApi, small_site: Path) -> None:
    code, out, _ = al_json("deploy", "acme/viewer", str(small_site), "--kind", "owned", "--reads", "org", "--dry-run")
    assert code == 0
    assert out["app_settings"] == {"name": "viewer", "kind": "owned", "reads": "org"}
    assert out["readable_by_anyone"] == ["era5", "gfs"]
    code, out, _ = al_json("deploy", "acme/viewer", str(small_site), "--kind", "owned", "--reads", "era5", "--dry-run")
    assert (out["app_settings"]["reads"], out["readable_by_anyone"]) == (["era5"], ["era5"])
    code, out, _ = al_json("deploy", "acme/viewer", str(small_site), "--kind", "owned", "--reads", "public", "--dry-run")
    assert (out["app_settings"]["reads"], out["readable_by_anyone"]) == ("public", ["gfs"])
    # An owned app has no default for what it publishes; an OAuth app takes no --reads.
    code, _, err = al_json("deploy", "acme/viewer", str(small_site), "--kind", "owned", "--dry-run")
    assert (code, json.loads(err)["error"]) == (1, "invalid")
    code, _, err = al_json("deploy", "acme/viewer", str(small_site), "--reads", "org", "--dry-run")
    assert (code, json.loads(err)["error"]) == (1, "invalid")
    assert fake_api.apps == {}
    # OAuth apps read as each visitor, so there is nothing to list.
    code, out, _ = al_json("deploy", "acme/viewer", str(small_site), "--dry-run")
    assert "readable_by_anyone" not in out


def test_owned_dry_run_warns_about_virtual_chunk_prefixes(fake_api: FakeApi, small_site: Path) -> None:
    code, out, _ = al_json("deploy", "acme/viewer", str(small_site), "--kind", "owned", "--reads", "era5", "--dry-run")
    assert code == 0
    assert out["virtual_prefixes_readable_by_anyone"] == [
        {"prefix": "gs://open-data/", "repos": ["era5"], "public_bucket": True},
        {"prefix": "s3://acme-private/", "repos": ["era5"], "public_bucket": False},
    ]
    text = runner.invoke(al, ["apps", "deploy", "acme/viewer", str(small_site), "--kind", "owned", "--reads", "org", "--dry-run"])
    assert "s3://acme-private/" in text.output and "private bucket" in text.output
    # Reading only public repos goes out with no credential, so only public access policies apply.
    code, out, _ = al_json("deploy", "acme/viewer", str(small_site), "--kind", "owned", "--reads", "public", "--dry-run")
    assert "virtual_prefixes_readable_by_anyone" not in out
    code, out, _ = al_json("deploy", "acme/viewer", str(small_site), "--dry-run")
    assert "virtual_prefixes_readable_by_anyone" not in out


async def test_an_apps_kind_is_fixed(site: Path) -> None:
    fake = FakeApi()
    api = fake.client()
    await apply(api, await plan(api, "acme", "viewer", site), activate=True, log=print)
    with pytest.raises(AppsError, match="kind is fixed"):
        await plan(api, "acme", "viewer", site, kind="owned")
    same = await plan(api, "acme", "viewer", site, kind="oauth")
    assert same.changes == {}


async def test_changing_what_an_owned_app_reads(site: Path) -> None:
    fake = FakeApi()
    api = fake.client()
    first = await plan(api, "acme", "viewer", site, kind="owned", reads="era5")
    await apply(api, first, activate=True, log=print)
    same = await plan(api, "acme", "viewer", site)
    assert (same.changes, same.readable_by_anyone) == ({}, ["era5"])
    wider = await plan(api, "acme", "viewer", site, reads="org")
    assert (wider.changes, wider.readable_by_anyone) == ({"reads": "org"}, ["era5", "gfs"])


def test_describe_settings() -> None:
    from arraylake.apps import describe_settings

    base = {"kind": "owned", "visibility": "PUBLIC", "scopes": ["read:data"]}
    assert describe_settings(base | {"reads": "public"}).endswith("reads public")
    assert describe_settings(base | {"reads": ["era5", "gfs"]}).endswith("reads era5,gfs")
    assert "reads" not in describe_settings({"kind": "oauth", "visibility": "PRIVATE", "scopes": ["read:data"]})
