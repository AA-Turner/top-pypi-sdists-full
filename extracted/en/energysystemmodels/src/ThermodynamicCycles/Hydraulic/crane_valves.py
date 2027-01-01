"""Crane TP-410 resistance coefficients for valves: K = n * f_T.

Story 80-11 (Epic 80) -- audit and re-tracing of the July 2026 valve coefficients.

What Crane does
---------------
Crane expresses each valve family as an **integer multiple of the fully turbulent
friction factor** of its nominal size::

    K = n * f_T(NPS)

``f_T`` comes from :mod:`ThermodynamicCycles.Hydraulic.crane_data` (story 80-10),
table p. A-27, Schedule 40, clean commercial steel. ``n`` is read from the tables of
pages A-28 to A-30 of *Flow of Fluids Through Valves, Fittings and Pipe -- Technical
Paper No. 410*, Crane Co., ed. 2009.

All values below hold for **full bore and full opening** (``beta = 1``, ``theta = 0``).
For ``beta < 1`` Crane refers to Formulas 5, 6 and 7 of page A-27, which are **not**
implemented here.

How these values were read
--------------------------
The PDF held in the repository is an OCR'd scan whose text layer restores the *numbers*
but loses the *association between a drawing and its value* -- four "globe and angle"
variants print as a bare sequence ``340, 55, 150, 55``, and the butterfly matrix prints
as nine numbers with no recoverable reading order.

Every value below was therefore read from the **page rendered as an image** (3.2x to
4x), the same method story 80-10 used for the nominal-size labels of table A-27. The
drawing-to-value attribution is stated explicitly in ``ATTRIBUTION`` so that a later
reader does not have to redo it.

Why this is not a drop-in replacement for the existing coefficients
------------------------------------------------------------------
It is not a disagreement over a value, it is a **disagreement over a model**. Crane
yields a ``K`` that is independent of Reynolds and varies with nominal size through
``f_T``. The modules audited here yield a ``zeta`` that depends on Reynolds and varies
with diameter through ``(1 + 1/D_inches)`` -- a different form entirely. The two are
only comparable in the zone of complete turbulence.

Hence ``source='crane'`` is an **explicit opt-in** on each module. The default stays
``'legacy'``, bit-for-bit.

Compatible with Python 3.7. No third-party dependency.
"""

from ThermodynamicCycles.Hydraulic import crane_data

#: Drawing-to-value attribution, established by visual reading of the rendered pages.
ATTRIBUTION = {
    "gate": "p. A-28, GATE VALVES (wedge disc, double disc or plug type), beta=1, theta=0",
    "globe_z": "p. A-28, GLOBE AND ANGLE VALVES, 1st drawing: classic Z-body straight globe",
    "globe_y": "p. A-28, GLOBE AND ANGLE VALVES, 2nd drawing: Y-pattern, inclined stem",
    "ball": "p. A-29, BALL VALVES, beta=1, theta=0",
    "butterfly": "p. A-29, BUTTERFLY VALVES, 3x3 matrix (type x size range)",
    "swing_check": "p. A-28, SWING CHECK VALVES",
    "lift_check": "p. A-28, LIFT CHECK VALVES",
    "tilting_check": "p. A-28, TILTING DISC CHECK VALVES, table alpha = 5 deg / 15 deg "
                     "x size range (read on the page rendered at 2.5x, 28/09/2026)",
}

#: n such that K = n * f_T, for single-valued families.
#: Crane TP-410, ed. 2009, pp. A-28 and A-29 -- read from the rendered pages.
N_FACTORS = {
    "gate": 8,
    "globe_z": 340,
    "globe_y": 55,
    "ball": 3,
    "swing_check": 100,
    "lift_check": 600,
}

#: Butterfly valves: n depends on BOTH the disc type and the size range.
#: Crane TP-410, ed. 2009, p. A-29 -- the matrix as printed, row = size range.
BUTTERFLY_MATRIX = [
    {"nps_min": 2.0, "nps_max": 8.0, "centric": 45, "double_offset": 74, "triple_offset": 218},
    {"nps_min": 10.0, "nps_max": 14.0, "centric": 35, "double_offset": 52, "triple_offset": 96},
    {"nps_min": 16.0, "nps_max": 24.0, "centric": 25, "double_offset": 43, "triple_offset": 55},
]

#: Tilting disc check valves: n depends on the disc angle alpha AND the size range.
#: Crane TP-410, ed. 2009, p. A-28 -- table as printed (rows = size range, columns =
#: alpha = 5 deg, alpha = 15 deg). Read on the rendered page on 28/09/2026. Only these
#: two angles are published: any other angle is refused, never interpolated.
TILTING_CHECK_MATRIX = [
    {"nps_min": 2.0, "nps_max": 8.0, 5: 40, 15: 120},
    {"nps_min": 10.0, "nps_max": 14.0, 5: 30, 15: 90},
    {"nps_min": 16.0, "nps_max": 48.0, 5: 20, 15: 60},
]

SOURCE = ("Crane Co., Flow of Fluids Through Valves, Fittings and Pipe -- "
          "Technical Paper No. 410, ed. 2009, pp. A-27 to A-29")


def n_factor(family):
    """Return the integer multiplier n of K = n * f_T for a single-valued family."""
    if family not in N_FACTORS:
        raise ValueError(
            "unknown Crane valve family %r. Known families: %s"
            % (family, ", ".join(sorted(N_FACTORS)))
        )
    return N_FACTORS[family]


def butterfly_n_factor(disc_type, nps_inch):
    """Return n for a butterfly valve, from the 3x3 matrix of page A-29.

    Both the disc type and the size range matter: a triple-offset 4" is 218 f_T where a
    centric 20" is 25 f_T, a factor of nearly nine between the extremes of the matrix.

    Raises
    ------
    ValueError
        If the disc type is unknown, or the size falls outside 2"-24". The matrix is
        never extrapolated: Crane does not publish beyond 24".
    """
    if disc_type not in ("centric", "double_offset", "triple_offset"):
        raise ValueError(
            "unknown butterfly disc type %r; expected 'centric', 'double_offset' "
            "or 'triple_offset' (Crane TP-410 p. A-29)" % (disc_type,)
        )
    try:
        size = float(nps_inch)
    except (TypeError, ValueError):
        raise ValueError("nps_inch must be a number, got %r" % (nps_inch,))
    if size != size:
        raise ValueError("nps_inch is NaN")

    for row in BUTTERFLY_MATRIX:
        if row["nps_min"] <= size <= row["nps_max"]:
            return row[disc_type]
    raise ValueError(
        "butterfly size %g\" is outside the 2\"-24\" matrix of Crane TP-410 p. A-29; "
        "the matrix is not extrapolated" % (size,)
    )


def tilting_check_n_factor(alpha_deg, nps_inch):
    """Return n for a tilting disc check valve, from the table of page A-28.

    Raises
    ------
    ValueError
        If ``alpha_deg`` is neither 5 nor 15 degrees (to within 1e-6), or the size
        falls outside the 2"-48" ranges of the table. Nothing is interpolated.
    """
    try:
        angle = float(alpha_deg)
        size = float(nps_inch)
    except (TypeError, ValueError):
        raise ValueError("alpha_deg and nps_inch must be numbers, got %r, %r"
                         % (alpha_deg, nps_inch))
    column = None
    for published in (5, 15):
        if abs(angle - published) <= 1e-6:
            column = published
    if column is None:
        raise ValueError(
            "tilting disc angle %g deg is not published by Crane TP-410 p. A-28 "
            "(only 5 and 15 deg); the table is not interpolated" % (angle,))
    for row in TILTING_CHECK_MATRIX:
        if row["nps_min"] <= size <= row["nps_max"]:
            return row[column]
    raise ValueError(
        "tilting disc size %g\" is outside the ranges of Crane TP-410 p. A-28 "
        "(2-8\", 10-14\", 16-48\")" % (size,))


def tilting_check_zeta(alpha_deg, nps_inch):
    """Return K = n * f_T for a tilting disc check valve."""
    return (tilting_check_n_factor(alpha_deg, nps_inch)
            * crane_data.friction_factor_turbulent(nps_inch))


def zeta(family, nps_inch):
    """Return K = n * f_T for a single-valued family, at the given nominal size."""
    return n_factor(family) * crane_data.friction_factor_turbulent(nps_inch)


def butterfly_zeta(disc_type, nps_inch):
    """Return K = n * f_T for a butterfly valve."""
    return (butterfly_n_factor(disc_type, nps_inch)
            * crane_data.friction_factor_turbulent(nps_inch))


def citation(family):
    """Return a one-line citation for a family, for docstrings and reports."""
    return "%s -- %s" % (SOURCE, ATTRIBUTION.get(family, "see pp. A-28 to A-30"))
