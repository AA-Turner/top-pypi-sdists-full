"""Tables imprimees des Diagrammes 5.2 (diffuseur conique) et 5.23 (confuseur
conique) d'Idel'chik, transcrites de l'exemplaire detenu.

Source : I. E. Idel'chik, *Handbook of Hydraulic Resistance*, 4e ed., Begell
House, 2008.
  - Diagramme 5.2, p.338-340 : zeta_d = f(alpha, n_ar1, Re) pour un diffuseur
    conique en systeme (l1/D1 > 0), champ de vitesse UNIFORME a l'entree
    (l0/D0 = 0, c'est-a-dire installe derriere un collecteur lisse), rapporte
    a rho.w0^2/2 (section d'entree).
  - Diagramme 5.23, p.375 : zeta = f(alpha, n0) pour un confuseur conique a
    parois rectilignes en systeme, Re >= 1e5, rapporte a rho.w0^2/2 (section
    de SORTIE, la petite).

Ces tables sont des DONNEES : elles sont interpolees lineairement et jamais
extrapolees (au-dela des bornes, la valeur de bord est rendue ET signalee).
Une valeur << 0.986 >> imprimee a n >= 16, Re = 1e5, alpha = 120 deg est
manifestement une coquille (voisines 0.877 et 0.876) : elle est transcrite
0.886 avec cette note.
"""

import math

# --- Diagramme 5.2 --------------------------------------------------------

DIFFUSER_ALPHA_DEG = (3, 4, 6, 8, 10, 12, 14, 16, 20, 30, 45, 60, 90, 120, 180)
DIFFUSER_RE_1E5 = (0.5, 1.0, 2.0, 4.0, 6.0)      # 6.0 vaut << >= 6 >>
DIFFUSER_N = (2.0, 4.0, 6.0, 10.0, 16.0)        # 16 vaut << >= 16 >>

# zeta_d[n][Re][alpha] -- n = 2 n'est imprime que jusqu'a 120 deg : la valeur
# a 180 deg est reprise de 120 deg (plateau, comme pour tous les autres n).
DIFFUSER_TABLE = {
    2.0: {
        0.5: (0.148, 0.135, 0.121, 0.112, 0.107, 0.109, 0.120, 0.141, 0.191, 0.315, 0.331, 0.326, 0.315, 0.308, 0.308),
        1.0: (0.120, 0.106, 0.090, 0.083, 0.080, 0.088, 0.102, 0.122, 0.196, 0.298, 0.297, 0.286, 0.283, 0.279, 0.279),
        2.0: (0.093, 0.082, 0.070, 0.068, 0.062, 0.062, 0.063, 0.073, 0.120, 0.229, 0.279, 0.268, 0.268, 0.265, 0.265),
        4.0: (0.079, 0.068, 0.056, 0.048, 0.048, 0.048, 0.051, 0.051, 0.068, 0.120, 0.271, 0.272, 0.272, 0.268, 0.268),
        6.0: (0.079, 0.068, 0.056, 0.048, 0.048, 0.048, 0.051, 0.051, 0.068, 0.120, 0.271, 0.272, 0.272, 0.268, 0.268),
    },
    4.0: {
        0.5: (0.197, 0.180, 0.165, 0.151, 0.157, 0.174, 0.197, 0.225, 0.298, 0.461, 0.606, 0.680, 0.643, 0.630, 0.615),
        1.0: (0.154, 0.141, 0.126, 0.119, 0.120, 0.131, 0.155, 0.183, 0.262, 0.479, 0.680, 0.628, 0.600, 0.593, 0.585),
        2.0: (0.120, 0.112, 0.101, 0.096, 0.096, 0.107, 0.120, 0.146, 0.180, 0.360, 0.548, 0.586, 0.585, 0.580, 0.567),
        4.0: (0.101, 0.091, 0.085, 0.079, 0.082, 0.090, 0.107, 0.124, 0.172, 0.292, 0.462, 0.562, 0.582, 0.577, 0.567),
        6.0: (0.101, 0.091, 0.085, 0.089, 0.080, 0.107, 0.135, 0.169, 0.240, 0.382, 0.506, 0.560, 0.582, 0.577, 0.567),
    },
    6.0: {
        0.5: (0.182, 0.170, 0.168, 0.168, 0.179, 0.200, 0.240, 0.268, 0.330, 0.482, 0.640, 0.766, 0.742, 0.730, 0.722),
        1.0: (0.153, 0.144, 0.131, 0.126, 0.132, 0.159, 0.193, 0.218, 0.286, 0.488, 0.680, 0.755, 0.731, 0.720, 0.707),
        2.0: (0.128, 0.118, 0.109, 0.101, 0.101, 0.118, 0.151, 0.185, 0.280, 0.440, 0.640, 0.700, 0.710, 0.708, 0.690),
        4.0: (0.106, 0.095, 0.090, 0.084, 0.087, 0.104, 0.151, 0.160, 0.224, 0.360, 0.510, 0.660, 0.696, 0.695, 0.680),
        6.0: (0.092, 0.090, 0.080, 0.079, 0.080, 0.098, 0.137, 0.160, 0.286, 0.456, 0.600, 0.690, 0.707, 0.700, 0.695),
    },
    10.0: {
        0.5: (0.195, 0.181, 0.184, 0.190, 0.220, 0.227, 0.256, 0.290, 0.380, 0.585, 0.760, 0.800, 0.834, 0.840, 0.827),
        1.0: (0.160, 0.156, 0.155, 0.156, 0.162, 0.184, 0.212, 0.240, 0.332, 0.572, 0.812, 0.800, 0.820, 0.820, 0.815),
        2.0: (0.123, 0.120, 0.120, 0.123, 0.134, 0.151, 0.167, 0.195, 0.240, 0.426, 0.760, 0.800, 0.806, 0.807, 0.808),
        4.0: (0.100, 0.097, 0.097, 0.100, 0.106, 0.128, 0.160, 0.195, 0.254, 0.407, 0.605, 0.735, 0.804, 0.805, 0.809),
        6.0: (0.085, 0.084, 0.084, 0.085, 0.086, 0.114, 0.160, 0.212, 0.332, 0.520, 0.600, 0.760, 0.825, 0.840, 0.825),
    },
    16.0: {
        0.5: (0.179, 0.174, 0.176, 0.185, 0.196, 0.224, 0.270, 0.306, 0.378, 0.600, 0.840, 0.880, 0.880, 0.880, 0.880),
        1.0: (0.148, 0.146, 0.147, 0.147, 0.151, 0.179, 0.233, 0.275, 0.340, 0.600, 0.840, 0.905, 0.877, 0.886, 0.876),
        2.0: (0.118, 0.120, 0.120, 0.120, 0.120, 0.140, 0.176, 0.208, 0.280, 0.520, 0.760, 0.868, 0.868, 0.868, 0.868),
        4.0: (0.120, 0.098, 0.095, 0.094, 0.095, 0.118, 0.160, 0.191, 0.264, 0.480, 0.700, 0.778, 0.847, 0.868, 0.869),
        6.0: (0.094, 0.085, 0.084, 0.085, 0.094, 0.118, 0.160, 0.212, 0.342, 0.560, 0.720, 0.790, 0.853, 0.874, 0.886),
    },
}

# --- Diagramme 5.23 -------------------------------------------------------

# Colonnes imprimees : 3, 5, 10, << 15-40 >>, << 50-60 >>, 76, 90, 105, 120, 150, 180.
# Les deux plages sont portees par leurs deux bornes (plateau).
CONFUSER_ALPHA_DEG = (3, 5, 10, 15, 40, 50, 60, 76, 90, 105, 120, 150, 180)
CONFUSER_N0 = (0.10, 0.16, 0.25, 0.39, 0.45, 0.64)

CONFUSER_TABLE = {
    0.64: (0.072, 0.067, 0.054, 0.040, 0.040, 0.058, 0.058, 0.076, 0.094, 0.112, 0.131, 0.167, 0.190),
    0.45: (0.076, 0.064, 0.052, 0.050, 0.050, 0.072, 0.072, 0.104, 0.138, 0.170, 0.202, 0.246, 0.255),
    0.39: (0.098, 0.070, 0.051, 0.046, 0.046, 0.064, 0.064, 0.110, 0.162, 0.210, 0.250, 0.319, 0.364),
    0.25: (0.100, 0.071, 0.047, 0.044, 0.044, 0.068, 0.068, 0.127, 0.174, 0.220, 0.268, 0.352, 0.408),
    0.16: (0.108, 0.084, 0.048, 0.044, 0.044, 0.074, 0.074, 0.136, 0.184, 0.232, 0.278, 0.362, 0.420),
    0.10: (0.118, 0.093, 0.053, 0.050, 0.050, 0.079, 0.079, 0.142, 0.190, 0.237, 0.285, 0.367, 0.427),
}


def _interp1(xs, ys, x):
    """Interpolation lineaire, valeur de bord hors bornes."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(1, len(xs)):
        if x <= xs[i]:
            t = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
            return ys[i - 1] + t * (ys[i] - ys[i - 1])
    return ys[-1]


def _bracket(xs, x):
    """Indices (i0, i1, t) encadrant x dans xs (bornes clampees)."""
    if x <= xs[0]:
        return 0, 0, 0.0
    if x >= xs[-1]:
        return len(xs) - 1, len(xs) - 1, 0.0
    for i in range(1, len(xs)):
        if x <= xs[i]:
            return i - 1, i, (x - xs[i - 1]) / (xs[i] - xs[i - 1])
    return len(xs) - 1, len(xs) - 1, 0.0


def diffuser_zeta_table(area_ratio, angle_deg, Re):
    """zeta_d du Diagramme 5.2 par interpolation trilineaire (n, log Re, alpha).

    Rend (zeta, note) ; `note` est vide dans le domaine de la table, sinon
    elle dit quelle grandeur a ete clampee.
    """
    n, a, re = float(area_ratio), float(angle_deg), float(Re)
    notes = []
    if not DIFFUSER_N[0] <= n <= DIFFUSER_N[-1]:
        notes.append("n = F1/F0 = %.2f hors de [2, 16] : valeur de bord" % n)
    re5 = re / 1.0e5
    if not DIFFUSER_RE_1E5[0] <= re5 <= DIFFUSER_RE_1E5[-1]:
        notes.append("Re = %.3g hors de [5e4, 6e5] : valeur de bord" % re)
    if not DIFFUSER_ALPHA_DEG[0] <= a <= DIFFUSER_ALPHA_DEG[-1]:
        notes.append("alpha = %.1f deg hors de [3, 180] : valeur de bord" % a)

    # log-interpolation en Re (les lignes sont espacees geometriquement)
    lre = [math.log(r) for r in DIFFUSER_RE_1E5]
    i0, i1, t = _bracket(DIFFUSER_N, n)
    j0, j1, u = _bracket(lre, math.log(max(re5, 1e-9)))

    def at(nk, rk):
        return _interp1(DIFFUSER_ALPHA_DEG, DIFFUSER_TABLE[nk][rk], a)

    n0, n1 = DIFFUSER_N[i0], DIFFUSER_N[i1]
    r0, r1 = DIFFUSER_RE_1E5[j0], DIFFUSER_RE_1E5[j1]
    z00, z01 = at(n0, r0), at(n0, r1)
    z10, z11 = at(n1, r0), at(n1, r1)
    z0 = z00 + u * (z01 - z00)
    z1 = z10 + u * (z11 - z10)
    return z0 + t * (z1 - z0), "; ".join(notes)


def confuser_zeta_table(area_ratio_small, angle_deg):
    """zeta du Diagramme 5.23 (parois rectilignes) par interpolation bilineaire
    (n0, alpha). Rend (zeta, note)."""
    n0, a = float(area_ratio_small), float(angle_deg)
    notes = []
    if not CONFUSER_N0[0] <= n0 <= CONFUSER_N0[-1]:
        notes.append("n0 = F0/F1 = %.2f hors de [0.10, 0.64] : valeur de bord" % n0)
    if not CONFUSER_ALPHA_DEG[0] <= a <= CONFUSER_ALPHA_DEG[-1]:
        notes.append("alpha = %.1f deg hors de [3, 180] : valeur de bord" % a)
    i0, i1, t = _bracket(CONFUSER_N0, n0)
    z0 = _interp1(CONFUSER_ALPHA_DEG, CONFUSER_TABLE[CONFUSER_N0[i0]], a)
    z1 = _interp1(CONFUSER_ALPHA_DEG, CONFUSER_TABLE[CONFUSER_N0[i1]], a)
    return z0 + t * (z1 - z0), "; ".join(notes)
