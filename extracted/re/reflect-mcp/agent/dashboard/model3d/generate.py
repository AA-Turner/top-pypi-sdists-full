# @scry.entry
# id: code.model3d-generate~f9a885e1
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:dashboard", "dashboard", "topic:3d-models", "3d-models",
#        "stl", "3d-printing", "manifold"]
# summary: >
#   Turns a plain description of an object into JavaScript for the
#   manifold-3d geometry library, by one model call on the role "model3d"
#   in providers.yaml (claude-sonnet-5-6 on the box's Claude login). A
#   refine or a repair sends the current code with the change or the error.
#   The code is never run on the server. Also: text to 3D, description to
#   model, prompt, STL maker, parametric geometry.
# rationale: >
#   The originator asked for a model maker driven by a description.
# applies: >
#   changing what the model is told to write, changing the model, debugging
#   a generation that returns no code
# seeded_questions:
#   - "How does the text-to-3D maker write geometry?"
#   - "Which model writes the 3D model code?"
# @scry.entry.end
"""Description to manifold-3d code."""
from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Optional

ROLE = "model3d"
DEFAULT_MODEL = "claude-sonnet-5-6"
MAX_TOKENS = 6000
TIMEOUT_S = 90.0

SYSTEM = """\
You write JavaScript that builds one 3D-printable part with the manifold-3d
library. Reply with exactly one ```js code block and nothing else.

The block is the BODY of a function. It must end with `return model;` where
model is a Manifold. In scope: Manifold, CrossSection. No imports, no other
globals, no network, no DOM.

Units are millimetres. Z is up. The part is printed as it stands on the
z = 0 plane, so give it a flat base and avoid unsupported overhangs where the
design allows. The part is re-centred on the plate for you.

API (angles in degrees):
  Manifold.cube([x,y,z], center=false)
  Manifold.cylinder(height, radiusBottom, radiusTop=radiusBottom,
                    segments=0, center=false)   // axis Z; segments 6 = hexagon
  Manifold.sphere(radius, segments=0)
  Manifold.union([a,b,...]); Manifold.difference(a, b); Manifold.hull([a,b,...])
  a.add(b); a.subtract(b); a.intersect(b)
  a.translate([x,y,z]); a.rotate([x,y,z]); a.scale([x,y,z]); a.mirror([x,y,z])
  a.trimByPlane([nx,ny,nz], offset)            // keeps the side the normal points to
  new CrossSection([[[x,y],...]])              // outline, counter-clockwise
  CrossSection.circle(r, segments); CrossSection.square([x,y], center)
  cs.offset(delta, 'Round'); cs.add(o); cs.subtract(o); cs.hull()
  cs.translate([x,y]); cs.rotate(deg)
  cs.extrude(height, nDivisions=0, twistDegrees=0, scaleTop=[1,1], center=false)
  cs.revolve(segments=0, degrees=360)          // turns the X/Y profile around
                                               // the Y axis; Y becomes Z
Every call returns a new object; nothing changes in place.

Rules:
- Put the main dimensions in named consts at the top, each with a short comment.
- The result must be ONE solid piece. Parts that belong together overlap by at
  least 0.5 mm, not merely touch. Check every part's coordinates, especially
  after a rotate: rotation is about the origin.
- Walls at least 1.6 mm thick. Fit inside 220 x 220 x 250 mm.
- Choose sensible real-world sizes when the description gives none.
"""

_FENCE = re.compile(r"```(?:js|javascript)?\s*\n(.*?)```", re.S)


class GenerateError(Exception):
    """A plain sentence for the person who asked."""


def build_prompt(description: str, code: str = "", error: str = "") -> str:
    if code and error:
        return (f"The part: {description}\n\nThis code failed with: {error}\n\n"
                f"```js\n{code}\n```\n\nReturn the whole corrected block.")
    if code:
        return (f"Here is the current part:\n\n```js\n{code}\n```\n\n"
                f"Change it: {description}\n\nReturn the whole new block.")
    return f"The part: {description}"


def extract_code(reply: str) -> str:
    found = _FENCE.findall(reply or "")
    code = (found[-1] if found else "").strip()
    if not code or "return" not in code:
        raise GenerateError("The model did not return usable code. Try again "
                            "or describe the part differently.")
    return code


def generate(description: str, code: str = "", error: str = "",
             *, root: Optional[Path] = None) -> dict:
    """{code, model, input_tokens, output_tokens, cost_usd, seconds}."""
    from agent.lib import llm, provider  # noqa: PLC0415
    model, cfg = provider.resolve_caller(ROLE, DEFAULT_MODEL, root=root)
    grant = provider.authorize_spend(cfg, "3d model code")
    started = time.monotonic()
    try:
        got = llm.complete_with_usage(
            build_prompt(description, code, error), model=model,
            max_tokens=MAX_TOKENS, timeout_s=TIMEOUT_S, system=SYSTEM,
            max_retries=0)
    except Exception as exc:  # noqa: BLE001 - said to the person, not swallowed
        raise GenerateError(f"The call to {model} failed: {exc}") from exc
    finally:
        if grant is not None:
            from agent.lib import spend_guard  # noqa: PLC0415
            spend_guard.settle(grant.call_id, cfg["estimate_usd"])
    return {"code": extract_code(got.text), "model": model,
            "input_tokens": got.prompt_tokens, "output_tokens": got.output_tokens,
            "cost_usd": round(got.cost_usd, 4),
            "seconds": round(time.monotonic() - started, 1)}
