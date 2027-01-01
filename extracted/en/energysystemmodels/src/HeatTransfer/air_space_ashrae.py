# -*- coding: utf-8 -*-
"""Résistance des lames d'air planes : ASHRAE Fundamentals 2021, ch. 26, table 3.

SOURCE
------
*ASHRAE Handbook -- Fundamentals* 2021 (SI), ch. 26, table 3 « Thermal
Resistances of Plane Air Spaces », p. 26.14-26.15, établie sur les mesures de
Robinson et al. (1954). Sept couples (température moyenne, écart), cinq
épaisseurs, cinq émissivités équivalentes, cinq sens de flux : 875 valeurs.

* note a : R = 1/C, C = h_c + ε_eff·h_r, ε_eff·h_r = 0,227 ε_eff [(t_m + 273)/100]³ ;
  sous 12,5 mm, h_c = 21,8 (1 + 0,00274 t_m)/l (l en mm) ;
* note d : interpolation permise sur la température moyenne, l'écart et
  l'émissivité ; interpolation et extrapolation modérée au-delà de 90 mm ;
* note e : 1/ε_eff = 1/ε1 + 1/ε2 - 1.

INTERPOLATION RETENUE
---------------------
* émissivité : 1/R linéaire en ε_eff, forme exacte de la note a ;
* écart, puis température moyenne : R linéaire. L'écart se lit en fraction de
  la plage tabulée, [5,6 K ; maximum], maximum lui-même linéaire entre deux
  températures (5,6 K à 32,2 °C ; 16,7 K à 10 °C ; 11,1 K à -17,8 et -45,6 °C) ;
* épaisseur : R linéaire. HYPOTHÈSE entre 13 et 90 mm : la note d ne cite
  l'épaisseur qu'au-delà de 90 mm ;
* de 12,5 à 13 mm : colonne 13 mm (1/2 pouce, 12,7 mm arrondi).
  Raccord non continu avec la formule de la note a : à 12,5 mm, 10 °C et
  ε_eff 0,72, 0,175 par la table contre 0,182 par la formule (flux horizontal).

COQUILLES DE L'OUVRAGE
----------------------
Le contrôle est la note a : h_c = 1/R - ε_eff·h_r doit être le même dans les
cinq colonnes d'une ligne, à l'arrondi près.

* flux montant, 90 mm, 10 °C / 16,7 K, ε 0,03 : 0,27 imprimé, sous la valeur à
  ε 0,05 (0,35). Remplacé par 0,36, calculé par la note a avec le h_c de la
  colonne 0,05 (``CORRECTIONS``) ;
* 143 mm : signe « - » absent devant 17,8 et 45,6 °C, et dernière ligne
  « 45.6 11.1 » en double dans quatre sens sur cinq. Lues -17,8, -45,6 et 5,6 K, comme aux
  autres épaisseurs ; « 053 » lu 0,53.

LIMITES
-------
Refus (ValueError) hors table : écart sous 5,6 K ou au-dessus du maximum,
température moyenne hors [-45,6 ; 32,2] °C, ε_eff hors [0,03 ; 0,82],
épaisseur au-delà de 143 mm. Sous 12,5 mm, l'écart n'intervient pas. Lame
plane, lisse, étanche à l'air (note b) ; la hauteur n'intervient pas.

VALIDATION
----------
test/Reference/test_vb68_76_77_79_corrections.py : les 875 cases rendues à
l'identique (874 imprimées, une corrigée) et leur cohérence avec la note a.
"""
from ThermodynamicCycles.References import cite

CITATION = cite('ashrae_fundamentals_2021', chapter=26, table='3',
                page='26.14-26.15', note="lames d'air planes, notes a, d et e")

#: Couples (température moyenne °C, écart K), dans l'ordre des lignes.
LIGNES = ((32.2, 5.6), (10.0, 16.7), (10.0, 5.6), (-17.8, 11.1), (-17.8, 5.6),
          (-45.6, 11.1), (-45.6, 5.6))
EMISSIVITES = (0.03, 0.05, 0.2, 0.5, 0.82)
EPAISSEURS_MM = (13, 20, 40, 90, 143)

#: R (m²·K/W) imprimés : TABLE_3[orientation][épaisseur mm][ligne][émissivité].
TABLE_3 = {
    'horizontale_flux_montant': {
        13: (
            (0.37, 0.36, 0.27, 0.17, 0.13),
            (0.29, 0.28, 0.23, 0.17, 0.13),
            (0.37, 0.36, 0.28, 0.2, 0.15),
            (0.3, 0.3, 0.26, 0.2, 0.16),
            (0.37, 0.36, 0.3, 0.22, 0.18),
            (0.3, 0.29, 0.26, 0.22, 0.18),
            (0.36, 0.35, 0.31, 0.25, 0.2),
        ),
        20: (
            (0.41, 0.39, 0.28, 0.18, 0.13),
            (0.3, 0.29, 0.24, 0.17, 0.14),
            (0.4, 0.39, 0.3, 0.2, 0.15),
            (0.32, 0.32, 0.27, 0.2, 0.16),
            (0.39, 0.38, 0.31, 0.23, 0.18),
            (0.31, 0.31, 0.27, 0.22, 0.19),
            (0.38, 0.37, 0.32, 0.26, 0.21),
        ),
        40: (
            (0.45, 0.42, 0.3, 0.19, 0.14),
            (0.33, 0.32, 0.26, 0.18, 0.14),
            (0.44, 0.42, 0.32, 0.21, 0.16),
            (0.35, 0.34, 0.29, 0.22, 0.17),
            (0.43, 0.41, 0.33, 0.24, 0.19),
            (0.34, 0.34, 0.3, 0.24, 0.2),
            (0.42, 0.41, 0.35, 0.27, 0.22),
        ),
        90: (
            (0.5, 0.47, 0.32, 0.2, 0.14),
            (0.27, 0.35, 0.28, 0.19, 0.15),
            (0.49, 0.47, 0.34, 0.23, 0.16),
            (0.4, 0.38, 0.32, 0.23, 0.18),
            (0.48, 0.46, 0.36, 0.26, 0.2),
            (0.39, 0.38, 0.33, 0.26, 0.21),
            (0.47, 0.45, 0.38, 0.29, 0.23),
        ),
        143: (
            (0.53, 0.5, 0.33, 0.2, 0.14),
            (0.39, 0.38, 0.29, 0.2, 0.15),
            (0.52, 0.5, 0.36, 0.23, 0.17),
            (0.42, 0.41, 0.33, 0.24, 0.19),
            (0.51, 0.49, 0.38, 0.27, 0.2),
            (0.41, 0.4, 0.34, 0.27, 0.22),
            (0.49, 0.48, 0.4, 0.3, 0.24),
        ),
    },
    'inclinee_45_flux_montant': {
        13: (
            (0.43, 0.41, 0.29, 0.19, 0.13),
            (0.36, 0.35, 0.27, 0.19, 0.15),
            (0.45, 0.43, 0.32, 0.21, 0.16),
            (0.39, 0.38, 0.31, 0.23, 0.18),
            (0.46, 0.45, 0.36, 0.25, 0.19),
            (0.37, 0.36, 0.31, 0.25, 0.21),
            (0.46, 0.45, 0.38, 0.29, 0.23),
        ),
        20: (
            (0.52, 0.49, 0.33, 0.2, 0.14),
            (0.35, 0.34, 0.27, 0.19, 0.14),
            (0.51, 0.48, 0.35, 0.23, 0.17),
            (0.37, 0.36, 0.3, 0.23, 0.18),
            (0.48, 0.46, 0.37, 0.26, 0.2),
            (0.36, 0.35, 0.31, 0.25, 0.2),
            (0.45, 0.43, 0.37, 0.29, 0.23),
        ),
        40: (
            (0.51, 0.48, 0.33, 0.2, 0.14),
            (0.38, 0.36, 0.28, 0.2, 0.15),
            (0.51, 0.48, 0.35, 0.23, 0.17),
            (0.4, 0.39, 0.32, 0.24, 0.18),
            (0.49, 0.47, 0.37, 0.26, 0.2),
            (0.39, 0.38, 0.33, 0.26, 0.21),
            (0.48, 0.46, 0.39, 0.3, 0.24),
        ),
        90: (
            (0.56, 0.52, 0.35, 0.21, 0.14),
            (0.4, 0.38, 0.29, 0.2, 0.15),
            (0.55, 0.52, 0.37, 0.24, 0.17),
            (0.43, 0.41, 0.33, 0.24, 0.19),
            (0.52, 0.51, 0.39, 0.27, 0.2),
            (0.41, 0.4, 0.35, 0.27, 0.22),
            (0.51, 0.49, 0.41, 0.31, 0.24),
        ),
        143: (
            (0.57, 0.54, 0.35, 0.21, 0.15),
            (0.39, 0.37, 0.29, 0.2, 0.15),
            (0.56, 0.53, 0.37, 0.24, 0.17),
            (0.41, 0.4, 0.33, 0.24, 0.18),
            (0.53, 0.51, 0.39, 0.27, 0.2),
            (0.38, 0.37, 0.32, 0.26, 0.21),
            (0.49, 0.48, 0.4, 0.3, 0.24),
        ),
    },
    'verticale': {
        13: (
            (0.43, 0.41, 0.29, 0.19, 0.14),
            (0.45, 0.43, 0.32, 0.22, 0.16),
            (0.47, 0.45, 0.33, 0.22, 0.16),
            (0.5, 0.48, 0.38, 0.26, 0.2),
            (0.52, 0.5, 0.39, 0.27, 0.2),
            (0.51, 0.5, 0.41, 0.31, 0.24),
            (0.56, 0.55, 0.45, 0.33, 0.26),
        ),
        20: (
            (0.62, 0.57, 0.37, 0.21, 0.15),
            (0.51, 0.49, 0.35, 0.23, 0.17),
            (0.65, 0.61, 0.41, 0.25, 0.18),
            (0.55, 0.53, 0.41, 0.28, 0.21),
            (0.66, 0.63, 0.46, 0.3, 0.22),
            (0.51, 0.5, 0.42, 0.31, 0.24),
            (0.65, 0.63, 0.51, 0.36, 0.27),
        ),
        40: (
            (0.7, 0.64, 0.4, 0.22, 0.15),
            (0.45, 0.43, 0.32, 0.22, 0.16),
            (0.67, 0.62, 0.42, 0.26, 0.18),
            (0.49, 0.47, 0.37, 0.26, 0.2),
            (0.62, 0.59, 0.44, 0.29, 0.22),
            (0.46, 0.45, 0.38, 0.29, 0.23),
            (0.58, 0.56, 0.46, 0.34, 0.26),
        ),
        90: (
            (0.65, 0.6, 0.38, 0.22, 0.15),
            (0.47, 0.45, 0.33, 0.22, 0.16),
            (0.64, 0.6, 0.41, 0.25, 0.18),
            (0.51, 0.49, 0.38, 0.27, 0.2),
            (0.61, 0.59, 0.44, 0.29, 0.22),
            (0.5, 0.48, 0.4, 0.3, 0.24),
            (0.6, 0.58, 0.47, 0.34, 0.26),
        ),
        143: (
            (0.66, 0.61, 0.38, 0.22, 0.15),
            (0.5, 0.47, 0.35, 0.23, 0.16),
            (0.66, 0.61, 0.42, 0.25, 0.18),
            (0.54, 0.52, 0.4, 0.28, 0.21),
            (0.64, 0.61, 0.46, 0.3, 0.22),
            (0.53, 0.52, 0.43, 0.32, 0.25),
            (0.63, 0.61, 0.49, 0.35, 0.27),
        ),
    },
    'inclinee_45_flux_descendant': {
        13: (
            (0.44, 0.41, 0.29, 0.19, 0.14),
            (0.46, 0.44, 0.33, 0.22, 0.16),
            (0.47, 0.45, 0.33, 0.22, 0.16),
            (0.51, 0.49, 0.39, 0.27, 0.2),
            (0.52, 0.5, 0.39, 0.27, 0.2),
            (0.56, 0.54, 0.44, 0.33, 0.25),
            (0.57, 0.56, 0.45, 0.33, 0.26),
        ),
        20: (
            (0.62, 0.58, 0.37, 0.21, 0.15),
            (0.6, 0.57, 0.39, 0.24, 0.17),
            (0.67, 0.63, 0.42, 0.26, 0.18),
            (0.66, 0.63, 0.46, 0.3, 0.22),
            (0.73, 0.69, 0.49, 0.32, 0.23),
            (0.67, 0.64, 0.51, 0.36, 0.28),
            (0.77, 0.74, 0.57, 0.39, 0.29),
        ),
        40: (
            (0.89, 0.8, 0.45, 0.24, 0.16),
            (0.63, 0.59, 0.41, 0.25, 0.18),
            (0.9, 0.82, 0.5, 0.28, 0.19),
            (0.68, 0.64, 0.47, 0.31, 0.22),
            (0.87, 0.81, 0.56, 0.34, 0.24),
            (0.64, 0.62, 0.49, 0.35, 0.27),
            (0.82, 0.79, 0.6, 0.4, 0.3),
        ),
        90: (
            (0.85, 0.76, 0.44, 0.24, 0.16),
            (0.62, 0.58, 0.4, 0.25, 0.18),
            (0.83, 0.77, 0.48, 0.28, 0.19),
            (0.67, 0.64, 0.47, 0.31, 0.22),
            (0.81, 0.76, 0.53, 0.33, 0.24),
            (0.66, 0.64, 0.51, 0.36, 0.28),
            (0.79, 0.76, 0.58, 0.4, 0.3),
        ),
        143: (
            (0.865, 0.78, 0.44, 0.24, 0.16),
            (0.68, 0.64, 0.43, 0.26, 0.18),
            (0.87, 0.8, 0.49, 0.28, 0.19),
            (0.75, 0.71, 0.5, 0.32, 0.23),
            (0.87, 0.82, 0.56, 0.34, 0.24),
            (0.75, 0.73, 0.56, 0.39, 0.29),
            (0.87, 0.83, 0.62, 0.41, 0.31),
        ),
    },
    'horizontale_flux_descendant': {
        13: (
            (0.44, 0.41, 0.29, 0.19, 0.14),
            (0.47, 0.45, 0.33, 0.22, 0.16),
            (0.47, 0.45, 0.33, 0.22, 0.16),
            (0.52, 0.5, 0.39, 0.27, 0.2),
            (0.52, 0.5, 0.39, 0.27, 0.2),
            (0.57, 0.55, 0.45, 0.33, 0.26),
            (0.58, 0.56, 0.46, 0.33, 0.26),
        ),
        20: (
            (0.62, 0.58, 0.37, 0.21, 0.15),
            (0.66, 0.62, 0.42, 0.25, 0.18),
            (0.68, 0.63, 0.42, 0.26, 0.18),
            (0.74, 0.7, 0.5, 0.32, 0.23),
            (0.75, 0.71, 0.51, 0.32, 0.23),
            (0.81, 0.78, 0.59, 0.4, 0.3),
            (0.83, 0.79, 0.6, 0.4, 0.3),
        ),
        40: (
            (1.07, 0.94, 0.49, 0.25, 0.17),
            (1.1, 0.99, 0.56, 0.3, 0.2),
            (1.16, 1.04, 0.58, 0.3, 0.2),
            (1.24, 1.13, 0.69, 0.39, 0.26),
            (1.29, 1.17, 0.7, 0.39, 0.27),
            (1.36, 1.27, 0.84, 0.5, 0.35),
            (1.42, 1.32, 0.86, 0.51, 0.35),
        ),
        90: (
            (1.77, 1.44, 0.6, 0.28, 0.18),
            (1.69, 1.44, 0.68, 0.33, 0.21),
            (1.96, 1.63, 0.72, 0.34, 0.22),
            (1.92, 1.68, 0.86, 0.43, 0.29),
            (2.11, 1.82, 0.89, 0.44, 0.29),
            (2.05, 1.85, 1.06, 0.57, 0.38),
            (2.28, 2.03, 1.12, 0.59, 0.39),
        ),
        143: (
            (2.06, 1.63, 0.63, 0.28, 0.18),
            (1.87, 1.57, 0.71, 0.34, 0.22),
            (2.24, 1.82, 0.75, 0.35, 0.22),
            (2.13, 1.84, 0.9, 0.44, 0.29),
            (2.43, 2.05, 0.95, 0.46, 0.29),
            (2.19, 1.96, 1.1, 0.58, 0.39),
            (2.57, 2.26, 1.18, 0.61, 0.4),
        ),
    },
}
ORIENTATIONS = tuple(TABLE_3)

#: Coquille corrigée : (orientation, épaisseur, ligne, colonne) -> R retenu.
CORRECTIONS = {('horizontale_flux_montant', 90, 1, 0): 0.36}

#: Température moyenne -> (indice de la ligne à 5,6 K, à l'écart maximal, écart maximal).
_COLONNES_T = ((-45.6, 6, 5, 11.1), (-17.8, 4, 3, 11.1), (10.0, 2, 1, 16.7),
               (32.2, 0, 0, 5.6))
_ECART_MIN = 5.6
_EPAISSEUR_FORMULE_MM = 12.5
# Tolérance NUMÉRIQUE aux bornes (bruit des différences de températures)
_EPS = 1e-9


def references():
    """Citations du module."""
    return [CITATION]


def emissivite_equivalente(e1, e2):
    """ε_eff de deux faces parallèles, 1/ε_eff = 1/ε1 + 1/ε2 - 1 (note e)."""
    for e in (e1, e2):
        if not 0.0 < e <= 1.0:
            raise ValueError("lame d'air : émissivité %r hors de ]0 ; 1]." % (e,))
    return 1.0 / (1.0 / e1 + 1.0 / e2 - 1.0)


def h_rayonnement(T_moy_C, emissivite_eq):
    """ε_eff·h_r = 0,227 ε_eff [(t_m + 273)/100]³, W/(m²·K) (note a)."""
    return 0.227 * emissivite_eq * ((T_moy_C + 273.0) / 100.0) ** 3


def _case(orientation, l_mm, ligne, colonne):
    cle = (orientation, l_mm, ligne, colonne)
    if cle in CORRECTIONS:
        return CORRECTIONS[cle]
    return TABLE_3[orientation][l_mm][ligne][colonne]


def _entre(valeurs, x):
    """``(i, f)`` : x = valeurs[i] + f (valeurs[i+1] - valeurs[i])."""
    for i in range(len(valeurs) - 1):
        if x <= valeurs[i + 1]:
            return i, (x - valeurs[i]) / (valeurs[i + 1] - valeurs[i])
    return len(valeurs) - 2, 1.0


def _melange(a, b, f):
    """Interpolation linéaire, exacte aux deux nœuds."""
    return a if f == 0.0 else b if f == 1.0 else a + f * (b - a)


def ecart_maximal(T_moy_C):
    """Écart de température maximal couvert par la table à ``T_moy_C`` (K)."""
    i, f = _entre([c[0] for c in _COLONNES_T], T_moy_C)
    return _melange(_COLONNES_T[i][3], _COLONNES_T[i + 1][3], f)


def resistance_lame_air_ashrae(epaisseur, T_moy_C, ecart_K, emissivite_eq,
                               orientation='verticale', borner=False):
    """Résistance de la lame (m²·K/W), convection et rayonnement compris.

    :param epaisseur: épaisseur (m) ;
    :param T_moy_C: température moyenne de la lame (°C) ;
    :param ecart_K: écart entre les deux faces (K), en valeur absolue ;
    :param emissivite_eq: ε_eff (:func:`emissivite_equivalente`) ;
    :param orientation: une des ``ORIENTATIONS`` ;
    :param borner: réservé aux itérations d'un point fixe : ramène température
        et écart au bord de la table au lieu de refuser. Le résultat final doit
        être relu avec ``borner=False``.
    """
    if orientation not in TABLE_3:
        raise ValueError("lame d'air ASHRAE : orientation %r inconnue (%s)."
                         % (orientation, ", ".join(ORIENTATIONS)))
    l_mm, e = float(epaisseur) * 1000.0, float(emissivite_eq)
    tm, dt = float(T_moy_C), abs(float(ecart_K))
    if not 0.0 < l_mm <= EPAISSEURS_MM[-1] + _EPS:
        raise ValueError("lame d'air ASHRAE : épaisseur %.4g mm hors de la "
                         "table 3 (]0 ; 143] mm)." % l_mm)
    if not EMISSIVITES[0] - _EPS <= e <= EMISSIVITES[-1] + _EPS:
        raise ValueError("lame d'air ASHRAE : émissivité équivalente %.4g hors "
                         "de la table 3 ([0,03 ; 0,82])." % e)
    e = min(max(e, EMISSIVITES[0]), EMISSIVITES[-1])
    t_min, t_max = _COLONNES_T[0][0], _COLONNES_T[-1][0]
    if not borner and not t_min - _EPS <= tm <= t_max + _EPS:
        raise ValueError("lame d'air ASHRAE : température moyenne %.4g °C hors "
                         "de la table 3 ([-45,6 ; 32,2] °C)." % tm)
    tm = min(max(tm, t_min), t_max)

    if l_mm < _EPAISSEUR_FORMULE_MM - _EPS:
        h_c = 21.8 * (1.0 + 0.00274 * tm) / l_mm                    # note a
        return 1.0 / (h_c + h_rayonnement(tm, e))

    dt_max = ecart_maximal(tm)
    if not borner and not _ECART_MIN - _EPS <= dt <= dt_max + _EPS:
        raise ValueError("lame d'air ASHRAE : écart %.4g K hors de la table 3 "
                         "([5,6 ; %.4g] K à %.4g °C)." % (dt, dt_max, tm))
    dt = min(max(dt, _ECART_MIN), dt_max)
    f_dt = 0.0 if dt_max <= _ECART_MIN else (dt - _ECART_MIN) / (dt_max - _ECART_MIN)

    i_e, f_e = _entre(EMISSIVITES, e)
    i_t, f_t = _entre([c[0] for c in _COLONNES_T], tm)

    def r_ligne(l, ligne):
        a, b = _case(orientation, l, ligne, i_e), _case(orientation, l, ligne, i_e + 1)
        if f_e == 0.0 or f_e == 1.0:
            return a if f_e == 0.0 else b
        return 1.0 / _melange(1.0 / a, 1.0 / b, f_e)

    def r_epaisseur(l):
        r = [_melange(r_ligne(l, bas), r_ligne(l, haut), f_dt)
             for _t, bas, haut, _m in _COLONNES_T[i_t:i_t + 2]]
        return _melange(r[0], r[1], f_t)

    i_l, f_l = _entre(EPAISSEURS_MM, max(l_mm, EPAISSEURS_MM[0]))
    if f_l == 0.0:
        return r_epaisseur(EPAISSEURS_MM[i_l])
    return _melange(r_epaisseur(EPAISSEURS_MM[i_l]),
                    r_epaisseur(EPAISSEURS_MM[i_l + 1]), f_l)
