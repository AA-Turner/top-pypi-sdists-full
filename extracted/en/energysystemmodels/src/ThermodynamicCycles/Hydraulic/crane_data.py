"""Crane TP-410 friction data: turbulent friction factor f_T and absolute roughness.

Story 80-10 (Epic 80). This module only *reads* tabulated values; it computes nothing
and it invents nothing.

Two tables, two distinct sources
--------------------------------
``f_T`` -- fully turbulent Darcy friction factor, by nominal pipe size.
    Crane Co., *Flow of Fluids Through Valves, Fittings and Pipe -- Technical Paper
    No. 410*, ed. 2009, p. A-27, table "Pipe Friction Data for Schedule 40 Clean
    Commercial Steel Pipe with Flow in Zone of Complete Turbulence".

    ``f_T`` is the friction factor used by the Crane form ``K = f_T * (L/D)``. It is
    **independent of Reynolds number** -- it is not the Colebrook ``f`` of the
    transition regime.

    .. warning::
       The table is **piecewise constant, never interpolable**. Four entries cover a
       *range* of sizes (5-6", 10-14", 16-22", 24-36") and sizes falling between two
       ranges (7", 9", 15", 23"...) are simply **not tabulated**. Interpolating
       linearly between 6" and 8" yields a plausible, silent, wrong number.

``epsilon`` -- absolute roughness, by material.
    D. C. Rennels, *Pipe Flow: A Practical and Comprehensive Guide*, 2nd ed., Wiley,
    2022, ch. 8, p. 94, Table 8.1.

    Crane TP-410 does **not** tabulate roughness: its page A-24 is a log-log nomogram.
    A graphical reading cannot carry a citable value, hence the second source. The two
    agree exactly where they overlap: commercial steel is 0.0018 in in both
    (Crane ch. 1 p. 1-9; Rennels Table 8.1 = 0.046 mm).

Values the source does not settle are not settled here either
-------------------------------------------------------------
* ``consistency='range'`` -- the source gives an interval, not a value. Callers must
  ask for a bound explicitly (``bound='min'`` or ``'max'``); no midpoint is invented.
* ``consistency='mismatch'`` -- the source contradicts itself between its own columns.
  ``cast_iron_centrifugally_spun`` prints 0.03 mm where 0.00012 in is 0.003048 mm, a
  factor of ten. The row is transcribed as printed and made **unusable** rather than
  doubtful.
* ``divergence`` -- two held sources disagree. ``cast_iron_asphalted`` is 0.012 mm in
  Rennels and about 0.114 mm in Crane (ch. 1, p. 1-9), a factor of 9.4. Both are
  carried; neither is averaged.

Compatible with Python 3.7. No third-party dependency, no interpolation, no scipy.
"""

import copy
import json
import os

_DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crane_data.json")

_DATA = None


def _load():
    """Load and cache the JSON table shipped alongside this module."""
    global _DATA
    if _DATA is None:
        with open(_DATA_FILE, "r", encoding="utf-8") as handle:
            _DATA = json.load(handle)
    return _DATA


def friction_factor_turbulent(nps_inch):
    """Return f_T for a nominal pipe size, in inches.

    Crane TP-410, ed. 2009, p. A-27 -- Schedule 40, clean commercial steel, zone of
    complete turbulence.

    The lookup is a **range match**, not an interpolation: 5" and 6" both return
    0.015 because the source publishes one value for the pair.

    Parameters
    ----------
    nps_inch : float
        Nominal pipe size in inches (a designation, not a length: a 2" Sch 40 pipe
        has a 2.067" bore).

    Returns
    -------
    float
        Fully turbulent Darcy friction factor.

    Raises
    ------
    ValueError
        If the size falls between two tabulated ranges or outside the table. The
        message names the bracketing entries -- the table is never extrapolated and
        never silently clamped.
    """
    if nps_inch is None:
        raise ValueError("nps_inch is required (Crane TP-410 p. A-27 is indexed by nominal size)")
    try:
        size = float(nps_inch)
    except (TypeError, ValueError):
        raise ValueError("nps_inch must be a number, got %r" % (nps_inch,))
    if size != size:  # NaN: NaN comparisons are all False, so guard explicitly
        raise ValueError("nps_inch is NaN")

    ranges = _load()["friction_factor_turbulent"]["nps_ranges"]
    for entry in ranges:
        if entry["nps_min"] <= size <= entry["nps_max"]:
            return entry["f_T"]

    labels = ", ".join(entry["label"] for entry in ranges)
    raise ValueError(
        "nominal size %g\" is not tabulated in Crane TP-410 p. A-27 "
        "(the table is piecewise constant and has gaps between ranges). "
        "Tabulated entries: %s" % (size, labels)
    )


def friction_factor_table():
    """Return the f_T table as a tuple of (label, nps_min, nps_max, f_T) tuples."""
    return tuple(
        (entry["label"], entry["nps_min"], entry["nps_max"], entry["f_T"])
        for entry in _load()["friction_factor_turbulent"]["nps_ranges"]
    )


def list_materials():
    """Return the sorted material keys of the roughness table."""
    return tuple(sorted(_load()["absolute_roughness"]["materials"]))


def material_info(material):
    """Return the raw record for a material, including source flags.

    Useful to inspect ``consistency``, ``divergence`` or the range bounds without
    triggering the errors raised by :func:`absolute_roughness`.
    """
    materials = _load()["absolute_roughness"]["materials"]
    if material not in materials:
        raise ValueError(
            "unknown material %r. Known materials: %s"
            % (material, ", ".join(sorted(materials)))
        )
    # Copie PROFONDE : un dict() superficiel partagerait le sous-dictionnaire
    # 'divergence' avec le cache du module, qu'un appelant pourrait alors muter.
    return copy.deepcopy(materials[material])


def absolute_roughness(material, bound=None):
    """Return absolute roughness in metres, from Rennels 2022 Table 8.1 (p. 94).

    Parameters
    ----------
    material : str
        Key from :func:`list_materials`.
    bound : str, optional
        ``'min'`` or ``'max'``, required for materials the source gives as an
        interval. Rejected for materials that have a single value -- asking for a
        bound where the source has none would hide a misunderstanding.

    Returns
    -------
    float
        Absolute roughness in metres.

    Raises
    ------
    ValueError
        If the material is unknown; if the source gives a range and no bound was
        chosen; if the source contradicts itself on that row (``mismatch``); or if a
        bound was supplied for a single-valued material.
    """
    record = material_info(material)
    consistency = record.get("consistency")

    if consistency == "mismatch":
        raise ValueError(
            "roughness of %r is not usable: %s" % (material, record.get("note", ""))
        )

    if consistency == "range":
        if bound not in ("min", "max"):
            raise ValueError(
                "Rennels Table 8.1 gives %r as a range (%s in = %g..%g m). "
                "Choose a bound explicitly: absolute_roughness(%r, bound='min') or "
                "bound='max'. No midpoint is invented."
                % (material, record.get("eps_in"), record["eps_m_min"],
                   record["eps_m_max"], material)
            )
        return record["eps_m_min"] if bound == "min" else record["eps_m_max"]

    if bound is not None:
        raise ValueError(
            "%r has a single tabulated value; bound=%r is meaningless here"
            % (material, bound)
        )
    return record["eps_m"]


def roughness_source():
    """Return the citation block of the roughness table."""
    return dict(_load()["absolute_roughness"]["source"])


def friction_factor_source():
    """Return the citation block of the f_T table."""
    return dict(_load()["friction_factor_turbulent"]["source"])
