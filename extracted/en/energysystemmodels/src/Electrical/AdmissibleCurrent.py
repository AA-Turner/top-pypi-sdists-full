# -*- coding: utf-8 -*-
"""Intensités admissibles des canalisations basse tension (tables de la NF C 15-100).

    Iz = Iz(table) x facteur de température x facteur_pose

`intensites_admissibles()` rend {section mm² : A}, à donner telle quelle à
`Electrical.CableDesign.I_admissibles_A`.

    methode B : sous conduit ; C : sur paroi ; E : câble multiconducteur à l'air
    libre ; F : câbles monoconducteurs à l'air libre ; D : enterré
    isolant 'PVC' (âme à 70 °C) ou 'PR' (90 °C) ; 2 ou 3 conducteurs chargés

SOURCE : Auber et Rémond 1993, D 5 034, tableaux 11 (52 F), 12 (52 G), 13 (52 J1) et 14
(52 J2) de la NF C 15-100, p. 16-17.

HYPOTHÈSES ET LIMITES
* Édition de la norme citée par un article de 1993 : à confirmer sur l'édition en
  vigueur avant une note de calcul.
* Air à 30 °C et sol à 20 °C dans les tables ; températures intermédiaires
  interpolées, refusées hors de la plage publiée.
* Groupement de circuits, mode de pose particulier (tableau 10) et résistivité du sol :
  `facteur_pose`, donné par l'utilisateur, 1 par défaut (un seul circuit).
* Courant seul : ni protection, ni court-circuit.

VALIDATION (test/Reference/test_vb110_intensites_admissibles.py, 23/12/2026)
----------------------------------------------------------------------------
Tables relues sur la page imprimée. Contrôle indépendant des tableaux 13 et 14 par la
loi racine[(T_ame - T) / (T_ame - T_ref)] : écart de 0,01 au plus.
"""
from ThermodynamicCycles.References import cite

#: (méthode, isolant, conducteurs chargés) -> colonne du tableau 11
COLONNES = {
    ('B', 'PVC', 3): 1, ('B', 'PVC', 2): 2, ('B', 'PR', 3): 4, ('B', 'PR', 2): 6,
    ('C', 'PVC', 3): 2, ('C', 'PVC', 2): 4, ('C', 'PR', 3): 5, ('C', 'PR', 2): 7,
    ('E', 'PVC', 3): 3, ('E', 'PVC', 2): 5, ('E', 'PR', 3): 6, ('E', 'PR', 2): 8,
    ('F', 'PVC', 3): 4, ('F', 'PVC', 2): 6, ('F', 'PR', 3): 7, ('F', 'PR', 2): 9,
}
#: température de référence des tables (°C) : air (tableau 11), sol (tableau 12)
T_AIR_REF, T_SOL_REF = 30.0, 20.0
#: tableau 12 : colonnes PVC [3], PVC [2], PR [3], PR [2]
COLONNES_D = {('PVC', 3): 0, ('PVC', 2): 1, ('PR', 3): 2, ('PR', 2): 3}

TABLEAU_11 = {
    'cuivre': {
        1.5: (15.5, 17.5, 18.5, 19.5, 22, 23, 24, 26, None),
        2.5: (21, 24, 25, 27, 30, 31, 33, 36, None),
        4: (28, 32, 34, 36, 40, 42, 45, 49, None),
        6: (36, 41, 43, 48, 51, 54, 58, 63, None),
        10: (50, 57, 60, 63, 70, 75, 80, 86, None),
        16: (68, 76, 80, 85, 94, 100, 107, 115, None),
        25: (89, 96, 101, 112, 119, 127, 138, 149, 161),
        35: (110, 119, 126, 138, 147, 158, 169, 185, 200),
        50: (134, 144, 153, 168, 179, 192, 207, 225, 242),
        70: (171, 184, 196, 213, 229, 246, 268, 289, 310),
        95: (207, 223, 238, 258, 278, 298, 328, 352, 377),
        120: (239, 259, 276, 299, 322, 346, 382, 410, 437),
        150: (None, 299, 319, 344, 371, 395, 441, 473, 504),
        185: (None, 341, 364, 392, 424, 450, 506, 542, 575),
        240: (None, 403, 430, 461, 500, 538, 599, 641, 679),
        300: (None, 464, 497, 530, 576, 621, 693, 741, 783),
        400: (None, None, None, None, 656, 754, 825, None, 940),
        500: (None, None, None, None, 749, 868, 946, None, 1083),
        630: (None, None, None, None, 855, 1005, 1088, None, 1254),
    },
    'aluminium': {
        2.5: (16.5, 18.5, 19.5, 21, 23, 24, 26, 28, None),
        4: (22, 25, 26, 28, 31, 32, 35, 38, None),
        6: (28, 32, 33, 36, 39, 42, 45, 49, None),
        10: (39, 44, 46, 49, 54, 58, 62, 67, None),
        16: (53, 59, 61, 66, 73, 77, 84, 91, None),
        25: (70, 73, 78, 83, 90, 97, 101, 108, 121),
        35: (86, 90, 96, 103, 112, 120, 126, 135, 150),
        50: (104, 110, 117, 125, 136, 146, 154, 164, 184),
        70: (133, 140, 150, 160, 174, 187, 198, 211, 237),
        95: (161, 170, 183, 195, 211, 227, 241, 257, 289),
        120: (186, 197, 212, 226, 245, 263, 280, 300, 337),
        150: (None, 227, 245, 261, 283, 304, 324, 346, 389),
        185: (None, 259, 280, 298, 323, 347, 371, 397, 447),
        240: (None, 305, 330, 352, 382, 409, 439, 470, 530),
        300: (None, 351, 381, 406, 440, 471, 508, 543, 613),
        400: (None, None, None, None, 526, 600, 663, None, 740),
        500: (None, None, None, None, 610, 694, 770, None, 856),
        630: (None, None, None, None, 711, 808, 899, None, 996),
    },
}
TABLEAU_12 = {
    'cuivre': {
        1.5: (26, 32, 31, 37),
        2.5: (34, 42, 41, 48),
        4: (44, 54, 53, 63),
        6: (56, 67, 66, 80),
        10: (74, 90, 87, 104),
        16: (96, 116, 113, 136),
        25: (123, 148, 144, 173),
        35: (147, 178, 174, 208),
        50: (174, 211, 206, 247),
        70: (216, 261, 254, 304),
        95: (256, 308, 301, 360),
        120: (290, 351, 343, 410),
        150: (328, 397, 387, 463),
        185: (367, 445, 434, 518),
        240: (424, 514, 501, 598),
        300: (480, 581, 565, 677),
    },
    'aluminium': {
        10: (57, 68, 67, 80),
        16: (74, 88, 87, 104),
        25: (94, 114, 111, 133),
        35: (114, 137, 134, 160),
        50: (134, 161, 160, 188),
        70: (167, 200, 197, 233),
        95: (197, 237, 234, 275),
        120: (224, 270, 266, 314),
        150: (254, 304, 300, 359),
        185: (285, 343, 337, 398),
        240: (328, 396, 388, 458),
        300: (371, 447, 440, 520),
    },
}
TABLEAU_13 = {
    'PVC': {10: 1.22, 15: 1.17, 20: 1.12, 25: 1.06, 35: 0.94, 40: 0.87, 45: 0.79, 50: 0.71, 55: 0.61, 60: 0.5},
    'PR': {10: 1.15, 15: 1.12, 20: 1.08, 25: 1.04, 35: 0.96, 40: 0.91, 45: 0.87, 50: 0.82, 55: 0.76, 60: 0.71, 65: 0.65, 70: 0.58, 75: 0.5, 80: 0.41},
}
TABLEAU_14 = {
    'PVC': {10: 1.1, 15: 1.05, 25: 0.95, 30: 0.89, 35: 0.84, 40: 0.77, 45: 0.71, 50: 0.63, 55: 0.55, 60: 0.45},
    'PR': {10: 1.07, 15: 1.04, 25: 0.96, 30: 0.93, 35: 0.89, 40: 0.85, 45: 0.8, 50: 0.76, 55: 0.71, 60: 0.65, 65: 0.6, 70: 0.53, 75: 0.46, 80: 0.38},
}


def references():
    return [cite('auber_1993_d5034', table='11 à 14', page='16-17', note='NF C 15-100, tableaux 52 F, 52 G, 52 J1, 52 J2')]


def facteur_temperature(isolant, T_degC, enterre=False):
    """Facteur de correction de température (tableau 13 à l'air, 14 dans le sol)."""
    table = dict((TABLEAU_14 if enterre else TABLEAU_13)[isolant])
    table[T_SOL_REF if enterre else T_AIR_REF] = 1.0
    points = sorted(table.items())
    if not points[0][0] <= T_degC <= points[-1][0]:
        raise ValueError(f"température {T_degC:g} °C hors de la table ({points[0][0]:g} à {points[-1][0]:g} °C, {isolant})")
    for (t0, k0), (t1, k1) in zip(points, points[1:]):
        if T_degC <= t1:
            return k0 + (k1 - k0) * (T_degC - t0) / (t1 - t0)


def intensites_admissibles(metal, methode, isolant, conducteurs_charges, T_degC=None, facteur_pose=1.0):
    """{section mm² : intensité admissible A}. `T_degC` : air, ou sol si methode='D' (None = référence)."""
    if metal not in TABLEAU_11:
        raise ValueError(f"métal {metal!r} inconnu ({', '.join(TABLEAU_11)})")
    if isolant not in TABLEAU_13:
        raise ValueError(f"isolant {isolant!r} inconnu ({', '.join(TABLEAU_13)})")
    if not 0.0 < facteur_pose <= 1.21:
        raise ValueError(f"facteur_pose dans ]0 ; 1,21] attendu (reçu {facteur_pose!r})")
    enterre = methode == 'D'
    if enterre and (isolant, conducteurs_charges) in COLONNES_D:
        table, col = TABLEAU_12[metal], COLONNES_D[isolant, conducteurs_charges]
    elif (methode, isolant, conducteurs_charges) in COLONNES:
        table, col = TABLEAU_11[metal], COLONNES[methode, isolant, conducteurs_charges] - 1
    else:
        raise ValueError(f"cas absent des tables : méthode {methode!r} (B, C, D, E, F), "
                         f"{conducteurs_charges!r} conducteurs chargés (2 ou 3)")
    k = facteur_pose * (1.0 if T_degC is None else facteur_temperature(isolant, T_degC, enterre))
    return {float(s): ligne[col] * k for s, ligne in table.items() if ligne[col] is not None}
