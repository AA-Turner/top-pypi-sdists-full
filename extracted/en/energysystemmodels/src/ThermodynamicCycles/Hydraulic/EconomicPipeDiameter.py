# -*- coding: utf-8 -*-
"""Diametre ECONOMIQUE d'une conduite en ecoulement turbulent : celui qui
minimise le cout annuel total = annuite d'investissement + energie de pompage.

Modele de Genic et al., tel que publie par Al-Malah, *Aspen Plus: Chemical
Engineering Applications*, Wiley 2017, ch. 9 p. 251-252, eq. (9.1) a (9.5) :

    C_F = X D^x L (1 + F)(a + b)                              eq. 9.1
    C_O = 8 Y C_en (1 + J) xi L m^3 / (pi^2 E D^5 rho^2)      eq. 9.3
    xi  = M (eps / D)^m                                        (frottement)
    C_T = C_F + C_O                                            eq. 9.5

D diametre interieur (m), L longueur (m), m debit massique (kg/s), rho masse
volumique (kg/m3), eps rugosite absolue (m).

ERREUR D'UNITES DU LIVRE, MESUREE ET CORRIGEE PAR DEFAUT
--------------------------------------------------------
La puissance de pompage de l'eq. 9.3 est en W et C_en en $/kWh : il manque
1e-3. La constante de l'eq. 9.4, 168,71, vaut exactement
8 Y C_en (1+J) M / (pi^2 E) SANS ce facteur, et le code Fortran d'Aspen
(Fig. 9.12) la reprend : le cout d'exploitation publie est 1 000 fois trop
grand. Contre-verification physique (Colebrook, `fluids`) au diametre
d'Aspen : 0,16 m/s, 2,86 kPa sur 2 km, 57 W de pompage, 36 $/an -- et non
~21 000 $/an. Par defaut le facteur 1e-3 est applique ; l'optimum du cas du
livre tombe alors a 102 mm (1,23 m/s, la vitesse economique usuelle de l'eau).
`convention_eq_9_4=True` rend l'equation telle qu'imprimee (reproduction
d'Aspen).

AUCUN COEFFICIENT PAR DEFAUT dans les fonctions : prix, taux et rendement sont
des donnees du projet. Le jeu publie par Al-Malah (prix 2015, acier au
carbone) est disponible, cite, dans `COEFFICIENTS_AL_MALAH_2015`.
SOURCE PRIMAIRE NON DETENUE : l'article de Genic et al. n'est pas dans la
bibliotheque ; les valeurs sont prises chez Al-Malah, qui les cite.

VALIDATION
----------
Al-Malah 2017 ch. 9, Fig. 9.15-9.16 p. 260 (optimiseur « Complex » d'Aspen
Plus) : eau 36 000 kg/h a 25 C, L = 2 000 m, acier au carbone (rugosite
d'Aspen 4,572e-5 m) : D optimal 283,4 mm, 92 729 $/an.
`test/Hydraulic/test_economic_pipe_diameter.py`, avec `convention_eq_9_4=True` :
285,02 mm (+0,57 %) et 92 744 $/an (+0,016 %) ; au diametre d'Aspen le cout ne differe que de
12 $/an : la vallee est plate, l'ecart sur D est celui de l'arret de la
methode « Complex » (tolerance non publiee), pas du modele.
"""

from __future__ import annotations

import math

from scipy.optimize import minimize_scalar

from ThermodynamicCycles.References import registry as _refs

CITATION = _refs.cite(
    'al_malah_2017', chapter='9', page='251-252',
    note="modele de Genic et al., eq. 9.1 a 9.5 (source primaire non detenue)",
)

#: Valeurs publiees par Al-Malah (2017) p. 251-252, prix 2015, acier au carbone.
COEFFICIENTS_AL_MALAH_2015 = {
    "X": 153.2,          # $/m^(1+x) : 124,6 x 1,03^(2015-2008)
    "x": 1.472,
    "F": 6.5,            # vannes, raccords, montage
    "a": 0.1,            # annuite (amortissement)
    "b": 0.1,            # maintenance
    "Y": 8760.0,         # h/an
    "C_en": 0.072,       # $/kWh
    "J": 0.5,            # pertes singulieres / frottement
    "E": 0.5,            # rendement global de pompage
    "M": 0.11,           # xi = M (eps/D)^m
    "m": 0.25,
}

_CLES = tuple(COEFFICIENTS_AL_MALAH_2015)


def _verifier(c):
    manquants = [k for k in _CLES if k not in c]
    if manquants:
        raise ValueError("Diametre economique : coefficients manquants %s "
                         "(aucun defaut ; jeu publie : COEFFICIENTS_AL_MALAH_2015)."
                         % ", ".join(manquants))
    for k in ("X", "Y", "C_en", "E", "M"):
        if not c[k] > 0:
            raise ValueError("Diametre economique : %s doit etre > 0, recu %r." % (k, c[k]))


def annual_costs(D, L, mass_flow, rho, roughness, coefficients, convention_eq_9_4=False):
    """(C_F, C_O, C_T) en unite monetaire par an au diametre interieur D (m).

    ``convention_eq_9_4=True`` : sans la conversion W -> kW, comme l'eq. 9.4
    du livre et Aspen (erreur d'unites documentee en tete de module)."""
    c = dict(coefficients)
    _verifier(c)
    if not (D > 0 and L > 0 and mass_flow > 0 and rho > 0 and roughness >= 0):
        raise ValueError("Diametre economique : D, L, debit et rho > 0, rugosite >= 0.")
    C_F = c["X"] * D ** c["x"] * L * (1 + c["F"]) * (c["a"] + c["b"])
    xi = c["M"] * (roughness / D) ** c["m"]
    k_kW = 1.0 if convention_eq_9_4 else 1e-3
    C_O = (8 * c["Y"] * c["C_en"] * k_kW * (1 + c["J"]) * xi * L * mass_flow ** 3
           / (math.pi ** 2 * c["E"] * D ** 5 * rho ** 2))
    return C_F, C_O, C_F + C_O


def optimum_diameter(L, mass_flow, rho, roughness, coefficients, D_min, D_max, xtol=1e-9,
                     convention_eq_9_4=False):
    """Diametre interieur (m) minimisant C_T sur [D_min, D_max], et le cout.

    Refuse un minimum colle a une borne : l'intervalle ne contient alors pas
    l'optimum, et le rendre serait une approximation silencieuse."""
    if not 0 < D_min < D_max:
        raise ValueError("Diametre economique : 0 < D_min < D_max.")
    r = minimize_scalar(lambda D: annual_costs(D, L, mass_flow, rho, roughness,
                                               coefficients, convention_eq_9_4)[2],
                        bounds=(D_min, D_max), method="bounded",
                        options={"xatol": xtol})
    marge = 1e-6 * (D_max - D_min)
    if r.x - D_min < marge or D_max - r.x < marge:
        raise ValueError("Diametre economique : le minimum est sur une borne "
                         "(%.4g m) ; elargir [D_min, D_max]." % r.x)
    return r.x, r.fun
