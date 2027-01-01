"""Generate projects from leaves, overlay clouds and services on them, push the result: the steps in order, rendering, the configuration and git each done by its own class."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from action_platform.core.config import target_defaults
from action_platform.core.exception import TemplateError
from action_platform.core.files import LAST_VERSION_FILE
from action_platform.core.flow.local.repository import Repository
from action_platform.core.flow.workflow import slugify
from action_platform.core.manifest import check_repo
from action_platform.core.record_view import take_template_tables
from action_platform.core.scaffold.catalog import Cloud, Leaf, Service, language_of
from action_platform.core.scaffold.installer import state_agent_rules
from action_platform.core.scaffold.publisher import SourceCredentialsLike, push_project
from action_platform.core.scaffold.renderer import TemplateRenderer, check_tree
from action_platform.core.scopes import declare_by_default
from action_platform.core.target_edit import overlay_target
from action_platform.core.wiring import slot, wired

APP_OWNED = frozenset({"Dockerfile", ".dockerignore"})


@dataclass(frozen=True)
class Generated:
    """A project on disk and the configuration it starts with, which the platform keeps once the project is an app there; no file of the project holds it."""

    path: Path
    configuration: dict[str, Any] = field(default_factory=dict)


def generate_project(
    repo: Path,
    leaf: Leaf,
    name: str,
    ci: str | None,
    output: Path,
    extra: dict | None = None,
) -> Generated:
    """Render `leaf` into `output`/<slug>. `extra` overrides cookiecutter defaults (description, package_name, github_owner, author, license, source_host…); with an owner, [source_host] names `<owner>/<slug>` on `source_host`. A template without AGENTS.md gets the platform's."""
    context = {**(extra or {}), "project_name": name}

    if ci is not None:
        context["ci"] = ci

    generated = (
        _copy_repository(repo, leaf, name, ci, output, context)
        if leaf.plain
        else _render(repo, leaf, ci, output, context)
    )
    state_agent_rules(generated.path)

    return generated


def _render(
    repo: Path, leaf: Leaf, ci: str | None, output: Path, context: dict
) -> Generated:
    """The project cookiecutter makes of the template, its configuration taken out of it."""
    project = TemplateRenderer().render(repo, leaf.directory, output, context)
    tables = take_template_tables(project) or _leaf_tables(
        leaf, project.name, language_of(repo / leaf.directory), ci
    )

    return Generated(project, _owned(tables, context, project.name))


def _copy_repository(
    repo: Path, leaf: Leaf, name: str, ci: str | None, output: Path, context: dict
) -> Generated:
    """Copy a plain repository as the new project and make sure it carries hooks and CI."""
    slug = slugify(name)
    target = output / slug

    if target.exists():
        raise TemplateError(f"{target} already exists")

    check_tree(repo)
    shutil.copytree(repo, target, ignore=shutil.ignore_patterns(".git"))
    tables = take_template_tables(target)

    if not (target / LAST_VERSION_FILE).exists():
        (target / LAST_VERSION_FILE).write_text("0.0.0\n", encoding="utf-8")

    if tables:
        tables["project"] = {**(tables.get("project") or {}), "name": slug}

        return Generated(target, _owned(tables, context, slug))

    if leaf.stack:
        Repository.init(target, branch="main")
        installer = wired.installer(target, type_=leaf.type, language=leaf.stack, ci=ci)
        tables = installer.apply().configuration
        shutil.rmtree(target / ".git", ignore_errors=True)
    else:
        tables = declare_by_default(_leaf_tables(leaf, slug, "", ci))

    if context.get("description"):
        tables["project"]["description"] = str(context["description"])

    return Generated(target, _owned(tables, context, slug))


def _leaf_tables(
    leaf: Leaf, slug: str, language: str, ci: str | None
) -> dict[str, Any]:
    """The configuration of a project whose template ships none: what was chosen to generate it."""
    chosen = {} if leaf.plain else {"stack": leaf.stack, "template": leaf.template}

    return {
        "project": {
            "name": slug,
            "type": leaf.type,
            **chosen,
            "ci": ci or "github",
            "language": language,
        },
        "release": {"strategy": "semver", "changelog": "conventional"},
    }


def _owned(tables: dict, context: dict, slug: str) -> dict:
    """`tables` with [source_host] naming `<owner>/<slug>` on the chosen host; as they are without an owner."""
    owner = context.get("github_owner")

    if not owner:
        return tables

    return {
        **tables,
        "source_host": {
            "kind": str(context.get("source_host") or "github"),
            "repo": check_repo(f"{owner}/{slug}"),
        },
    }


def _meta(tables: dict) -> dict:
    """The [project] of `tables`, with the owner its [source_host] names."""
    meta = dict(tables.get("project") or {})
    repo = str((tables.get("source_host") or {}).get("repo") or "")

    if "/" in repo:
        meta["github_owner"] = repo.split("/", 1)[0]

    return meta


def require_ci_choice(spec: Path, meta: dict) -> None:
    """Refuse an overlay whose `ci` choice the project's `[project] ci` is not one of, naming apps_configure as the way to set it."""
    try:
        choices = json.loads(spec.read_text(encoding="utf-8")).get("ci")
    except (OSError, ValueError):
        return

    ci = meta.get("ci", "github")

    if isinstance(choices, list) and ci not in choices:
        raise TemplateError(
            f'[project] ci is "{ci}" but the overlay supports {", ".join(choices)}: '
            "set it first with apps_configure (ci = ...), then apply the cloud again"
        )


def apply_cloud(repo: Path, cloud: Cloud, project: Path, tables: dict) -> dict:
    """Overlay `cloud` onto an existing project directory configured as `tables`; the tables with it as the deploy target, with what the target kind sets for this project (an image, the workflow that publishes it)."""
    meta = _meta(tables)
    type_ = meta.get("type", "")
    language = meta.get("language", "")
    template = "/".join(
        str(meta.get(key) or "") for key in ("type", "stack", "template")
    )
    reason = cloud.excluded(template)

    if reason is not None:
        raise TemplateError(f"cloud {cloud.name} does not support {template}: {reason}")

    if not cloud.supports(
        type_, language, has_dockerfile=(project / "Dockerfile").is_file()
    ):
        hint = (
            "; add a Dockerfile to the app to deploy any other language"
            if cloud.dockerfile
            else ""
        )

        raise TemplateError(
            f"cloud {cloud.name} does not support {type_}/{language} "
            f"(types: {cloud.types or 'any'}, languages: {cloud.languages or 'any'}){hint}"
        )

    root = cloud.root or repo
    renderer = TemplateRenderer()

    if (root / cloud.directory / "cookiecutter.json").exists():
        require_ci_choice(root / cloud.directory / "cookiecutter.json", meta)
        renderer.overlay(
            root,
            cloud.directory,
            project,
            {
                "project_name": meta.get("name", project.name),
                "github_owner": meta.get("github_owner", ""),
                "language": language,
                "type": type_,
                "ci": meta.get("ci", "github"),
                "runtime": meta.get("runtime", ""),
            },
            keep=APP_OWNED,
        )
    else:
        renderer.copy(root / cloud.directory, project, keep=APP_OWNED)

    deploy = overlay_target(
        dict(tables.get("deploy") or {}),
        cloud.name,
        target_defaults(cloud.name, tables),
    )

    return {**tables, "deploy": deploy}


def apply_service(
    repo: Path,
    service: Service,
    project: Path,
    tables: dict,
    provider: str | None = None,
) -> dict:
    """Add `services/<name>/` to the project configured as `tables`; the tables with it recorded under [services]."""
    meta = _meta(tables)
    provider = provider or (service.providers[0] if service.providers else "")

    if service.providers and provider not in service.providers:
        raise TemplateError(
            f"service {service.name} has no provider {provider!r} "
            f"(available: {', '.join(service.providers)})"
        )

    existing = project / "services" / service.name
    if existing.exists():
        shutil.rmtree(existing)

    TemplateRenderer().overlay(
        repo,
        service.directory,
        project,
        {
            "project_name": meta.get("name", project.name),
            "github_owner": meta.get("github_owner", ""),
            "provider": provider,
        },
    )

    services = {**(tables.get("services") or {}), service.name: provider}

    return {**tables, "services": services}


@slot("scaffolder")
class Scaffolder:
    """Generating a project, overlaying a cloud, adding a service, pushing the result — the module's functions as one replaceable class."""

    def generate(
        self,
        repo: Path,
        leaf: Leaf,
        name: str,
        ci: str | None,
        output: Path,
        extra: dict | None = None,
    ) -> Generated:
        return generate_project(repo, leaf, name, ci, output, extra)

    def apply_cloud(
        self, repo: Path, cloud: Cloud, project: Path, tables: dict
    ) -> dict:
        return apply_cloud(repo, cloud, project, tables)

    def apply_service(
        self,
        repo: Path,
        service: Service,
        project: Path,
        tables: dict,
        provider: str | None = None,
    ) -> dict:
        return apply_service(repo, service, project, tables, provider)

    def push(
        self,
        project: Path,
        tables: dict,
        private: bool = False,
        branch: str = "main",
        credentials: SourceCredentialsLike | None = None,
    ) -> str:
        return push_project(project, tables, private, branch, credentials)
