from cosmosforge.core.images.upstream import acr, dockerfile


def test_relay_only_accepts_public_registry_references():
    assert acr.public_image("python:3.12-slim") == "docker.io/library/python:3.12-slim"
    assert acr.public_image("quay.io/org/image") == "quay.io/org/image"
    for image in ("scratch", "$IMAGE", "localhost/image", "foo.local/image",
                  "192.168.1.1/image", "docker.io/../image", "host:5000/image"):
        assert acr.public_image(image) is None


def test_rewrite_keeps_stages_and_ignores_foreign_platform(tmp_path, monkeypatch):
    context = tmp_path / "context"
    context.mkdir()
    source = context / "Dockerfile"
    source.write_text("FROM busybox AS source\nFROM source AS internal\n"
                      "FROM --platform=linux/arm64 busybox AS arm\n"
                      "RUN <<EOF\nFROM do-not-rewrite\nEOF\n")
    (context / "Dockerfile.dockerignore").write_text("private\n")
    fetched = []

    def fetch(image, output, timeout, **kwargs):
        fetched.append(image)
        return "cf-base-upstream-test:v1"

    monkeypatch.setattr(acr, "fetch", fetch)
    path = dockerfile.prepare(context, context, tmp_path / "Dockerfile", tmp_path, lambda: 60)
    assert fetched == ["busybox"]
    assert path.read_text() == source.read_text().replace(
        "FROM busybox AS source", "FROM cf-base-upstream-test:v1 AS source")
    assert path.with_name("Dockerfile.dockerignore").read_text() == "private\n"


def test_compose_resolves_harbor_context_and_implicit_main(tmp_path, monkeypatch):
    import yaml
    from cosmosforge.core.images.upstream import compose

    environment = tmp_path / "environment"
    evaluator = environment / "evaluator"
    evaluator.mkdir(parents=True)
    (environment / "Dockerfile").write_text("FROM ubuntu:24.04\n")
    (evaluator / "Dockerfile").write_text("FROM python:3.12-slim\n")
    source = environment / "docker-compose.yaml"
    source.write_text("services:\n  evaluator:\n    build: ${CONTEXT_DIR}/evaluator\n")
    fetched = []

    def fetch(image, output, timeout, **kwargs):
        fetched.append(image)
        return "cf-base-upstream-test:v1"

    monkeypatch.setattr(acr, "fetch", fetch)
    from cosmosforge.core.images import builder

    tags = []
    monkeypatch.setattr(builder, "run", lambda args, *a, **kw: tags.append(args))
    aliases = []
    overlay = compose.prepare(source, None, None, tmp_path / "logs", 60, aliases)
    services = yaml.safe_load(overlay.read_text())["services"]
    assert set(services) == {"main", "evaluator"}
    assert fetched == ["ubuntu:24.04", "python:3.12-slim"]
    assert len(aliases) == 1
    assert tags == [["docker", "tag", "cf-base-upstream-test:v1", aliases[0]]]
    assert aliases[0] in open(services["evaluator"]["build"]["dockerfile"]).read()
