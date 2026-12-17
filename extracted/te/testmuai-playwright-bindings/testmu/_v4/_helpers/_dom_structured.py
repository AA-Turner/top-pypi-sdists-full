"""Common structured (accessibility-tree) DOM capture + serializer.

General DOM infrastructure holding the nested ``AxNode`` representation, the
``build_structured_dom`` serializer, and the CDP tree-capture glue. Used by the
textual heal path today but not specific to it.

The serialize logic produces a stable, nested index space so a recorded
extraction's ``el(i)`` references resolve consistently at record, replay, and heal
time. It walks a binding-local ``AxNode`` so it has no external dependencies.
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any

_log = logging.getLogger("testmu")

# Structural-container roles that never render — children promoted to the
# container's depth (mirrors Playwright normalizeGenericRoles for always-redundant
# roles). 'generic' is handled separately (kept when structural).
_ALWAYS_COLLAPSE = frozenset({"none", "rootwebarea", "webarea", "genericcontainer"})
# Static-text roles render as `text: ...` without an index.
_TEXT_ROLES = frozenset({"statictext", "text"})


@dataclass
class AxNode:
    """Binding-local accessibility node read by the serializer."""

    role: str = ""
    name: str = ""
    description: str = ""
    value: str = ""
    url: str | None = None
    level: int | None = None
    checked: bool | str | None = None
    disabled: bool = False
    selected: bool | None = None
    expanded: bool | None = None
    pressed: bool | str | None = None
    required: bool = False
    readonly: bool = False
    focused: bool = False
    is_visible: bool | None = None
    in_viewport: bool | None = None
    backend_dom_node_id: int | None = None
    # Capture-only fields (A2): set by the frame-aware CDP/snapshot parsers
    # ported from the runner's accessibility.py so the port stays a verbatim
    # AccessibilityNode->AxNode rename. Additive and inert to the serializer —
    # serialize_ax_tree never reads them. Names/defaults match the runner's
    # src.browser_protocol.AccessibilityNode exactly (A3 parity).
    bounding_box: dict[str, float] | None = None
    autocomplete: str | None = None
    multiselectable: bool | None = None
    orientation: str | None = None
    roledescription: str | None = None
    haspopup: str | None = None
    keyshortcuts: str | None = None
    # Actionable annotation (ax_tree/_actionable.py): set from a DOMSnapshot
    # after capture. ``clickable`` = the DOM says a user can click it though
    # its AX role doesn't; ``display_name`` = the label a promoted
    # generic/role-less node renders with; ``dom_hint`` = the id/class/testid
    # /label attributes that identify it. All inert until annotation runs.
    clickable: bool = False
    display_name: str = ""
    dom_hint: str = ""
    # CDP ``ignored`` and its ``ignoredReasons`` names (e.g. ``inertElement``
    # behind a modal); False / empty when the AX tree does not ignore it.
    ignored: bool = False
    ignored_reasons: tuple[str, ...] = ()
    # A radio/checkbox's own ``<label>`` AxNode when that label covers the
    # control on screen (set by ax_tree/_actionable.py): the control's ref
    # then grounds on the label, which takes the click.
    via_label: "AxNode | None" = None
    # Another element is painted on top at this control's centre (a drawer,
    # an overlay), so a pointer click lands there instead (set by
    # ax_tree/_actionable.py).
    covered: bool = False
    children: list["AxNode"] = field(default_factory=list)

    def __post_init__(self) -> None:
        # AX ``value`` may arrive numeric: a range slider, number spinbutton,
        # meter, or progressbar reports its value as an int/float (Playwright's
        # accessibility snapshot returns e.g. ``50``, CDP an AXValue number).
        # The serializer treats ``value`` as text (len/truncate), so a numeric
        # value crashed the WHOLE page snapshot. Coerce to str at the single
        # construction boundary; ``None``/``""`` normalize to ``""`` so the
        # ``if node.value`` guards still read "no value", and ``0`` renders as
        # ``"0"`` (a real value, not empty).
        if self.value is None:
            self.value = ""
        elif not isinstance(self.value, str):
            self.value = str(self.value)


@dataclass
class StructuredDom:
    """``text`` = nested prompt snapshot; ``index_to_backend_id`` maps each
    rendered ``[i]`` to its CDP backend_dom_node_id for el(i) resolution."""

    text: str
    index_to_backend_id: dict[int, int]
    # Set by capture_structured_dom when it attaches iframe content: a node inside
    # an iframe is keyed by a negative id in index_to_backend_id, mapped here to
    # (its frame id, its real backend node id); frame_captures is the frame forest
    # that frame id belongs to. Both empty for a page without iframes.
    frame_nodes: dict[int, tuple[str, int]] = field(default_factory=dict)
    frame_captures: list = field(default_factory=list)


def build_structured_dom(root: AxNode) -> StructuredDom:
    lines: list[str] = []
    index_to_backend_id: dict[int, int] = {}
    counter = [0]
    _walk(root, 0, lines, index_to_backend_id, counter)
    return StructuredDom(text="\n".join(lines), index_to_backend_id=index_to_backend_id)


def _walk(node: AxNode, depth: int, lines: list[str],
          index_to_backend_id: dict[int, int], counter: list[int]) -> None:
    role = (node.role or "").strip().lower()

    # Visibility / viewport filter — exclude the node but still walk its children
    # at the same depth (so a hidden wrapper doesn't drop visible descendants).
    if node.is_visible is False or node.in_viewport is False:
        _walk_children(node, depth, lines, index_to_backend_id, counter)
        return

    if role in _TEXT_ROLES:
        if node.name:
            lines.append(f'{"  " * depth}text: {node.name}')
        return

    if _should_collapse(role, node):
        _walk_children(node, depth, lines, index_to_backend_id, counter)
        return

    counter[0] += 1
    index = counter[0]
    indent = "  " * depth
    lines.append(_render_line(node, role, index, indent))
    if node.backend_dom_node_id is not None:
        index_to_backend_id[index] = node.backend_dom_node_id
    if node.url:
        lines.append(f'{"  " * (depth + 1)}/url: {node.url}')

    _walk_children(node, depth + 1, lines, index_to_backend_id, counter)


def _walk_children(node: AxNode, depth: int, lines: list[str],
                   index_to_backend_id: dict[int, int], counter: list[int]) -> None:
    for child in node.children:
        _walk(child, depth, lines, index_to_backend_id, counter)


def _should_collapse(role: str, node: AxNode) -> bool:
    if role in _ALWAYS_COLLAPSE:
        return True
    if role == "generic":
        # A wrapper whose only content is text is the element that holds that
        # text (a label, a value): keep it so el(i) can anchor on it.
        return _visible_child_count(node) < 2 and not _holds_only_text(node)
    return False


def _visible_children(node: AxNode) -> list[AxNode]:
    return [
        c for c in node.children
        if c.is_visible is not False and c.in_viewport is not False
    ]


def _visible_child_count(node: AxNode) -> int:
    return len(_visible_children(node))


def _holds_only_text(node: AxNode) -> bool:
    kids = _visible_children(node)
    return (
        len(kids) == 1
        and (kids[0].role or "").strip().lower() in _TEXT_ROLES
        and bool(kids[0].name)
    )


def _render_line(node: AxNode, role: str, index: int, indent: str) -> str:
    parts = [f'{indent}[{index}] {role} "{node.name}"']
    if node.level is not None:
        parts.append(f"[level={node.level}]")
    if node.checked is True:
        parts.append("[checked]")
    elif node.checked == "mixed":
        parts.append("[checked=mixed]")
    if node.disabled:
        parts.append("[disabled]")
    if node.selected is True:
        parts.append("[selected]")
    if node.expanded is True:
        parts.append("[expanded]")
    if node.pressed is True:
        parts.append("[pressed]")
    if node.required:
        parts.append("[required]")
    if node.readonly:
        parts.append("[readonly]")
    if node.focused:
        parts.append("[focused]")
    if node.value:
        parts.append(f'value="{node.value}"')
    if node.description:
        parts.append(f'[desc="{node.description}"]')
    return " ".join(parts)


# ---------------------------------------------------------------------------
# CDP tree capture (integration glue). Produces an AxNode tree with
# is_visible/in_viewport derived from DOM.getBoxModel boxes, so
# build_structured_dom's viewport filter is effective. Not unit-tested (CDP I/O).
# ---------------------------------------------------------------------------

_SKIP_BOX_ROLES = frozenset({"none", "generic", "rootwebarea", "webarea"})


def _is_visible(box: dict | None) -> bool | None:
    if box is None:
        return None
    return box.get("width", 0) > 0 and box.get("height", 0) > 0


def _is_in_viewport(box: dict | None, vw: float, vh: float) -> bool | None:
    if box is None:
        return None
    x, y = box.get("x", 0), box.get("y", 0)
    w, h = box.get("width", 0), box.get("height", 0)
    if x + w < 0 or x > vw:
        return False
    if y + h < 0 or y > vh:
        return False
    return True


def _cdp_prop(properties: list[dict] | None, name: str) -> Any:
    if not properties:
        return None
    for p in properties:
        if p.get("name") == name:
            v = p.get("value", {})
            return v.get("value") if isinstance(v, dict) else None
    return None


def _ax_value(node: dict, key: str) -> str:
    info = node.get(key, {})
    return info.get("value", "") if isinstance(info, dict) else ""


def _parse_node(node: dict, by_id: dict[str, dict], vw: float, vh: float) -> AxNode:
    props = node.get("properties", [])
    box = node.get("_bounding_box")
    children = []
    for cid in node.get("childIds", []):
        child = by_id.get(cid)
        if child:
            children.append(_parse_node(child, by_id, vw, vh))
    return AxNode(
        role=_ax_value(node, "role"),
        name=_ax_value(node, "name"),
        description=_ax_value(node, "description"),
        value=_ax_value(node, "value"),
        url=_cdp_prop(props, "url"),
        level=_cdp_prop(props, "level"),
        checked=_cdp_prop(props, "checked"),
        disabled=_cdp_prop(props, "disabled") or False,
        selected=_cdp_prop(props, "selected"),
        expanded=_cdp_prop(props, "expanded"),
        pressed=_cdp_prop(props, "pressed"),
        required=_cdp_prop(props, "required") or False,
        readonly=_cdp_prop(props, "readonly") or False,
        focused=_cdp_prop(props, "focused") or False,
        is_visible=_is_visible(box),
        in_viewport=_is_in_viewport(box, vw, vh),
        backend_dom_node_id=node.get("backendDOMNodeId"),
        children=children,
    )


async def capture_structured_dom(page) -> StructuredDom | None:
    """Capture the current viewport as a structured (nested) DOM snapshot.

    getFullAXTree → fetch DOM.getBoxModel boxes for visible non-container nodes →
    derive is_visible/in_viewport → AxNode tree → build_structured_dom. Returns
    None if the tree is empty or capture fails.
    """
    from testmu._v4._helpers._perception import perception_for
    return await perception_for(page).structured_dom()


async def _capture_structured_dom_portable(page) -> StructuredDom | None:
    """Portable aria-snapshot tree (no boxes, so no viewport filter — like a
    whole-page capture); el(i) indices map to portable handles."""
    from testmu._aria_perception._snapshot import PlaywrightInternalsError
    from testmu._v4._helpers.aria_perception import capture_tree_portable
    try:
        tree = await capture_tree_portable(page)
        return build_structured_dom(tree) if tree is not None else None
    except PlaywrightInternalsError:
        raise
    except Exception as e:  # noqa: BLE001
        _log.warning("[dom_structured] portable capture failed: %s", e)
        return None


async def _capture_structured_dom_cdp(page) -> StructuredDom | None:
    vp = page.viewport_size or {}
    vw = vp.get("width")
    vh = vp.get("height")
    if not vw or not vh:
        # viewport_size is None when Playwright connects over CDP (grid / real
        # device) since the viewport was never set. Read the live viewport
        # directly so the in-viewport filter stays effective. Mirrors the TS binding.
        try:
            dims = await page.evaluate(
                "() => ({ width: window.innerWidth, height: window.innerHeight })"
            )
            if dims and dims.get("width") and dims.get("height"):
                vw, vh = dims["width"], dims["height"]
        except Exception:  # noqa: BLE001
            pass
    vw = float(vw or 1280)
    vh = float(vh or 800)
    try:
        cdp = await page.context.new_cdp_session(page)
        try:
            result = await cdp.send("Accessibility.getFullAXTree", {})
            nodes = result.get("nodes", [])
            if not nodes:
                return None

            box_targets = []
            for node in nodes:
                bid = node.get("backendDOMNodeId")
                if not bid:
                    continue
                role = _ax_value(node, "role").strip().lower()
                if role not in _SKIP_BOX_ROLES:
                    box_targets.append(bid)

            boxes: dict[int, dict] = {}

            async def _fetch(bid: int):
                try:
                    r = await cdp.send("DOM.getBoxModel", {"backendNodeId": bid})
                    border = r.get("model", {}).get("border", [])
                    if len(border) >= 8:
                        xs = border[0::2][:4]
                        ys = border[1::2][:4]
                        x, y = min(xs), min(ys)
                        boxes[bid] = {"x": x, "y": y,
                                      "width": max(xs) - x, "height": max(ys) - y}
                except Exception:  # noqa: BLE001
                    pass

            if box_targets:
                await asyncio.gather(*(_fetch(b) for b in box_targets))

            by_id: dict[str, dict] = {}
            for node in nodes:
                nid = node.get("nodeId")
                if nid:
                    bid = node.get("backendDOMNodeId")
                    if bid and bid in boxes:
                        node["_bounding_box"] = boxes[bid]
                    by_id[nid] = node

            root = next((n for n in nodes if not n.get("parentId")), nodes[0])
            tree = _parse_node(root, by_id, vw, vh)
        finally:
            await cdp.detach()
        frame_nodes, frame_captures = await _attach_frames(page, tree, vw, vh)
        structured = build_structured_dom(tree)
        structured.frame_nodes = frame_nodes
        structured.frame_captures = frame_captures
        return structured
    except Exception as e:  # noqa: BLE001
        _log.warning("[dom_structured] capture failed: %s", e)
        return None


async def _attach_frames(
    page, root: AxNode, vw: float, vh: float,
) -> tuple[dict[int, tuple[str, int]], list]:
    """Put each iframe's own tree under its ``iframe`` node, in place.

    ``getFullAXTree`` without a frame id returns the main frame only, so an app
    inside an iframe is one empty ``iframe`` row. The frames come from
    ``capture_frame_forest`` (the capture the click heal uses: nested and
    out-of-process frames, hidden frames skipped). A node inside a frame gets a
    negative id, mapped in the returned dict to (frame id, real backend node id),
    since backend ids of an out-of-process frame can repeat the page's. Never raises.
    """
    try:
        if len(page.frames) <= 1:
            return {}, []
        from testmu._v4._helpers.ax_tree import capture_frame_forest

        forest = await capture_frame_forest(page, viewport_width=vw, viewport_height=vh)
    except Exception as e:  # noqa: BLE001
        _log.warning("[dom_structured] frame capture failed: %s", e)
        return {}, []
    frame_nodes: dict[int, tuple[str, int]] = {}

    def attach(tree: AxNode, captures: list) -> None:
        by_owner = {
            fc.owner_backend_node_id: fc for fc in captures
            if fc.tree is not None and fc.owner_backend_node_id is not None
        }
        if not by_owner:
            return
        stack = [tree]
        while stack:
            node = stack.pop()
            fc = by_owner.get(node.backend_dom_node_id)
            if fc is None or (node.role or "").strip().lower() != "iframe":
                stack.extend(node.children)
                continue
            attach(fc.tree, fc.children)
            remap = [fc.tree]
            while remap:
                n = remap.pop()
                if n.backend_dom_node_id is not None and n.backend_dom_node_id > 0:
                    key = -(len(frame_nodes) + 1)
                    frame_nodes[key] = (fc.frame_id, n.backend_dom_node_id)
                    n.backend_dom_node_id = key
                remap.extend(n.children)
            node.children = list(node.children) + [fc.tree]

    attach(root, forest.frame_captures)
    return frame_nodes, forest.frame_captures
