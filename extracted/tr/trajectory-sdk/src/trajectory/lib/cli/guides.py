from __future__ import annotations

import httpx2

DOCS_URL = "https://docs.trajectory.ai"
AUTHENTICATION_URL = f"{DOCS_URL}/authentication"


class GuideLinks:
  @staticmethod
  def for_setup(template: str, can_train: bool = True) -> list[dict[str, str]]:
    if template == "connect":
      pages = [("Capture production traces", "guides/production-traces")]
    else:
      pages = [
        ("Set up and diagnose a benchmark", "guides/spec"),
        ("Evaluate a model", "guides/evaluations"),
      ]
      if template == "cookbook" and can_train:
        pages.append(("Train and compare checkpoints", "guides/training"))
    return [{"title": title, "url": f"{DOCS_URL}/{path}"} for title, path in pages]


class DocsError(RuntimeError):
  pass


class PublishedDocs:
  topics = {
    "skill": ".well-known/skills/trajectory/SKILL.md",
    "index": "llms.txt",
    "capture": "guides/production-traces.md",
    "onboarding": "guides/cli.md",
  }

  @classmethod
  def fetch(cls, topic: str) -> dict[str, str]:
    url = f"{DOCS_URL}/{cls.topics[topic]}"
    try:
      response = httpx2.get(url, timeout=10.0)
      response.raise_for_status()
    except httpx2.HTTPError as error:
      raise DocsError(f"Could not load the published documentation at {url}.") from error
    media_type = response.headers.get("Content-Type", "").partition(";")[0].strip().lower()
    if media_type not in {"text/plain", "text/markdown"} or not response.text.strip():
      raise DocsError(f"Expected Markdown or plain text at {url}.")
    return {"url": url, "content": response.text}
