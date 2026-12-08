"""Build and send Discord webhook messages with Python objects."""

from dhooks_lite.client import UserAgent, Webhook, WebhookResponse
from dhooks_lite.embed import Author, Embed, Field, Footer, Image, Thumbnail

__version__ = "2.1.0"
__title__ = "dhooks_lite"
__url__ = "https://github.com/AllianceAuth-Apps/dhooks-lite"

__all__ = [
    "Author",
    "Embed",
    "Field",
    "Footer",
    "Image",
    "Thumbnail",
    "UserAgent",
    "Webhook",
    "WebhookResponse",
]
