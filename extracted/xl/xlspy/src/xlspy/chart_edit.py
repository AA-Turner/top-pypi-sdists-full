"""Edit the title, axis titles and legend of a chart read from a workbook.

The chart part is edited as text, not through an XML tree, so the prefixes and
``mc:Ignorable`` declarations of the file stay as Excel wrote them.
"""

from __future__ import annotations

import re
from xml.sax.saxutils import escape, unescape


# Legend positions and their DrawingML spelling (also exported by xlspy.charts).
LEGEND_POSITIONS = {
    "right": "r",
    "left": "l",
    "top": "t",
    "bottom": "b",
    "top_right": "tr",
}

_CHART_SPACE_ROOT = re.compile(r"<(?:(\w+):)?chartSpace\b")
_AXES = ("catAx", "valAx", "dateAx", "serAx")


def _chart_prefix(xml: str) -> str:
    match = _CHART_SPACE_ROOT.search(xml)
    return f"{match[1]}:" if match and match[1] else ""


def _drawing_prefix(xml: str) -> str:
    """Prefix of the DrawingML main namespace (``a:`` in Excel's files)."""
    match = re.search(r'xmlns:(\w+)="http://schemas\.openxmlformats\.org/drawingml/2006/main"', xml)
    return f"{match[1]}:" if match else ""


def _edit_title_xml(c: str, a: str, text: str) -> str:
    return (
        f"<{c}title><{c}tx><{c}rich><{a}bodyPr/><{a}p><{a}r><{a}t>{escape(text)}</{a}t>"
        f'</{a}r></{a}p></{c}rich></{c}tx><{c}overlay val="0"/></{c}title>'
    )


def _element(xml: str, c: str, name: str, start: int = 0) -> tuple[int, int] | None:
    """``(start, end)`` of the first ``<c:name>`` element at or after ``start``."""
    opening = re.compile(rf"<{c}{name}(?=[\s>/])[^>]*?(/?)>")
    match = opening.search(xml, start)
    if match is None:
        return None
    if match[1]:
        return match.start(), match.end()
    depth = 0
    tag = re.compile(rf"<(/?){c}{name}(?=[\s>/])[^>]*?(/?)>")
    for item in tag.finditer(xml, match.start()):
        if item[2]:
            continue
        depth += -1 if item[1] else 1
        if depth == 0:
            return match.start(), item.end()
    return None


def _set_title_in(xml: str, c: str, a: str, span: tuple[int, int], text: str | None) -> str:
    """Set the title element that starts at ``span`` (None removes it)."""
    start, end = span
    old = xml[start:end]
    if text is None:
        return xml[:start] + xml[end:]
    run = re.search(rf"<{a}t>.*?</{a}t>|<{a}t/>", old, re.S)
    if run is None:
        return xml[:start] + _edit_title_xml(c, a, text) + xml[end:]
    # Keep the formatting of the first run: its text changes, other runs go.
    paragraph = re.search(rf"<{a}p>.*?</{a}p>", old, re.S)
    first_run = re.search(rf"<{a}r>.*?</{a}r>", old, re.S)
    new = f"<{a}t>{escape(text)}</{a}t>"
    edited = old[: run.start()] + new + old[run.end() :]
    if paragraph and first_run:
        shift = len(new) - (run.end() - run.start())
        runs = list(re.finditer(rf"<{a}r>.*?</{a}r>", edited, re.S))
        for extra in reversed(runs[1:]):
            if paragraph.start() <= extra.start() < paragraph.end() + shift:
                edited = edited[: extra.start()] + edited[extra.end() :]
    return xml[:start] + edited + xml[end:]


def _auto_title_deleted(xml: str, c: str, deleted: bool) -> str:
    value = "1" if deleted else "0"
    updated, count = re.subn(rf'(<{c}autoTitleDeleted\s+val=")[^"]*(")', rf"\g<1>{value}\2", xml, count=1)
    if count or not deleted:
        return updated
    # Schema order: title, autoTitleDeleted, pivotFmts, view3D, ..., plotArea.
    anchor = re.search(rf"<{c}(?:pivotFmts|view3D|floor|sideWall|backWall|plotArea)\b", xml)
    if anchor is None:
        return xml
    return xml[: anchor.start()] + f'<{c}autoTitleDeleted val="1"/>' + xml[anchor.start() :]


def set_chart_title(xml: bytes, text: str | None) -> bytes:
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    a = _drawing_prefix(source) or "a:"
    chart = _element(source, c, "chart")
    if chart is None:
        raise ValueError("the chart part has no chart element")
    body = re.compile(rf"<{c}chart(?=[\s>])[^>]*>").match(source, chart[0])
    if body is None:
        raise ValueError("the chart part has no chart element")
    inner = body.end()
    title = None
    if re.compile(rf"\s*<{c}title(?=[\s>/])").match(source, inner):
        found = _element(source, c, "title", inner)
        title = found
    if title is not None:
        source = _set_title_in(source, c, a, title, text)
    elif text is not None:
        source = source[:inner] + _edit_title_xml(c, a, text) + source[inner:]
    return _auto_title_deleted(source, c, text is None).encode("utf-8")


def _axis_span(source: str, c: str, index: int) -> tuple[int, int] | None:
    spans = []
    for name in _AXES:
        position = 0
        while (found := _element(source, c, name, position)) is not None:
            spans.append(found)
            position = found[1]
    spans.sort()
    return spans[index] if index < len(spans) else None


def set_axis_title(xml: bytes, index: int, text: str | None) -> bytes:
    """Set the title of the ``index``-th axis in document order (0: X, 1: Y)."""
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    a = _drawing_prefix(source) or "a:"
    axis = _axis_span(source, c, index)
    if axis is None:
        raise ValueError("the chart has no such axis")
    start, end = axis
    body = source[start:end]
    found = _element(body, c, "title")
    if found is not None:
        body = _set_title_in(body, c, a, found, text)
    elif text is not None:
        # Schema order: ... axPos, gridlines, title, numFmt, ...
        grid_end = max(
            (m.end() for m in re.finditer(rf"</{c}(?:major|minor)Gridlines>|<{c}(?:major|minor)Gridlines\s*/>", body)),
            default=0,
        )
        anchor = re.compile(
            rf"<{c}(?:numFmt|majorTickMark|minorTickMark|tickLblPos|spPr|txPr|crossAx)\b",
        ).search(body, grid_end)
        at = anchor.start() if anchor else body.rindex(f"</{c}")
        body = body[:at] + _edit_title_xml(c, a, text) + body[at:]
    return (source[:start] + body + source[end:]).encode("utf-8")


def get_axis_title(xml: bytes, index: int) -> str | None:
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    a = _drawing_prefix(source) or "a:"
    axis = _axis_span(source, c, index)
    if axis is None:
        return None
    body = source[axis[0] : axis[1]]
    found = _element(body, c, "title")
    if found is None:
        return None
    runs = re.findall(rf"<{a}t>(.*?)</{a}t>", body[found[0] : found[1]], re.S)
    return unescape("".join(runs)) or None


def get_legend_position(xml: bytes) -> str | None:
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    found = _element(source, c, "legend")
    if found is None:
        return None
    match = re.search(rf'<{c}legendPos\s+val="(\w+)"', source[found[0] : found[1]])
    code = match[1] if match else "r"
    for name, value in LEGEND_POSITIONS.items():
        if value == code:
            return name
    return "right"


def set_legend_position(xml: bytes, position: str | None) -> bytes:
    """Move, add (``position`` given) or remove (None) the chart legend."""
    if position is not None and position not in LEGEND_POSITIONS:
        raise ValueError(f"invalid legend position {position!r}; expected one of {sorted(LEGEND_POSITIONS)}")
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    found = _element(source, c, "legend")
    if position is None:
        if found is not None:
            source = source[: found[0]] + source[found[1] :]
        return source.encode("utf-8")
    code = LEGEND_POSITIONS[position]
    if found is not None:
        body = source[found[0] : found[1]]
        if re.search(rf"<{c}legendPos\b", body):
            body = re.sub(rf'(<{c}legendPos\s+val=")[^"]*(")', rf"\g<1>{code}\2", body, count=1)
        else:
            body = re.sub(rf"(<{c}legend>)", rf'\1<{c}legendPos val="{code}"/>', body, count=1)
        return (source[: found[0]] + body + source[found[1] :]).encode("utf-8")
    plot = _element(source, c, "plotArea")
    if plot is None:
        raise ValueError("the chart has no plot area")
    legend = f'<{c}legend><{c}legendPos val="{code}"/><{c}overlay val="0"/></{c}legend>'
    after = _element(source, c, "dTable", plot[1])
    at = plot[1] if after is None or after[0] != plot[1] else after[1]
    return (source[:at] + legend + source[at:]).encode("utf-8")


# --- series -----------------------------------------------------------------

_SERIES_BODY = (
    "marker",
    "dPt",
    "dLbls",
    "trendline",
    "errBars",
    "cat",
    "val",
    "xVal",
    "yVal",
    "invertIfNegative",
    "pictureOptions",
    "explosion",
    "smooth",
    "bubbleSize",
)
_LINE_GROUPS = frozenset({"lineChart", "line3DChart", "scatterChart", "radarChart", "stockChart"})
_FILLS = r"(?:solidFill|noFill|gradFill|pattFill|blipFill|grpFill)"


def _series_span(source: str, c: str, index: int) -> tuple[int, int]:
    position = 0
    found = None
    for _ in range(index + 1):
        found = _element(source, c, "ser", position)
        if found is None:
            break
        position = found[1]
    if found is None:
        raise IndexError("the chart has no such series")
    return found


def _series_end_of_header(body: str, c: str) -> int:
    """Offset in a ``<c:ser>`` element where idx, order, tx and spPr end."""
    names = "|".join(_SERIES_BODY)
    match = re.search(rf"<{c}(?:{names})\b", body)
    return match.start() if match else body.rindex(f"</{c}ser")


def set_series_title(xml: bytes, index: int, text: str) -> bytes:
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    start, end = _series_span(source, c, index)
    body = source[start:end]
    tx = f"<{c}tx><{c}v>{escape(text)}</{c}v></{c}tx>"
    found = _element(body, c, "tx")
    header = _series_end_of_header(body, c)
    if found is not None and found[0] < header:
        body = body[: found[0]] + tx + body[found[1] :]
    else:
        order = re.search(rf"<{c}order\b[^>]*/>", body)
        if order is None:
            raise ValueError("the series has no order element")
        body = body[: order.end()] + tx + body[order.end() :]
    return (source[:start] + body + source[end:]).encode("utf-8")


def get_series_titles(xml: bytes) -> list[str | None]:
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    titles: list[str | None] = []
    position = 0
    while (found := _element(source, c, "ser", position)) is not None:
        body = source[found[0] : found[1]]
        position = found[1]
        tx = _element(body, c, "tx")
        if tx is None or tx[0] > _series_end_of_header(body, c):
            titles.append(None)
            continue
        text = re.search(rf"<{c}v>(.*?)</{c}v>", body[tx[0] : tx[1]], re.S)
        titles.append(unescape(text[1]) if text else None)
    return titles


def set_series_color(xml: bytes, index: int, color: str) -> bytes:
    """Fill a bar, area or pie series, or draw a line or scatter series, in ``color`` (RRGGBB)."""
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    a = _drawing_prefix(source) or "a:"
    start, end = _series_span(source, c, index)
    groups = re.findall(rf"<{c}(\w+Chart)\b", source[:start])
    line = bool(groups) and groups[-1] in _LINE_GROUPS
    fill = f'<{a}solidFill><{a}srgbClr val="{color}"/></{a}solidFill>'
    body = source[start:end]
    header = _series_end_of_header(body, c)
    sp = _element(body, c, "spPr")
    if sp is None or sp[0] >= header:
        shape = f"<{c}spPr>{f'<{a}ln>{fill}</{a}ln>' if line else fill}</{c}spPr>"
        anchor = max(
            (m.end() for m in re.finditer(rf"<{c}(?:order|tx)\b[^>]*/>|</{c}tx>", body[:header])),
            default=None,
        )
        body = body[:anchor] + shape + body[anchor:]
        return (source[:start] + body + source[end:]).encode("utf-8")
    old = body[sp[0] : sp[1]]
    inner_start = old.index(">") + 1
    inner = old[inner_start : old.rindex("<")] if not old.endswith("/>") else ""
    ln = re.search(rf"<{a}ln\b[^>]*?(?:/>|>.*?</{a}ln>)", inner, re.S)
    strip = re.compile(rf"<{a}{_FILLS}\b[^>]*?(?:/>|>.*?</{a}{_FILLS}>)", re.S)
    if line:
        if ln is None:
            new_ln = f"<{a}ln>{fill}</{a}ln>"
            inner = _insert_before_effects(inner, a, new_ln)
        else:
            text = ln[0]
            if text.endswith("/>"):
                text = text[:-2] + f"></{a}ln>"
            opening = text[: text.index(">") + 1]
            rest = strip.sub("", text[len(opening) :])
            inner = inner[: ln.start()] + opening + fill + rest + inner[ln.end() :]
    else:
        without_ln = inner if ln is None else inner[: ln.start()] + "\0" + inner[ln.end() :]
        without_ln = strip.sub("", without_ln)
        if "\0" in without_ln:
            inner = without_ln.replace("\0", fill + ln[0])  # type: ignore[index]
        else:
            inner = _insert_before_effects(without_ln, a, fill)
    opening = old[:inner_start] if not old.endswith("/>") else old[:-2] + ">"
    shape = f"{opening}{inner}</{c}spPr>"
    body = body[: sp[0]] + shape + body[sp[1] :]
    return (source[:start] + body + source[end:]).encode("utf-8")


def _insert_before_effects(inner: str, a: str, fragment: str) -> str:
    effects = re.search(rf"<{a}(?:effectLst|effectDag|scene3d|sp3d|extLst)\b", inner)
    at = effects.start() if effects else len(inner)
    return inner[:at] + fragment + inner[at:]


# --- data labels, trendlines and axis options --------------------------------

# DrawingML codes mapped back to the user-facing names of xlspy.charts.
_LABEL_POSITIONS_BY_CODE = {
    "ctr": "center",
    "inEnd": "inside_end",
    "inBase": "inside_base",
    "outEnd": "outside_end",
    "t": "above",
    "b": "below",
    "l": "left",
    "r": "right",
    "bestFit": "best_fit",
}
_LABEL_POSITION_CODES = {name: code for code, name in _LABEL_POSITIONS_BY_CODE.items()}
_TRENDLINE_TYPES_BY_CODE = {
    "linear": "linear",
    "exp": "exponential",
    "log": "logarithmic",
    "poly": "polynomial",
    "power": "power",
    "movingAvg": "moving_average",
}
_TRENDLINE_TYPE_CODES = {name: code for code, name in _TRENDLINE_TYPES_BY_CODE.items()}
_CHART_GROUPS = (
    "barChart",
    "bar3DChart",
    "lineChart",
    "line3DChart",
    "areaChart",
    "area3DChart",
    "scatterChart",
    "pieChart",
    "pie3DChart",
    "doughnutChart",
    "radarChart",
    "stockChart",
    "bubbleChart",
    "surfaceChart",
    "surface3DChart",
    "ofPieChart",
)


def _attr_escape(value: str) -> str:
    return escape(value, {'"': "&quot;"})


def _chart_attr_value(tag: str, name: str) -> str | None:
    match = re.search(rf'\b{name}\s*=\s*"([^"]*)"|\b{name}\s*=\s*\'([^\']*)\'', tag)
    if match is None:
        return None
    raw = match.group(1) if match.group(1) is not None else match.group(2)
    return unescape(raw, {"quot": '"'})


def _axis_number_text(value: int | float) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _float_or_none(raw: str | None) -> float | None:
    if raw is None:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def _bool_value(tag: str, name: str) -> bool:
    return _chart_attr_value(tag, name) == "1"


def _elements(source: str, c: str, name: str, start: int = 0) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    position = start
    while (found := _element(source, c, name, position)) is not None:
        spans.append(found)
        position = found[1]
    return spans


def _chart_groups(source: str, c: str) -> list[tuple[int, int]]:
    """Spans of the top-level chart groups (``barChart`` and friends)."""
    plot = _element(source, c, "plotArea")
    if plot is None:
        return []
    groups: list[tuple[int, int]] = []
    search_from = plot[0]
    while True:
        opening = re.search(rf"<{c}({'|'.join(_CHART_GROUPS)})(?=[\s>/])", source[search_from:plot[1]])
        if opening is None:
            return groups
        start = search_from + opening.start()
        span = _element(source, c, opening.group(1), start)
        if span is None or span[1] > plot[1]:
            return groups
        groups.append(span)
        search_from = span[1]


def _chart_level_dlbls(group_body: str, c: str) -> tuple[int, int] | None:
    """The chart-level ``dLbls`` of a group: the one after its last series."""
    series = _elements(group_body, c, "ser")
    after = series[-1][1] if series else 0
    for span in _elements(group_body, c, "dLbls", after):
        return span
    return None


def _chart_dlbls_xml(c: str, labels: dict) -> str:
    parts = [f"<{c}dLbls>"]
    if labels.get("number_format") is not None:
        parts.append(f'<{c}numFmt formatCode="{_attr_escape(str(labels["number_format"]))}" sourceLinked="0"/>')
    if labels.get("position") is not None:
        code = _LABEL_POSITION_CODES.get(str(labels["position"]), str(labels["position"]))
        parts.append(f'<{c}dLblPos val="{code}"/>')
    parts.append(
        f'<{c}showLegendKey val="0"/><{c}showVal val="1"/>'
        f'<{c}showCatName val="{int(bool(labels.get("show_category")))}"/>'
        f'<{c}showSerName val="{int(bool(labels.get("show_series_name")))}"/>'
        f'<{c}showPercent val="0"/><{c}showBubbleSize val="0"/></{c}dLbls>'
    )
    return "".join(parts)


def _parse_dlbls(body: str, c: str) -> dict:
    fmt = _element(body, c, "numFmt")
    number_format = _chart_attr_value(body[fmt[0] : fmt[1]], "formatCode") if fmt else None
    pos = _element(body, c, "dLblPos")
    code = _chart_attr_value(body[pos[0] : pos[1]], "val") if pos else None
    position = _LABEL_POSITIONS_BY_CODE.get(code, code) if code else None

    def flag(name: str) -> bool:
        found = _element(body, c, name)
        return bool(found) and _bool_value(body[found[0] : found[1]], "val")

    return {
        "number_format": number_format,
        "position": position,
        "show_category": flag("showCatName"),
        "show_series_name": flag("showSerName"),
    }


def get_chart_data_labels(xml: bytes) -> dict | None:
    """The chart-level data-label settings (primitives), or None without any."""
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    for start, end in _chart_groups(source, c):
        body = source[start:end]
        found = _chart_level_dlbls(body, c)
        if found is not None:
            return _parse_dlbls(body[found[0] : found[1]], c)
    return None


def set_chart_data_labels(xml: bytes, labels: dict | None) -> bytes:
    """Set (or with None, remove) the chart-level ``dLbls`` in every chart group."""
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    groups = _chart_groups(source, c)
    if not groups:
        raise ValueError("the chart has no plot area")
    fragment = _chart_dlbls_xml(c, labels) if labels is not None else None
    for start, end in reversed(groups):
        body = source[start:end]
        found = _chart_level_dlbls(body, c)
        if fragment is None:
            if found is not None:
                body = body[: found[0]] + body[found[1] :]
        elif found is not None:
            body = body[: found[0]] + fragment + body[found[1] :]
        else:
            series = _elements(body, c, "ser")
            if not series:
                raise ValueError("the chart has no series to label")
            at = series[-1][1]
            body = body[:at] + fragment + body[at:]
        source = source[:start] + body + source[end:]
    return source.encode("utf-8")


def _val_of(body: str, c: str, name: str) -> str | None:
    found = _element(body, c, name)
    return _chart_attr_value(body[found[0] : found[1]], "val") if found else None


def _parse_trendline(body: str, c: str, a: str) -> dict | None:
    found = _element(body, c, "trendline")
    if found is None:
        return None
    inner = body[found[0] : found[1]]
    name_match = re.search(rf"<{c}name>(.*?)</{c}name>", inner, re.S)
    # The trendline colour lives in its spPr; a trendlineLbl further down may
    # carry its own text colour, which is not the line's.
    shape = _element(inner, c, "spPr")
    color_match = re.search(rf"<{a}srgbClr\s+val=\"([^\"]*)\"", inner[shape[0] : shape[1]] if shape else "")
    code = _val_of(inner, c, "trendlineType") or "linear"
    order_raw, period_raw = _val_of(inner, c, "order"), _val_of(inner, c, "period")
    return {
        "type": _TRENDLINE_TYPES_BY_CODE.get(code, code),
        "order": int(order_raw) if order_raw else None,
        "period": int(period_raw) if period_raw else None,
        "forward": _float_or_none(_val_of(inner, c, "forward")),
        "backward": _float_or_none(_val_of(inner, c, "backward")),
        "display_equation": _val_of(inner, c, "dispEq") == "1",
        "display_r_squared": _val_of(inner, c, "dispRSqr") == "1",
        "name": unescape(name_match.group(1)) if name_match else None,
        "color": color_match.group(1) if color_match else None,
    }


def get_series_trendlines(xml: bytes) -> list[dict | None]:
    """One trendline setting (primitives) or None per series, in order."""
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    a = _drawing_prefix(source) or "a:"
    return [_parse_trendline(source[start:end], c, a) for start, end in _elements(source, c, "ser")]


def _chart_trendline_xml(c: str, a: str, trend: dict) -> str:
    parts = [f"<{c}trendline>"]
    if trend.get("name") is not None:
        parts.append(f"<{c}name>{escape(str(trend['name']))}</{c}name>")
    if trend.get("color") is not None:
        parts.append(
            f'<{c}spPr><{a}ln w="19050"><{a}solidFill><{a}srgbClr val="{trend["color"]}"/>'
            f'</{a}solidFill><{a}prstDash val="solid"/></{a}ln></{c}spPr>'
        )
    code = _TRENDLINE_TYPE_CODES.get(str(trend.get("type", "linear")), str(trend.get("type", "linear")))
    parts.append(f'<{c}trendlineType val="{code}"/>')
    if trend.get("order") is not None:
        parts.append(f'<{c}order val="{int(trend["order"])}"/>')
    if trend.get("period") is not None:
        parts.append(f'<{c}period val="{int(trend["period"])}"/>')
    if trend.get("forward") is not None:
        parts.append(f'<{c}forward val="{_axis_number_text(trend["forward"])}"/>')
    if trend.get("backward") is not None:
        parts.append(f'<{c}backward val="{_axis_number_text(trend["backward"])}"/>')
    parts.append(
        f'<{c}dispRSqr val="{int(bool(trend.get("display_r_squared")))}"/>'
        f'<{c}dispEq val="{int(bool(trend.get("display_equation")))}"/></{c}trendline>'
    )
    return "".join(parts)


def set_series_trendline(xml: bytes, index: int, trend: dict | None) -> bytes:
    """Set (or with None, remove) the trendline of series ``index``."""
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    a = _drawing_prefix(source) or "a:"
    start, end = _series_span(source, c, index)
    body = source[start:end]
    found = _element(body, c, "trendline")
    if trend is None:
        if found is not None:
            body = body[: found[0]] + body[found[1] :]
        return (source[:start] + body + source[end:]).encode("utf-8")
    fragment = _chart_trendline_xml(c, a, trend)
    if found is not None:
        body = body[: found[0]] + fragment + body[found[1] :]
    else:
        anchor = re.search(
            rf"<{c}(?:errBars|cat|val|xVal|yVal|bubbleSize|invertIfNegative|pictureOptions|explosion|smooth)(?=[\s>/])",
            body,
        )
        if anchor is not None:
            at = anchor.start()
        elif body.rstrip().endswith("/>"):
            raise ValueError("the series element cannot hold a trendline")
        else:
            at = body.rindex(f"</{c}ser")
        body = body[:at] + fragment + body[at:]
    return (source[:start] + body + source[end:]).encode("utf-8")


_AXIS_OPTION_FIELDS = frozenset({"minimum", "maximum", "major_unit", "number_format", "gridlines", "reverse", "visible"})


def _axis_tag(source: str, c: str, index: int) -> tuple[tuple[int, int], str] | None:
    span = _axis_span(source, c, index)
    if span is None:
        return None
    opening = re.compile(rf"<{c}({'|'.join(_AXES)})\b").match(source, span[0])
    return span, (opening.group(1) if opening else "")


def get_axis_options(xml: bytes, index: int) -> dict | None:
    """The editable options of the ``index``-th axis, or None without such an axis."""
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    found = _axis_tag(source, c, index)
    if found is None:
        return None
    (start, end), kind = found
    body = source[start:end]
    scaling = _element(body, c, "scaling")
    scaling_body = body[scaling[0] : scaling[1]] if scaling else ""
    fmt = _element(body, c, "numFmt")
    return {
        "kind": kind,
        "minimum": _float_or_none(_val_of(scaling_body, c, "min")),
        "maximum": _float_or_none(_val_of(scaling_body, c, "max")),
        "major_unit": _float_or_none(_val_of(body, c, "majorUnit")),
        "number_format": _chart_attr_value(body[fmt[0] : fmt[1]], "formatCode") if fmt else None,
        "gridlines": _element(body, c, "majorGridlines") is not None,
        "reverse": _val_of(scaling_body, c, "orientation") == "maxMin",
        "visible": _val_of(body, c, "delete") != "1",
    }


def _insert_in_order(body: str, c: str, following: tuple[str, ...], fragment: str, fallback_at: int) -> str:
    anchor = re.search(rf"<{c}(?:{'|'.join(following)})(?=[\s>/])", body) if following else None
    at = anchor.start() if anchor else fallback_at
    return body[:at] + fragment + body[at:]


def _ensure_scaling(body: str, c: str) -> tuple[str, tuple[int, int]]:
    scaling = _element(body, c, "scaling")
    if scaling is not None:
        return body, scaling
    ax_id = _element(body, c, "axId")
    at = ax_id[1] if ax_id else body.index(">") + 1
    fragment = f'<{c}scaling><{c}orientation val="minMax"/></{c}scaling>'
    return body[:at] + fragment + body[at:], (at, at + len(fragment))


def _set_scaling_child(body: str, c: str, child: str, fragment: str | None) -> str:
    body, scaling = _ensure_scaling(body, c)
    inner = body[scaling[0] : scaling[1]]
    existing = _element(inner, c, child)
    if fragment is None:
        if existing is None:
            return body
        inner = inner[: existing[0]] + inner[existing[1] :]
    elif existing is not None:
        inner = inner[: existing[0]] + fragment + inner[existing[1] :]
    else:
        order = ("orientation", "max", "min")
        following = order[order.index(child) + 1 :] if child in order else ()
        inner = _insert_in_order(inner, c, following, fragment, inner.rindex(f"</{c}scaling"))
    return body[: scaling[0]] + inner + body[scaling[1] :]


def _set_simple_axis_element(body: str, c: str, kind: str, name: str, fragment: str | None, following: tuple[str, ...]) -> str:
    """Replace, insert (before ``following``) or remove one empty axis element."""
    existing = _element(body, c, name)
    if fragment is None:
        return body[: existing[0]] + body[existing[1] :] if existing else body
    if existing is not None:
        return body[: existing[0]] + fragment + body[existing[1] :]
    return _insert_in_order(body, c, following, fragment, body.rindex(f"</{c}{kind}"))


def set_axis_option(xml: bytes, index: int, field: str, value) -> bytes:
    """Set one axis option: minimum, maximum, major_unit, number_format, gridlines, reverse or visible."""
    if field not in _AXIS_OPTION_FIELDS:
        raise ValueError(f"unknown axis option {field!r}")
    source = xml.decode("utf-8")
    c = _chart_prefix(source)
    found = _axis_tag(source, c, index)
    if found is None:
        raise ValueError("the chart has no such axis")
    (start, end), kind = found
    body = source[start:end]
    if body.rstrip().endswith("/>"):
        raise ValueError("the axis element cannot be edited")
    if field == "minimum":
        body = _set_scaling_child(body, c, "min", None if value is None else f'<{c}min val="{_axis_number_text(value)}"/>')
    elif field == "maximum":
        body = _set_scaling_child(body, c, "max", None if value is None else f'<{c}max val="{_axis_number_text(value)}"/>')
    elif field == "reverse":
        orientation = "maxMin" if value else "minMax"
        body = _set_scaling_child(body, c, "orientation", f'<{c}orientation val="{orientation}"/>')
    elif field == "major_unit":
        if kind == "catAx":
            raise ValueError("a category axis has no major unit")
        fragment = None if value is None else f'<{c}majorUnit val="{_axis_number_text(value)}"/>'
        body = _set_simple_axis_element(body, c, kind, "majorUnit", fragment, ("minorUnit", "dispUnits", "extLst"))
    elif field == "number_format":
        fragment = (
            None
            if value is None
            else f'<{c}numFmt formatCode="{_attr_escape(str(value))}" sourceLinked="0"/>'
        )
        body = _set_simple_axis_element(
            body,
            c,
            kind,
            "numFmt",
            fragment,
            (
                "majorTickMark",
                "minorTickMark",
                "tickLblPos",
                "spPr",
                "txPr",
                "crossAx",
                "crosses",
                "crossBetween",
                "extLst",
            ),
        )
    elif field == "gridlines":
        existing = _element(body, c, "majorGridlines")
        if not value:
            if existing is not None:
                body = body[: existing[0]] + body[existing[1] :]
        elif existing is None:
            fragment = f"<{c}majorGridlines/>"
            ax_pos = _element(body, c, "axPos")
            delete = _element(body, c, "delete")
            scaling = _element(body, c, "scaling")
            ax_id = _element(body, c, "axId")
            at = next(
                (span[1] for span in (ax_pos, delete, scaling, ax_id) if span is not None),
                body.index(">") + 1,
            )
            body = body[:at] + fragment + body[at:]
    elif field == "visible":
        fragment = f'<{c}delete val="{0 if value else 1}"/>'
        existing = _element(body, c, "delete")
        if existing is not None:
            body = body[: existing[0]] + fragment + body[existing[1] :]
        else:
            scaling = _element(body, c, "scaling")
            ax_id = _element(body, c, "axId")
            at = scaling[1] if scaling else ax_id[1] if ax_id else body.index(">") + 1
            body = body[:at] + fragment + body[at:]
    return (source[:start] + body + source[end:]).encode("utf-8")
