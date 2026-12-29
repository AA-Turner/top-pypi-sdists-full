"""Tests for Part.from_geometry_multi_face (Step 2).

Verifies that:

* Single-pocket geometry produces a single default face ``""``.
* Two disconnected outer contours produce two faces; the largest is
  ``""`` and the second is ``"1"`` (sorted by area descending).
* Island (inner) contours are attached to the outer they are directly
  nested in, and do not leak into other faces. This includes concave
  islands whose centroid lies outside their outer.
* Empty geometry yields a single empty default face ``""`` (no panic),
  matching the single-face ``Part(...)`` constructor.
* Open contours are preserved on the default face.
* Contours classified closed but too small to form a polygon (tiny
  dashes on scaled-down workpieces) are preserved, not dropped.
* ``face_ids`` exposes every face id.
"""

from raygeo.geo import Geometry
from raygeo.geo.shape.polygon import (
    get_polygon_centroid,
    is_point_inside_polygon,
)
from raygeo.ops.assembly.contour import contour
from raygeo.ops.part import Part


def _rect(x: float, y: float, w: float, h: float) -> Geometry:
    """A closed rectangular contour."""
    g = Geometry()
    g.move_to(x, y)
    g.line_to(x + w, y)
    g.line_to(x + w, y + h)
    g.line_to(x, y + h)
    g.line_to(x, y)
    return g


def _two_disjoint_outers_geo() -> Geometry:
    """Two separate rectangles: a large one and a smaller one."""
    g = Geometry()
    large = _rect(0, 0, 10, 10)
    small = _rect(20, 20, 4, 4)
    g.extend(large)
    g.extend(small)
    return g


def _two_outers_with_island_geo() -> Geometry:
    """A large outer with an island, plus a separate smaller outer."""
    g = Geometry()
    large = _rect(0, 0, 10, 10)
    island = _rect(2, 2, 2, 2)  # fully inside the large outer
    small = _rect(30, 30, 3, 3)  # disjoint
    g.extend(large)
    g.extend(island)
    g.extend(small)
    return g


# ── Single-pocket → single face ──────────────────────────────────


def test_single_outer_produces_single_default_face():
    p = Part.from_geometry_multi_face(_rect(0, 0, 5, 5), size_mm=(5.0, 5.0))
    assert p.face_ids == [""]


def test_single_outer_face_has_boundary():
    p = Part.from_geometry_multi_face(_rect(0, 0, 5, 5), size_mm=(5.0, 5.0))
    f = p.face("")
    assert f is not None
    assert len(f.stock_region.boundary) >= 3
    assert f.stock_region.islands == []


# ── Multi-pocket → multiple faces ───────────────────────────────


def test_two_disjoint_outers_produce_two_faces():
    p = Part.from_geometry_multi_face(
        _two_disjoint_outers_geo(), size_mm=(30.0, 30.0)
    )
    assert set(p.face_ids) == {"", "1"}


def test_largest_outer_becomes_default_face():
    p = Part.from_geometry_multi_face(
        _two_disjoint_outers_geo(), size_mm=(30.0, 30.0)
    )
    default = p.face("")
    second = p.face("1")
    assert default is not None and second is not None
    # The 10x10 outer (area 100) is larger than the 4x4 outer (area 16).
    # The largest pocket becomes the default face, so it must be the one
    # spanning 0..10; the smaller 20..24 pocket is face "1".
    default_pts = default.stock_region.boundary
    second_pts = second.stock_region.boundary
    assert any(x == 0.0 and y == 0.0 for x, y in default_pts)
    assert any(x == 10.0 for x, y in default_pts)
    assert any(x == 20.0 and y == 20.0 for x, y in second_pts)
    assert any(x == 24.0 for x, y in second_pts)


def test_each_face_has_its_own_boundary():
    p = Part.from_geometry_multi_face(
        _two_disjoint_outers_geo(), size_mm=(30.0, 30.0)
    )
    f0 = p.face("")
    f1 = p.face("1")
    assert f0 is not None and f1 is not None
    # Both faces have a real boundary; the default face's is bigger.
    assert len(f0.stock_region.boundary) >= 3
    assert len(f1.stock_region.boundary) >= 3


# ── Island association by nesting ────────────────────────────────


def test_island_attaches_to_containing_outer():
    p = Part.from_geometry_multi_face(
        _two_outers_with_island_geo(), size_mm=(40.0, 40.0)
    )
    # Still exactly two faces (the island is an inner contour, not a face).
    assert set(p.face_ids) == {"", "1"}

    default = p.face("")
    second = p.face("1")
    assert default is not None and second is not None
    # The island is inside the large outer → it belongs to the default face.
    assert len(default.stock_region.islands) == 1
    # ... and the separate smaller face has no islands.
    assert second.stock_region.islands == []


def test_island_boundary_is_nonempty():
    p = Part.from_geometry_multi_face(
        _two_outers_with_island_geo(), size_mm=(40.0, 40.0)
    )
    default = p.face("")
    assert default is not None
    (island,) = default.stock_region.islands
    assert len(island) >= 3


# ── Concave islands ──────────────────────────────────────────────


def _l_shape_with_hole_geo(
    origin: tuple[float, float] = (0.0, 0.0),
    leg: float = 40.0,
    width: float = 8.0,
    inset: float = 2.0,
    hole_width: float = 4.0,
) -> Geometry:
    """An L-shaped outer with a concave L-shaped hole.

    The hole runs through both arms of the outer, so its centroid
    lies outside the outer contour.
    """
    ox, oy = origin
    outer = [
        (0, 0),
        (leg, 0),
        (leg, width),
        (width, width),
        (width, leg),
        (0, leg),
    ]
    hole = [
        (inset, inset),
        (inset, leg - inset),
        (inset + hole_width, leg - inset),
        (inset + hole_width, inset + hole_width),
        (leg - inset, inset + hole_width),
        (leg - inset, inset),
    ]
    g = Geometry()
    for pts in (outer, hole):
        g.extend(Geometry.from_points([(ox + x, oy + y) for x, y in pts]))
    return g


def _bbox(polygon) -> tuple[float, float, float, float]:
    xs = [x for x, _ in polygon]
    ys = [y for _, y in polygon]
    return min(xs), min(ys), max(xs), max(ys)


def test_concave_hole_centroid_lies_outside_its_outer():
    """Guard for the tests below: the hole's centroid really is outside
    of the outer contour, which is what defeated the centroid test."""
    outer, hole = _l_shape_with_hole_geo().split_into_contours()
    (outer_poly,) = outer.to_polygons()
    (hole_poly,) = hole.to_polygons()
    centroid = get_polygon_centroid(hole_poly)
    assert not is_point_inside_polygon(centroid, outer_poly)


def test_concave_island_is_attached_to_its_outer():
    """Regression (rayforge#1065): a concave island whose centroid
    lies outside of its outer matched no face and was silently
    dropped."""
    p = Part.from_geometry_multi_face(
        _l_shape_with_hole_geo(), size_mm=(40.0, 40.0)
    )
    assert p.face_ids == [""]
    default = p.face("")
    assert default is not None
    (island,) = default.stock_region.islands
    assert _bbox(island) == (2.0, 2.0, 38.0, 38.0)


def test_concave_island_is_part_of_the_face_geometry():
    """Assemblers such as contour trace the face geometry, so the
    island must be in there too."""
    p = Part.from_geometry_multi_face(
        _l_shape_with_hole_geo(), size_mm=(40.0, 40.0)
    )
    default = p.face("")
    assert default is not None
    assert default.geometry is not None
    outer, island = default.geometry.split_into_contours()
    assert _bbox(outer.to_polygons()[0]) == (0.0, 0.0, 40.0, 40.0)
    assert _bbox(island.to_polygons()[0]) == (2.0, 2.0, 38.0, 38.0)


def test_concave_island_is_contoured():
    """The contour assembler must produce the inner contour for a
    concave hole, like it does for a single-face Part."""
    g = _l_shape_with_hole_geo()
    contours = []
    for part in (
        Part(geometry=g.copy(), size_mm=(40.0, 40.0)),
        Part.from_geometry_multi_face(g.copy(), size_mm=(40.0, 40.0)),
    ):
        polygons = contour(part).ops.to_geometry().to_polygons()
        contours.append(sorted(_bbox(polygon) for polygon in polygons))
    assert contours[0] == [
        (0.0, 0.0, 40.0, 40.0),
        (2.0, 2.0, 38.0, 38.0),
    ]
    assert contours[1] == contours[0]


def test_concave_island_attaches_to_its_own_pocket():
    """A concave island belongs to the pocket it is nested in, not to
    the larger default face."""
    g = Geometry()
    g.extend(_rect(0, 0, 10, 10))  # area 100 -> default face
    g.extend(
        _l_shape_with_hole_geo(
            origin=(20.0, 0.0),
            leg=4.0,
            width=1.0,
            inset=0.25,
            hole_width=0.5,
        )  # area 7 -> face "1"
    )
    p = Part.from_geometry_multi_face(g, size_mm=(30.0, 10.0))
    assert set(p.face_ids) == {"", "1"}
    default = p.face("")
    second = p.face("1")
    assert default is not None and second is not None
    assert default.stock_region.islands == []
    (island,) = second.stock_region.islands
    assert _bbox(island) == (20.25, 0.25, 23.75, 3.75)


def test_island_inside_a_hole_keeps_its_own_island():
    """A solid nested inside a hole becomes a face of its own; a hole
    inside that solid is an island of that face, not of the outer
    one that merely surrounds it."""
    g = Geometry()
    for lo, hi in ((0, 10), (1, 9), (2, 8), (3, 7)):
        g.extend(_rect(lo, lo, hi - lo, hi - lo))
    p = Part.from_geometry_multi_face(g, size_mm=(10.0, 10.0))
    assert set(p.face_ids) == {"", "1"}
    default = p.face("")
    inner = p.face("1")
    assert default is not None and inner is not None
    (outer_island,) = default.stock_region.islands
    assert _bbox(outer_island) == (1.0, 1.0, 9.0, 9.0)
    (inner_island,) = inner.stock_region.islands
    assert _bbox(inner_island) == (3.0, 3.0, 7.0, 7.0)


# ── Empty geometry → single empty face ──────────────────────────


def test_empty_geometry_yields_single_default_face():
    p = Part.from_geometry_multi_face(Geometry(), size_mm=(1.0, 1.0))
    assert p.face_ids == [""]
    f = p.face("")
    assert f is not None
    assert f.stock_region.islands == []


# ── Open contours are preserved ──────────────────────────────────


def _outer_with_line_geo() -> Geometry:
    """A closed rectangle plus an open line running beside it."""
    g = Geometry()
    g.extend(_rect(0, 0, 10, 10))
    g.move_to(15, 0)
    g.line_to(15, 10)
    return g


def test_open_contours_are_kept_on_default_face():
    p = Part.from_geometry_multi_face(
        _outer_with_line_geo(), size_mm=(20.0, 10.0)
    )
    assert p.face_ids == [""]
    f = p.face("")
    assert f is not None
    assert f.geometry is not None
    # The default face geometry carries the rectangle AND the open line.
    rect = f.geometry.rect()
    assert rect[2] >= 10.0  # spans both the rect and the line
    assert rect[0] <= 15.0  # reaches the line's x position
    # ... and the stock region stays the closed rectangle only.
    assert f.stock_region.islands == []


def test_open_contours_kept_when_pockets_split_into_faces():
    """Open cut lines must survive when multiple pockets produce
    several faces; they land on the default (largest) face."""
    g = Geometry()
    g.extend(_rect(0, 0, 10, 10))  # large pocket -> default face
    g.extend(_rect(20, 20, 4, 4))  # small pocket -> face "1"
    g.move_to(30, 0)  # open line, outside any pocket
    g.line_to(30, 4)
    p = Part.from_geometry_multi_face(g, size_mm=(40.0, 30.0))
    assert set(p.face_ids) == {"", "1"}
    default = p.face("")
    assert default is not None
    assert default.geometry is not None
    rect = default.geometry.rect()
    assert rect[0] <= 30.0 <= rect[2]
    assert rect[3] >= 4.0


# ── Degenerate closed contours are preserved ────────────────────


def _outer_with_tiny_dashes_geo() -> Geometry:
    """A closed rectangle plus dash strokes shorter than 0.1 mm.

    Each dash's endpoints are closer together than the closure
    tolerance (EPSILON_BOUNDARY), so they are classified as closed
    contours, yet they are cut strokes that must survive.
    """
    g = Geometry()
    g.extend(_rect(0, 0, 10, 10))
    x = 12.0
    for _ in range(5):
        g.move_to(x, 0.0)
        g.line_to(x + 0.05, 0.0)
        x += 1.0
    return g


def test_tiny_dashes_are_kept_on_default_face():
    """Regression: dash strokes shrunken below the closure tolerance
    used to be misclassified as closed contours and silently dropped
    when they failed polygon conversion, which made dotted lines lose
    their dots on scaled-down workpieces."""
    p = Part.from_geometry_multi_face(
        _outer_with_tiny_dashes_geo(), size_mm=(20.0, 10.0)
    )
    assert p.face_ids == [""]
    f = p.face("")
    assert f is not None
    assert f.geometry is not None
    rect = f.geometry.rect()
    assert rect[2] > 15.0
    n_lines = sum(
        1 for c in f.geometry.iter_commands() if type(c).__name__ == "Line"
    )
    assert n_lines == 5 + 4  # five dashes plus the rectangle


def test_tiny_dashes_do_not_become_islands():
    p = Part.from_geometry_multi_face(
        _outer_with_tiny_dashes_geo(), size_mm=(20.0, 10.0)
    )
    f = p.face("")
    assert f is not None
    assert f.stock_region.islands == []


def test_all_degenerate_geometry_is_preserved():
    """Geometry consisting only of sub-tolerance strokes (no valid
    pocket) must come back unchanged."""
    g = Geometry()
    x = 0.0
    for _ in range(3):
        g.move_to(x, 0.0)
        g.line_to(x + 0.05, 0.0)
        x += 1.0
    p = Part.from_geometry_multi_face(g, size_mm=(5.0, 1.0))
    assert p.face_ids == [""]
    f = p.face("")
    assert f is not None
    assert f.geometry is not None
    n_lines = sum(
        1 for c in f.geometry.iter_commands() if type(c).__name__ == "Line"
    )
    assert n_lines == 3


# ── face_ids getter ──────────────────────────────────────────────


def test_face_ids_returns_all_faces():
    p = Part.from_geometry_multi_face(
        _two_disjoint_outers_geo(), size_mm=(30.0, 30.0)
    )
    assert sorted(p.face_ids) == ["", "1"]


def test_face_ids_single_face_for_single_part():
    p = Part.from_geometry_multi_face(_rect(0, 0, 5, 5), size_mm=(5.0, 5.0))
    assert p.face_ids == [""]
