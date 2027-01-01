# <!-- @scry.entry
# id: code.photo-split-vision~30794af7
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:photo-split", "photo-split", "topic:vision-model",
#        "vision-model", "drop-0269", "scope:agent-lib", "agent-lib",
#        "kind:code", "code", "openrouter", "spend-guard", "escalation"]
# summary: >
#   The P3 half of the drop-0269 splitter (design section 4): the
#   triggers that mark a procedural split as uncertain (a box no single
#   print would have, called odd_size; one box over 92% of the frame;
#   ink under 2%; a box on three edges; never a camera photo) and a
#   vision client that returns boxes, clockwise upright degrees and a
#   confidence. Provider, model and key come from the photo_split role
#   of providers.yaml, with no default model. Every call passes the
#   spend guard and asks only providers that do not collect data. Also:
#   escalation, merged prints, photo boxes JSON, odd size, OpenRouter,
#   gemini flash-lite, vision model role.
# rationale: >
#   The procedural split still misses some pages; the originator chooses
#   whether the uncertain ones are sent off the box.
# applies: >
#   tuning which scans are sent to the vision model, debugging a vision
#   split, checking what leaves the box, changing the vision model
# seeded_questions:
#   - "Which scans does the photo splitter send to the vision model?"
#   - "photo split escalation triggers"
#   - "how is the vision call spend guarded"
#   - "Which model does the photo splitter use and where is it set?"
# implements:
#   - "design.drop-0269-photo-split~1f470546#U2"
# @scry.entry.end -->
"""Escalation triggers and the vision client of the photo splitter.

The client takes its provider, model and key from the photo_split role
of providers.yaml; no model is named here.
"""
import base64
import io
import json
import urllib.request

from PIL import Image

from agent.lib import photo_split_core as core
from agent.lib import provider
from agent.lib import spend_guard

ROLE = "photo_split"  # providers.yaml: which provider and model
SEND_LONG = 1024

FULL_FRAME = 0.92
MIN_INK = 0.02
# one print's sides, as shares of the page's long side (3300 px = 11 in):
# 3.5x3.5 up to 4x6
PRINT_SHORT = (850 / 3300, 1350 / 3300)
PRINT_LONG = (850 / 3300, 1900 / 3300)

PROMPT = (
    "This is a flatbed scan of one or more printed photos on a white "
    "background. Return JSON only: {\"photos\": [{\"box_2d\": [ymin, xmin, "
    "ymax, xmax], \"rotate_cw\": 0, \"confidence\": 0.0}]}. One entry per "
    "physical print, in reading order. box_2d is the print's outline on a "
    "0-1000 scale. rotate_cw is 0, 90, 180 or 270: the clockwise rotation "
    "that makes that photo upright. confidence (0 to 1) is how sure you "
    "are of rotate_cw.")
# rotate_cw and confidence are recorded only: in the 2026-12-28 trial the
# model's answer did not follow the input's rotation.


def _odd_size(box, page_long):
    """A box no single print would have: two prints still merged, a cut
    through a picture, or a print of an unusual size."""
    short, long = sorted([box[2] - box[0], box[3] - box[1]])
    return not (PRINT_SHORT[0] * page_long <= short
                <= PRINT_SHORT[1] * page_long
                and PRINT_LONG[0] * page_long <= long
                <= PRINT_LONG[1] * page_long)


def triggers(scan):
    """Reasons this procedural split is uncertain (empty = certain)."""
    if scan["whole"]:
        return []
    g, white, scale = scan["gray"], scan["white"], scan["scale"]
    h, w = g.shape
    boxes = [[b[0] * scale, b[1] * scale, b[2] * scale, b[3] * scale]
             for b in scan["boxes"]]
    out = []
    if (g < white - core.DELTA).mean() < MIN_INK:
        out.append("low_ink")
    if len(boxes) == 1:
        a = boxes[0]
        if (a[2] - a[0]) * (a[3] - a[1]) > FULL_FRAME * w * h:
            out.append("full_frame")
    if any(sum([x0 <= 0.01 * w, y0 <= 0.01 * h,
                x1 >= 0.99 * w, y1 >= 0.99 * h]) >= 3
           for x0, y0, x1, y1 in boxes):
        out.append("three_edges")
    if any(_odd_size(b, max(scan["size"])) for b in scan["boxes"]):
        out.append("odd_size")
    return out


def parse(text, size):
    """Model text -> [{box (full-res px), rotate_cw, confidence}].
    Raises ValueError on anything malformed."""
    W, H = size
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json")
    data = json.loads(text)
    photos = data["photos"] if isinstance(data, dict) else data
    out = []
    for p in photos:
        y0, x0, y1, x1 = [float(v) for v in p["box_2d"]]
        if not (0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000):
            raise ValueError(f"box out of range: {p['box_2d']}")
        if (x1 - x0) * (y1 - y0) < core.MIN_AREA * 1e6:
            continue
        turn = int(p.get("rotate_cw", 0))
        if turn not in (0, 90, 180, 270):
            turn, conf = 0, 0.0
        else:
            conf = float(p.get("confidence", 0.0))
        out.append({"box": [x0 * W / 1000, y0 * H / 1000,
                            x1 * W / 1000, y1 * H / 1000],
                    "rotate_cw": turn, "confidence": conf})
    return out


def role_settings(root=None):
    """The photo_split role's provider, model and key. There is no
    default model: a missing role or key is an error."""
    settings = provider.resolve_provider(ROLE, root=root)
    if settings is None:
        raise provider.ProviderError(
            f"role {ROLE!r} has no entry in providers.yaml: add roles.{ROLE} "
            "with a provider and a model")
    return settings


def _post(url, key, payload):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Authorization": "Bearer " + key,
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


class VisionClient:
    """One guarded call per scan. `post` is replaced in tests."""

    def __init__(self, directive=None, post=_post, guard=spend_guard,
                 settings=None, root=None):
        self.directive, self.post, self.guard = directive, post, guard
        self.settings = settings or role_settings(root)
        self.model = self.settings["model"]

    def __call__(self, path, size):
        """(photos, usage). Raises spend_guard.SpendRefused when the cap
        is reached, ValueError or OSError when the call fails."""
        with Image.open(path) as im:
            im = im.convert("RGB")
            im.thumbnail((SEND_LONG, SEND_LONG))
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=85)
        url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
        grant = self.guard.authorize(
            self.settings["spend_provider"], self.settings["estimate_usd"],
            what="photo split vision call",
            directive=self.directive)
        url_ = self.settings["base_url"].rstrip("/") + "/v1/chat/completions"
        reply = self.post(url_, self.settings["api_key"], {
            "model": self.model,
            "max_tokens": self.settings["max_output_tokens"], "temperature": 0,
            "response_format": {"type": "json_object"},
            "usage": {"include": True},
            "provider": {"data_collection": "deny"},
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": PROMPT},
                {"type": "image_url", "image_url": {"url": url}}]}]})
        usage = reply.get("usage") or {}
        if usage.get("cost") is not None:
            self.guard.settle(grant.call_id, float(usage["cost"]))
        try:
            text = reply["choices"][0]["message"]["content"]
            return parse(text, size), usage
        except (KeyError, IndexError, TypeError, AttributeError) as e:
            raise ValueError(f"unusable vision reply: {e!r}") from e
