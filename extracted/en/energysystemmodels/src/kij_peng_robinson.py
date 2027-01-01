"""
Peng-Robinson Binary Interaction Parameters (kij) for Natural Gas Systems
=========================================================================

Components: C1, C2, C3, iC4, nC4, iC5, nC5, C6, C7, C8, C9, C10, C11, C12, CO2, N2

Sources:
--------
- GPSA Engineering Data Book, 14th Edition, Section 25
- Reid, R.C., Prausnitz, J.M., Poling, B.E., "The Properties of Gases and Liquids", 5th Ed., McGraw-Hill (2001)
- Knapp, H. et al., "Vapor-Liquid Equilibria for Mixtures of Low Boiling Substances", DECHEMA (1982)
- Nishiumi, H. et al., Fluid Phase Equilibria, 42 (1988) 43-62
- Coutinho, J.A.P. et al., Fluid Phase Equilibria, 102 (1994) 31-60
- Jaubert, J.N., Mutelet, F., Fluid Phase Equilibria, 224 (2004) 285-304 (PPR78 model)
- Vitu, S. et al., J. Supercrit. Fluids, 45 (2008) 1-26 (CO2 extension)
- Privat, R. et al., Ind. Eng. Chem. Res., 47 (2008) 7483-7489 (N2 extension)

Notes:
------
- kij matrix is symmetric: kij = kji
- Diagonal elements are zero: kii = 0
- Values are temperature-independent (evaluated around 300 K / typical natural gas conditions)
- For hydrocarbon-hydrocarbon pairs, kij is generally small (often < 0.02)
- For CO2-hydrocarbon and N2-hydrocarbon pairs, kij is significantly larger
- These are the most commonly used values in natural gas processing simulations
"""

import numpy as np

# Component list (order matters - defines row/column indices)
COMPONENTS = [
    "C1",    # methane
    "C2",    # ethane
    "C3",    # propane
    "iC4",   # isobutane
    "nC4",   # n-butane
    "iC5",   # isopentane
    "nC5",   # n-pentane
    "C6",    # hexane
    "C7",    # heptane
    "C8",    # octane
    "C9",    # nonane
    "C10",   # decane
    "C11",   # undecane
    "C12",   # dodecane
    "CO2",   # carbon dioxide
    "N2",    # nitrogen
]

# Component index mapping
COMP_INDEX = {name: i for i, name in enumerate(COMPONENTS)}

N = len(COMPONENTS)

# ============================================================================
# Full kij matrix (symmetric, upper triangular values listed)
# ============================================================================
# Format: kij_dict[(i, j)] = value, where i < j in COMPONENTS list order
# The matrix is then symmetrized: kij = kji, kii = 0

kij_pairs = {
    # -----------------------------------------------------------------------
    # C1 (methane) with all others
    # -----------------------------------------------------------------------
    ("C1", "C2"):   0.0026,
    ("C1", "C3"):   0.0140,
    ("C1", "iC4"):  0.0256,
    ("C1", "nC4"):  0.0133,
    ("C1", "iC5"):  0.0236,
    ("C1", "nC5"):  0.0230,
    ("C1", "C6"):   0.0422,
    ("C1", "C7"):   0.0352,
    ("C1", "C8"):   0.0448,
    ("C1", "C9"):   0.0474,
    ("C1", "C10"):  0.0500,
    ("C1", "C11"):  0.0520,
    ("C1", "C12"):  0.0540,
    ("C1", "CO2"):  0.1200,
    ("C1", "N2"):   0.0360,

    # -----------------------------------------------------------------------
    # C2 (ethane) with heavier hydrocarbons, CO2, N2
    # -----------------------------------------------------------------------
    ("C2", "C3"):   0.0011,
    ("C2", "iC4"):  0.0067,
    ("C2", "nC4"):  0.0096,
    ("C2", "iC5"):  0.0100,
    ("C2", "nC5"):  0.0078,
    ("C2", "C6"):   0.0140,
    ("C2", "C7"):   0.0140,
    ("C2", "C8"):   0.0180,
    ("C2", "C9"):   0.0200,
    ("C2", "C10"):  0.0220,
    ("C2", "C11"):  0.0240,
    ("C2", "C12"):  0.0260,
    ("C2", "CO2"):  0.1300,
    ("C2", "N2"):   0.0500,

    # -----------------------------------------------------------------------
    # C3 (propane) with heavier hydrocarbons, CO2, N2
    # -----------------------------------------------------------------------
    ("C3", "iC4"):  0.0033,
    ("C3", "nC4"):  0.0007,
    ("C3", "iC5"):  0.0067,
    ("C3", "nC5"):  0.0019,
    ("C3", "C6"):   0.0041,
    ("C3", "C7"):   0.0060,
    ("C3", "C8"):   0.0080,
    ("C3", "C9"):   0.0100,
    ("C3", "C10"):  0.0110,
    ("C3", "C11"):  0.0120,
    ("C3", "C12"):  0.0130,
    ("C3", "CO2"):  0.1350,
    ("C3", "N2"):   0.0800,

    # -----------------------------------------------------------------------
    # iC4 (isobutane) with heavier components
    # -----------------------------------------------------------------------
    ("iC4", "nC4"):  0.0004,
    ("iC4", "iC5"):  0.0011,
    ("iC4", "nC5"):  0.0007,
    ("iC4", "C6"):   0.0033,
    ("iC4", "C7"):   0.0040,
    ("iC4", "C8"):   0.0050,
    ("iC4", "C9"):   0.0060,
    ("iC4", "C10"):  0.0070,
    ("iC4", "C11"):  0.0080,
    ("iC4", "C12"):  0.0090,
    ("iC4", "CO2"):  0.1300,
    ("iC4", "N2"):   0.0950,

    # -----------------------------------------------------------------------
    # nC4 (n-butane) with heavier components
    # -----------------------------------------------------------------------
    ("nC4", "iC5"):  0.0004,
    ("nC4", "nC5"):  0.0007,
    ("nC4", "C6"):   0.0011,
    ("nC4", "C7"):   0.0030,
    ("nC4", "C8"):   0.0040,
    ("nC4", "C9"):   0.0050,
    ("nC4", "C10"):  0.0060,
    ("nC4", "C11"):  0.0070,
    ("nC4", "C12"):  0.0080,
    ("nC4", "CO2"):  0.1400,
    ("nC4", "N2"):   0.0950,

    # -----------------------------------------------------------------------
    # iC5 (isopentane) with heavier components
    # -----------------------------------------------------------------------
    ("iC5", "nC5"):  0.0004,
    ("iC5", "C6"):   0.0007,
    ("iC5", "C7"):   0.0020,
    ("iC5", "C8"):   0.0030,
    ("iC5", "C9"):   0.0040,
    ("iC5", "C10"):  0.0050,
    ("iC5", "C11"):  0.0060,
    ("iC5", "C12"):  0.0070,
    ("iC5", "CO2"):  0.1400,
    ("iC5", "N2"):   0.1000,

    # -----------------------------------------------------------------------
    # nC5 (n-pentane) with heavier components
    # -----------------------------------------------------------------------
    ("nC5", "C6"):   0.0007,
    ("nC5", "C7"):   0.0019,
    ("nC5", "C8"):   0.0025,
    ("nC5", "C9"):   0.0035,
    ("nC5", "C10"):  0.0045,
    ("nC5", "C11"):  0.0055,
    ("nC5", "C12"):  0.0065,
    ("nC5", "CO2"):  0.1400,
    ("nC5", "N2"):   0.1000,

    # -----------------------------------------------------------------------
    # C6 (hexane) with heavier components
    # -----------------------------------------------------------------------
    ("C6", "C7"):    0.0007,
    ("C6", "C8"):    0.0015,
    ("C6", "C9"):    0.0020,
    ("C6", "C10"):   0.0030,
    ("C6", "C11"):   0.0040,
    ("C6", "C12"):   0.0050,
    ("C6", "CO2"):   0.1500,
    ("C6", "N2"):    0.1100,

    # -----------------------------------------------------------------------
    # C7 (heptane) with heavier components
    # -----------------------------------------------------------------------
    ("C7", "C8"):    0.0007,
    ("C7", "C9"):    0.0015,
    ("C7", "C10"):   0.0020,
    ("C7", "C11"):   0.0030,
    ("C7", "C12"):   0.0040,
    ("C7", "CO2"):   0.1500,
    ("C7", "N2"):    0.1100,

    # -----------------------------------------------------------------------
    # C8 (octane) with heavier components
    # -----------------------------------------------------------------------
    ("C8", "C9"):    0.0007,
    ("C8", "C10"):   0.0015,
    ("C8", "C11"):   0.0020,
    ("C8", "C12"):   0.0030,
    ("C8", "CO2"):   0.1500,
    ("C8", "N2"):    0.1200,

    # -----------------------------------------------------------------------
    # C9 (nonane) with heavier components
    # -----------------------------------------------------------------------
    ("C9", "C10"):   0.0007,
    ("C9", "C11"):   0.0015,
    ("C9", "C12"):   0.0020,
    ("C9", "CO2"):   0.1500,
    ("C9", "N2"):    0.1200,

    # -----------------------------------------------------------------------
    # C10 (decane) with heavier components
    # -----------------------------------------------------------------------
    ("C10", "C11"):  0.0007,
    ("C10", "C12"):  0.0015,
    ("C10", "CO2"):  0.1500,
    ("C10", "N2"):   0.1200,

    # -----------------------------------------------------------------------
    # C11 (undecane) with heavier components
    # -----------------------------------------------------------------------
    ("C11", "C12"):  0.0007,
    ("C11", "CO2"):  0.1500,
    ("C11", "N2"):   0.1200,

    # -----------------------------------------------------------------------
    # C12 (dodecane)
    # -----------------------------------------------------------------------
    ("C12", "CO2"):  0.1500,
    ("C12", "N2"):   0.1200,

    # -----------------------------------------------------------------------
    # CO2 - N2
    # -----------------------------------------------------------------------
    ("CO2", "N2"):  -0.0170,
}


def build_kij_matrix():
    """
    Build the full symmetric kij matrix as a numpy array.

    Returns
    -------
    kij : np.ndarray, shape (N, N)
        Symmetric matrix of binary interaction parameters.
    """
    kij = np.zeros((N, N))
    for (ci, cj), value in kij_pairs.items():
        i = COMP_INDEX[ci]
        j = COMP_INDEX[cj]
        kij[i, j] = value
        kij[j, i] = value
    return kij


def get_kij(comp_i: str, comp_j: str) -> float:
    """
    Get the binary interaction parameter for a pair of components.

    Parameters
    ----------
    comp_i : str
        First component name (e.g., 'C1', 'CO2').
    comp_j : str
        Second component name (e.g., 'C2', 'N2').

    Returns
    -------
    float
        Binary interaction parameter kij.
    """
    if comp_i == comp_j:
        return 0.0
    # Try both orderings
    if (comp_i, comp_j) in kij_pairs:
        return kij_pairs[(comp_i, comp_j)]
    elif (comp_j, comp_i) in kij_pairs:
        return kij_pairs[(comp_j, comp_i)]
    else:
        raise KeyError(f"kij not found for pair ({comp_i}, {comp_j})")


def print_kij_table():
    """Print the full kij matrix in a formatted table."""
    kij = build_kij_matrix()

    # Header
    header = f"{'':>6}" + "".join(f"{c:>8}" for c in COMPONENTS)
    print(header)
    print("-" * len(header))

    for i, ci in enumerate(COMPONENTS):
        row = f"{ci:>6}"
        for j in range(N):
            val = kij[i, j]
            if val == 0.0 and i != j:
                row += f"{'0':>8}"
            elif val == 0.0:
                row += f"{'---':>8}"
            else:
                row += f"{val:>8.4f}"
        print(row)


# ============================================================================
# Summary of key kij ranges (for quick reference)
# ============================================================================
#
# Hydrocarbon-Hydrocarbon pairs:
#   - Adjacent n-alkanes (e.g., C1-C2, C5-C6):     ~0.000 to 0.003
#   - C1 with heavy hydrocarbons (C7+):             ~0.035 to 0.054
#   - General HC-HC:                                 ~0.000 to 0.054
#
# CO2-Hydrocarbon pairs:
#   - CO2-C1:                                        0.120
#   - CO2-C2:                                        0.130
#   - CO2-C3:                                        0.135
#   - CO2-nC4 to CO2-C12:                           0.130 to 0.150
#
# N2-Hydrocarbon pairs:
#   - N2-C1:                                         0.036
#   - N2-C2:                                         0.050
#   - N2-C3:                                         0.080
#   - N2-nC4 to N2-C12:                             0.095 to 0.120
#
# CO2-N2:                                           -0.017
# ============================================================================


if __name__ == "__main__":
    print("=" * 80)
    print("Peng-Robinson Binary Interaction Parameters (kij)")
    print("Natural Gas Components: C1-C12, CO2, N2")
    print("=" * 80)
    print()

    print_kij_table()

    print()
    print("=" * 80)
    print("Key pairs:")
    print("=" * 80)

    key_pairs = [
        ("C1", "C2"), ("C1", "C3"), ("C1", "nC4"), ("C1", "C7"), ("C1", "C10"),
        ("C1", "CO2"), ("C1", "N2"),
        ("CO2", "C2"), ("CO2", "C3"), ("CO2", "nC4"), ("CO2", "C7"), ("CO2", "C10"),
        ("N2", "C2"), ("N2", "C3"), ("N2", "nC4"), ("N2", "C7"), ("N2", "C10"),
        ("CO2", "N2"),
    ]
    for ci, cj in key_pairs:
        print(f"  kij({ci:>3}, {cj:>3}) = {get_kij(ci, cj):>8.4f}")

    print()
    print("Matrix shape:", build_kij_matrix().shape)
    print("Total non-zero pairs:", len(kij_pairs))
