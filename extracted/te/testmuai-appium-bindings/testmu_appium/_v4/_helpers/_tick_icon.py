"""On/off state of a checkbox or radio that an iOS app draws as an icon.

iOS has no checkbox control, so apps draw one: an image whose name says what is
drawn, beside a label or inside a tappable row. ``tick_states`` reads the name and
returns the state against the node that already earns a row for that control.
"""

#: SF Symbols that only ever draw a checkbox or a radio, and the state each shows.
_SYMBOLS = {
    "square": False,
    "checkmark.square": True,
    "checkmark.square.fill": True,
    "largecircle.fill.circle": True,
    "circle.inset.filled": True,
}

#: Symbols and spoken labels that also appear as decoration or status ("Payment
#: done" beside a ticked circle). They count only when lined up with a second icon
#: that is off or that draws nothing but a checkbox or radio.
_SHARED_SYMBOLS = {
    "circle": False,
    "checkmark.circle": True,
    "checkmark.circle.fill": True,
    "selected": True,
}

#: The largest side, in points, of an image read as a tick icon.
MAX_ICON_SIDE = 48
#: How far apart two icons' centres may be and still share a column or a row.
_ALIGNED_WITHIN = 4
#: How far above or below an icon's middle its label may end, in points.
_LABEL_REACH = 24
#: How many containers a label may be away from its icon.
_MAX_LABEL_CLIMB = 3


def read_icon(attrs):
    """``(state, shared)`` for an image that draws a tick state, else None.

    The label is read only where there is no name: iOS speaks every kind of tick,
    a plain success mark included, as "selected".
    """
    value = (attrs.get("name") or attrs.get("label") or "").strip()
    symbol = value.lower()
    if symbol in _SYMBOLS:
        return _SYMBOLS[symbol], False
    if symbol in _SHARED_SYMBOLS:
        return _SHARED_SYMBOLS[symbol], True
    return None


def _centre(box):
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def _aligned(a, b):
    (ax, ay), (bx, by) = _centre(a), _centre(b)
    return abs(ax - bx) <= _ALIGNED_WITHIN or abs(ay - by) <= _ALIGNED_WITHIN


def tick_states(root, parent_of, *, type_of, bounds_of, has_row, is_owner):
    """``{node: bool}``: the row-earning node of each drawn control → its state.

    ``has_row`` says whether a node is published; ``is_owner`` whether that row is
    one control rather than a container of several.
    """
    icons = {}
    for node in root.iter():
        if type_of(node) != "Image" or node.attrib.get("visible") != "true":
            continue
        box = bounds_of(node.attrib)
        if box is None or max(box[2] - box[0], box[3] - box[1]) > MAX_ICON_SIDE:
            continue
        read = read_icon(node.attrib)
        if read is not None:
            icons[node] = (read[0], read[1], box)
    icons = {
        node: (state, box) for node, (state, shared, box) in icons.items()
        if not shared or any(
            other is not node and _aligned(box, other_box)
            and not (other_state and other_shared)
            for other, (other_state, other_shared, other_box) in icons.items())
    }

    def icons_under(node):
        return sum(1 for inner in node.iter() if inner in icons)

    def owner_of(icon):
        node = parent_of.get(icon)
        while node is not None and icons_under(node) == 1:
            if has_row(node):
                return node if is_owner(node) else None
            node = parent_of.get(node)
        return None

    def label_of(icon, box):
        node, middle = icon, _centre(box)[1]

        def beside(text, reach):
            _, top, _, bottom = bounds_of(text.attrib)
            return top - reach <= middle <= bottom + reach

        for _ in range(_MAX_LABEL_CLIMB):
            node = parent_of.get(node)
            if node is None:
                return None
            texts = [t for t in node.iter() if type_of(t) == "StaticText"
                     and has_row(t) and (t.get("label") or t.get("name"))]
            if not texts:
                continue
            if icons_under(node) == 1:
                return next((t for t in texts if beside(t, _LABEL_REACH)), None)
            return min((t for t in texts if beside(t, 0)), key=lambda t: abs(
                _centre(bounds_of(t.attrib))[0] - _centre(box)[0]), default=None)
        return None

    found = {}
    for icon, (state, box) in icons.items():
        target = owner_of(icon) or label_of(icon, box)
        if target is not None:
            found.setdefault(target, state)
    return found
