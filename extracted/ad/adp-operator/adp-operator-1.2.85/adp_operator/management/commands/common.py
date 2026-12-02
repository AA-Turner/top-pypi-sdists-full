import base64
import json
from pathlib import Path
from typing import Any

import requests

OPS_URI = "https://ops.originhub.tech"
ADP_DIR = Path.home() / ".adp"


def load_auth_from_file() -> dict[str, str]:
    auth_file = ADP_DIR / "authorization"
    if auth_file.exists():
        with auth_file.open("r", encoding="utf-8") as file:
            return json.load(file)
    return {}


def load_token_from_file() -> str:
    token_file = ADP_DIR / "token.adp"
    if token_file.exists():
        return token_file.read_text(encoding="utf-8")
    return ""


def load_licence_data() -> dict[str, Any]:
    licence_file = ADP_DIR / "licence.adp"
    lines = licence_file.read_text(encoding="utf-8").strip().splitlines()
    encoded_data = "".join(lines[1:-1])
    return json.loads(base64.b64decode(encoded_data).decode("utf-8"))


def make_authenticated_request(method: str, url: str, **kwargs: Any) -> requests.Response:
    cookies = load_auth_from_file()
    session = requests.Session()
    for name, value in cookies.items():
        session.cookies.set(name, value)
    if method.lower() != "get" and "csrftoken" in cookies:
        headers = kwargs.get("headers", {})
        headers["X-CSRFToken"] = cookies["csrftoken"]
        kwargs["headers"] = headers
    return session.request(method, url, **kwargs)
