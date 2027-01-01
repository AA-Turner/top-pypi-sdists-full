# -*- coding: utf-8 -*-
"""Nusselt moyen en tube et en espace annulaire, VDI Heat Atlas 2010, ch. G1 et G2.

Briques pour calculer ``UA`` depuis la GÉOMÉTRIE d'un échangeur (tube simple,
double tube) au lieu de l'imposer (premier piège ouvert de ``CLAUDE.md``).
Ces formes du VDI (terme d'entrée (d/l)^(2/3), interpolation de transition de
Gnielinski, facteur F_ann des espaces annulaires) n'existent pas dans ``ht`` :
exception légitime de l'invariant n°6 (vérifié dans ``ht`` 1.2.0).

SOURCE : VDI Heat Atlas, 2e éd., Springer 2010 (`vdi_heat_atlas_2010`) :
* G1 « Heat Transfer in Pipe Flow » p. 694-698 : laminaire à paroi isotherme
  (éq. 4, 5, 11, 12), turbulent (éq. 26, 27), transition (éq. 29-33, 37),
  propriétés variables des liquides (éq. 40) ;
* G2 « Concentric Annular and Parallel Plate Ducts » p. 702-705 : laminaire
  (éq. 3-9, 12, 13), turbulent (éq. 14-20), propriétés (éq. 21), transition
  (éq. 24-40).

Propriétés évaluées à la température moyenne T_m = (T_e + T_s)/2 (G1 § 3.1.3,
G2 § 3). Hors du domaine des équations : ``VDIRangeError`` (jamais un chiffre
extrapolé en silence).

ÉCART DE LA SOURCE, DOCUMENTÉ : les éq. 31 et 32 de G2 (terme turbulent de la
transition) écrivent Re* et k1 « à 2 300 », alors que l'exemple résolu du même
chapitre (p. 706, cas c) les évalue à Re = 10^4 (k1 = 1,156 ; Re* = 6 719,15 ;
ξ_ann = 0,03443), comme le fait G1 éq. 37 pour le tube. C'est la lecture de
l'EXEMPLE qui est retenue : elle seule le redonne (Nu_turb = 108,80).

VALIDATION (test/HeatTransfer/test_pipe_flow_vdi.py, 2026-12-02)
--------------------------------------------------------------
* G1 § 5, Table 1 p. 698 (eau, d 10 mm, l 1 m, 2e itération) : Nu_lam,2300
  8,503 et Nu_turb,10^4 81,86 retrouvés à l'impression près ; Nu 47,19 pour
  47,16 et Nu corrigé 53,28 pour 53,25 (la table arrondit γ à 0,527) ;
* G2 § 7, Table 2 p. 706 (décane, a = 0,5, cas a laminaire, l = 18,8 m) :
  Nu 7,44 retrouvé ; Table 4 (cas c) : Nu_lam,2300 8,48 retrouvé.
* ÉCART DE L'EXEMPLE, DOCUMENTÉ, NON CORRIGÉ : terme turbulent (éq. 14/30).
  Toutes les grandeurs intermédiaires imprimées sont retrouvées (cas b :
  k1 1,1051, Re* 15 481,59, ξ_ann 0,02740, F_ann 0,8438, K 1,069 ; cas c :
  k1 1,156, Re* 6 719,15, ξ_ann 0,03443), mais la valeur FINALE imprimée est
  plus haute que l'équation appliquée à ces mêmes grandeurs : cas b 238,81
  pour 226,65 calculés (+5,4 %), cas c 108,80 pour 104,56 (+4,1 %), d'où Nu
  41,23 pour 39,87 (+3,4 %). L'écart n'est ni constant ni expliqué par un
  terme isolé (vérifié : ξ du tube, absence de K, longueur) ; l'équation telle
  qu'imprimée est conservée.
"""
from __future__ import annotations

import math

from ThermodynamicCycles.References import cite

CITATION_G1 = cite('vdi_heat_atlas_2010', chapter='G1', page='694-698',
                   note='eq. 4-5, 11-12, 26-33, 37, 40')
CITATION_G2 = cite('vdi_heat_atlas_2010', chapter='G2', page='702-707',
                   note='eq. 3-9, 12-21, 24-40 ; exemple § 7')

RE_LAM, RE_TURB = 2300.0, 1.0e4


class VDIRangeError(ValueError):
    """Point hors du domaine de validité des équations du VDI."""


def _xi(Re):
    """Coefficient de frottement d'un tube lisse, G1 éq. 27."""
    return (1.8 * math.log10(Re) - 1.5) ** -2


def _gnielinski(Re, Pr, d_l, xi, k1=1.0, facteur=1.0):
    """Forme de Gnielinski à terme d'entrée (G1 éq. 26 ; G2 éq. 14)."""
    return ((xi / 8.0) * Re * Pr / (k1 + 12.7 * math.sqrt(xi / 8.0) * (Pr ** (2.0 / 3.0) - 1.0))
            * (1.0 + d_l ** (2.0 / 3.0)) * facteur)


def _lam_tube_T(Re, Pr, d_l):
    """Laminaire, paroi isotherme, développement simultané : G1 éq. 12."""
    nu1 = 3.66
    nu2 = 1.615 * (Re * Pr * d_l) ** (1.0 / 3.0)
    nu3 = (2.0 / (1.0 + 22.0 * Pr)) ** (1.0 / 6.0) * (Re * Pr * d_l) ** 0.5
    return (nu1 ** 3 + 0.7 ** 3 + (nu2 - 0.7) ** 3 + nu3 ** 3) ** (1.0 / 3.0)


def _check(Re, Pr, d_l, pr_min, pr_max):
    if Re <= 0 or Pr <= 0 or d_l <= 0:
        raise VDIRangeError("Re, Pr et d/l doivent être > 0")
    if not pr_min <= Pr <= pr_max:
        raise VDIRangeError("Pr = %.4g hors de [%g ; %g] (VDI)" % (Pr, pr_min, pr_max))
    if d_l > 1.0:
        raise VDIRangeError("d/l = %.4g > 1 (VDI)" % d_l)
    if Re > 1.0e6:
        raise VDIRangeError("Re = %.4g > 10^6 (VDI)" % Re)


def nu_tube(Re, Pr, d_l, Pr_w=None):
    """Nusselt moyen d'un tube circulaire à PAROI ISOTHERME (G1).

    Re <= 2 300 : éq. 12 ; Re >= 10^4 : éq. 26-27 ; entre les deux : éq. 29-33
    et 37. ``Pr_w`` (liquide) : correction (Pr/Pr_w)^0,11, éq. 40 (domaine
    0,1 < Pr/Pr_w < 10)."""
    _check(Re, Pr, d_l, 0.1, 1000.0)
    if Re <= RE_LAM:
        nu = _lam_tube_T(Re, Pr, d_l)
    elif Re >= RE_TURB:
        nu = _gnielinski(Re, Pr, d_l, _xi(Re))
    else:
        gamma = (Re - RE_LAM) / (RE_TURB - RE_LAM)                 # éq. 30
        nu_lam = _lam_tube_T(RE_LAM, Pr, d_l)                      # éq. 31-33
        nu_turb = _gnielinski(RE_TURB, Pr, d_l, 0.0308)            # éq. 37
        nu = (1.0 - gamma) * nu_lam + gamma * nu_turb              # éq. 29
    return nu * _correction_liquide(Pr, Pr_w)


def _correction_liquide(Pr, Pr_w):
    if Pr_w is None:
        return 1.0
    r = Pr / Pr_w
    if not 0.1 < r < 10.0:
        raise VDIRangeError("Pr/Pr_w = %.4g hors de ]0,1 ; 10[ (G1 éq. 40)" % r)
    return r ** 0.11


#: (Nu_1, f_g, F_ann) des trois conditions aux limites de G2 (Fig. 1).
def _g2_lois(a, paroi):
    if paroi == 'interieure':
        return 3.66 + 1.2 * a ** -0.8, 1.615 * (1.0 + 0.14 * a ** -0.5), 0.75 * a ** -0.17
    if paroi == 'exterieure':
        return 3.66 + 1.2 * a ** 0.5, 1.615 * (1.0 + 0.14 * a ** (1.0 / 3.0)), 0.9 - 0.15 * a ** 0.6
    if paroi == 'deux':
        return (3.66 + (4.0 - 0.102 / (a + 0.02)) * a ** 0.04,
                1.615 * (1.0 + 0.14 * a ** 0.1),
                (0.75 * a ** -0.17 + (0.9 - 0.15 * a ** 0.6)) / (1.0 + a))
    raise VDIRangeError("paroi chauffée %r : 'interieure', 'exterieure' ou 'deux'" % (paroi,))


def _g2_lam(Re, Pr, a, dh_l, paroi):
    nu1, fg, _ = _g2_lois(a, paroi)
    nu2 = fg * (Re * Pr * dh_l) ** (1.0 / 3.0)                                  # éq. 6
    nu3 = (2.0 / (1.0 + 22.0 * Pr)) ** (1.0 / 6.0) * (Re * Pr * dh_l) ** 0.5    # éq. 12
    return (nu1 ** 3 + nu2 ** 3 + nu3 ** 3) ** (1.0 / 3.0)                       # éq. 13


def _g2_turb(Re, Pr, a, dh_l, paroi):
    _, _, f_ann = _g2_lois(a, paroi)
    k1 = 1.07 + 900.0 / Re - 0.63 / (1.0 + 10.0 * Pr)                           # éq. 15
    re_star = Re * ((1.0 + a * a) * math.log(a) + (1.0 - a * a)) / ((1.0 - a) ** 2 * math.log(a))  # éq. 17
    xi = (1.8 * math.log10(re_star) - 1.5) ** -2                                # éq. 16
    return _gnielinski(Re, Pr, dh_l, xi, k1=k1, facteur=f_ann)                  # éq. 14, 18-20


def nu_annulus(Re, Pr, a, dh_l, paroi='interieure', Pr_w=None):
    """Nusselt moyen d'un espace annulaire concentrique (G2), Nu = α d_h / λ,
    d_h = d_o - d_i, a = d_i / d_o. ``paroi`` : tube chauffé (Fig. 1 : 1
    intérieure, 2 extérieure, 3 les deux à même température).

    Re <= 2 300 : éq. 13 ; Re >= 10^4 : éq. 14 ; transition : éq. 24 (voir
    l'écart documenté des éq. 31-32). ``Pr_w`` : correction K, éq. 21."""
    _check(Re, Pr, dh_l, 0.6, 1000.0)
    if not 0.0 < a < 1.0:
        raise VDIRangeError("a = d_i/d_o = %.4g hors de ]0 ; 1[" % a)
    if Re <= RE_LAM:
        nu = _g2_lam(Re, Pr, a, dh_l, paroi)
    elif Re >= RE_TURB:
        nu = _g2_turb(Re, Pr, a, dh_l, paroi)
    else:
        gamma = (Re - RE_LAM) / (RE_TURB - RE_LAM)                               # éq. 25
        nu = ((1.0 - gamma) * _g2_lam(RE_LAM, Pr, a, dh_l, paroi)
              + gamma * _g2_turb(RE_TURB, Pr, a, dh_l, paroi))                   # éq. 24
    return nu * _correction_liquide(Pr, Pr_w)
