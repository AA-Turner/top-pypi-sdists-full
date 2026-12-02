"""Artifact operations over the existing project output files (no second store)."""

from __future__ import annotations

import asyncio
import hashlib
import threading
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from agntspace.infra.i18n import t
from agntspace.infra.path_security import confine, safe_filename

MAX_HTML_BYTES = 512 * 1024
_PRINT_SLOTS = threading.BoundedSemaphore(2)


def output_path(projects, project: str, filename: str) -> Path:
    """Resolve only a real project's output, including symlink confinement."""
    # ProjectService preserves Unicode in slugs. Validate a single path component,
    # then require a real confined project instead of inventing an ASCII grammar.
    try:
        if safe_filename(project) != project:
            raise ValueError("Project has surrounding whitespace")
    except ValueError as exc:
        raise ValueError(t("artifacts.invalidProject")) from exc
    safe_filename(filename)
    root = projects._resolve("projects")
    project_dir = confine(root / project, root)
    if not projects.get_project(project):
        raise FileNotFoundError(t("artifacts.projectMissing"))
    out = confine(project_dir / "output", project_dir)
    return confine(out / filename, out)


def list_artifacts(projects, *, q: str = "", project: str = "", kind: str = "",
                   offset: int = 0, limit: int = 50) -> dict:
    """Search all existing outputs; count before pagination, including old files."""
    if offset < 0 or not 1 <= limit <= 200:
        raise ValueError("offset must be non-negative and limit between 1 and 200")
    rows = []
    for p in projects.list_projects():
        if project and p["slug"] != project:
            continue
        output_path(projects, p["slug"], "confinement-check")
        for entry in projects.list_output_files(p["slug"]):
            path = output_path(projects, p["slug"], entry["filename"])
            if not path.is_file():
                continue
            row = {**entry, "type": entry["type"].lower(), "project": p["slug"], "project_title": p["title"]}
            if kind and row["type"] != kind:
                continue
            if q.casefold() not in " ".join(str(row.get(k, "")) for k in
                                          ("title", "filename", "project", "project_title")).casefold():
                continue
            rows.append(row)
    rows.sort(key=lambda r: (r["modified"], r["project"], r["filename"]), reverse=True)
    return {"items": rows[offset:offset + limit], "total": len(rows)}


async def save_html(projects, writer, *, project: str, content: str, title: str,
                    agent: str = "document-producer") -> dict:
    if not title.strip() or len(title) > 240:
        raise ValueError(t("artifacts.invalidTitle"))
    if not content.strip() or len(content.encode("utf-8")) > MAX_HTML_BYTES:
        raise ValueError(t("artifacts.invalidHtml"))
    # New immutable names: never overwrite an owner's file, even on retries.
    filename = f"artifact-{uuid4().hex}.html"
    output_path(projects, project, filename)
    logical = f"projects/{project}/output/{filename}"
    await writer.awrite_bytes(logical, content.encode("utf-8"), contract_action="write_vault")
    await _companion(writer, logical, title, agent, "html", {})
    from agntspace.agent.artifact_sink import notify_artifact

    notify_artifact({"kind": "html", "title": title, "file_path": logical})
    return {"project": project, "filename": filename, "path": logical, "title": title}


async def _companion(writer, logical, title, agent, kind, extra):
    await writer.awrite(
        logical + ".md", f"# {title}\n\nGenerated artifact: `{logical}`.\n",
        metadata={"title": title, "author": "agent", "agent": agent,
                  "date": datetime.now(UTC).isoformat(), "output_type": kind, **extra},
        contract_action="write_vault",
    )


async def render_html_pdf(content: str) -> bytes:
    """Bound browser concurrency, and use a subprocess-capable loop on Windows."""
    def render():
        from playwright.async_api import Error

        if not _PRINT_SLOTS.acquire(timeout=2):
            raise RuntimeError(t("artifacts.renderFailed"))
        try:
            return asyncio.run(_render_html_pdf(content))
        except Error as exc:
            raise RuntimeError(t("artifacts.renderFailed")) from exc
        finally:
            _PRINT_SLOTS.release()

    return await asyncio.to_thread(render)


async def _render_html_pdf(content: str) -> bytes:
    """Print a self-contained document, without scripts, network or local files.

    The fresh browser is separate from the user's interactive browser sessions.
    A synthetic HTTPS document receives a response-header CSP before parsing;
    context routing aborts every other request, including subframe navigation.
    """
    from playwright.async_api import async_playwright

    if len(content.encode("utf-8")) > MAX_HTML_BYTES:
        raise ValueError(t("artifacts.invalidHtml"))
    async with asyncio.timeout(45), async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        try:
            context = await browser.new_context(java_script_enabled=False, service_workers="block",
                                                accept_downloads=False)
            document_url = "https://artifact.invalid/document"
            delivered = False

            async def route_request(route):
                nonlocal delivered
                if not delivered and route.request.url == document_url and route.request.is_navigation_request():
                    delivered = True
                    await route.fulfill(status=200, content_type="text/html; charset=utf-8", body=content,
                                        headers={"Content-Security-Policy":
                                                 "default-src 'none'; style-src 'unsafe-inline'; "
                                                 "img-src data:; font-src data:; base-uri 'none'; "
                                                 "form-action 'none'; frame-src 'none'; sandbox"})
                else:
                    await route.abort()

            await context.route("**/*", route_request)
            page = await context.new_page()
            await page.goto(document_url, wait_until="load", timeout=15000)
            data = await page.pdf(format="A4", print_background=True, prefer_css_page_size=True,
                                  margin={"top": "16mm", "bottom": "16mm", "left": "16mm", "right": "16mm"})
            if not data.startswith(b"%PDF-"):
                raise RuntimeError("Browser did not produce a PDF")
            return data
        finally:
            await browser.close()


async def export_pdf(projects, writer, *, project: str, filename: str) -> dict:
    source = output_path(projects, project, filename)
    if source.suffix.lower() not in {".html", ".htm"}:
        raise ValueError(t("artifacts.onlyHtml"))
    if not source.is_file():
        raise FileNotFoundError(t("artifacts.missing"))
    if source.stat().st_size > MAX_HTML_BYTES:
        raise ValueError(t("artifacts.invalidHtml"))
    content = await asyncio.to_thread(source.read_text, encoding="utf-8")
    data = await render_html_pdf(content)
    name = f"{source.stem}-{uuid4().hex[:12]}.pdf"
    logical = f"projects/{project}/output/{name}"
    output_path(projects, project, name)
    await writer.awrite_bytes(logical, data, contract_action="write_vault")
    title = next((r.get("title", source.stem) for r in projects.list_output_files(project)
                  if r["filename"] == filename), source.stem)
    await _companion(writer, logical, title, "document-producer", "pdf",
                     {"source_artifact": f"projects/{project}/output/{filename}",
                      "source_sha256": hashlib.sha256(content.encode("utf-8")).hexdigest()})
    from agntspace.agent.artifact_sink import notify_artifact

    notify_artifact({"kind": "pdf", "title": title, "file_path": logical})
    return {"project": project, "filename": name, "path": logical, "source": filename, "title": title}
