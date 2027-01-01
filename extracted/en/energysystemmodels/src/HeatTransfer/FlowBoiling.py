# -*- coding: utf-8 -*-
"""Ébullition convective saturée dans un tube : coefficient d'échange local.

Deux corrélations générales, écrites telles que publiées, et l'ébullition
nucléée en vase déléguée à ``ht`` :

* **Gungor & Winterton (1986)**, Int. J. Heat Mass Transfer 29(3) 351-358,
  équations finales p.354 :
      h_TP = E h_l + S h_pool                                    (2)
      h_l  = 0,023 Re_l^0,8 Pr_l^0,4 k_l / d                     (3)
      X_tt = ((1-x)/x)^0,9 (rho_v/rho_l)^0,5 (mu_l/mu_v)^0,1      (4)
      h_pool = Cooper, rugosité 1 µm                              (8)
      E = 1 + 24 000 Bo^1,16 + 1,37 (1/X_tt)^0,86                 (9)
      S = 1 / (1 + 1,15e-6 E² Re_l^1,17)                          (10)
  Tube horizontal et Fr_l < 0,05 : E × Fr_l^(0,1 - 2 Fr_l) (11),
  S × Fr_l^0,5 (12), avec Fr_l = G² / (rho_l² g d).
* **Kandlikar (1990)**, J. Heat Transfer 112(1) 219-228, eq. (4)-(5)
  p.223, Tables 3 et 4 p.223-224 :
      h_TP / h_l = C1 Co^C2 (25 Fr_lo)^C5 + C3 Bo^C4 F_fl
  deux jeux de constantes (régions convective et nucléée) ; on retient le
  PLUS GRAND des deux coefficients. C5 = 0 en tube vertical et en tube
  horizontal à Fr_lo >= 0,04. F_fl n'est tabulé que pour 10 fluides
  (Table 4) : pour un autre fluide, il doit être fourni.
* **Cooper (1984)**, Advances in Heat Transfer 16, p.204 :
      h = 55 p_r^(0,12 - 0,2 log10 R_p) (-log10 p_r)^-0,55 M^-0,5 q^0,67
  (R_p en µm) ; délégué à ``ht.boiling_nucleic.Cooper``, vérifié contre la
  formule de l'article (test). Le facteur 1,7 des cylindres de cuivre
  horizontaux n'est PAS appliqué (Gungor & Winterton ne l'emploient pas).

Définitions communes : Re_l = G (1-x) d / mu_l (liquide seul), Pr_l du
liquide saturé, Bo = q / (G h_lv), Co = ((1-x)/x)^0,8 (rho_v/rho_l)^0,5
(nombre de convection de Shah, repris par Kandlikar), Fr_lo = G²/(rho_l² g d).
Propriétés à saturation par CoolProp à la pression donnée.

VALIDATION : aucun des deux articles ne publie de point chiffré isolé (ils
donnent des écarts moyens à des banques de données : 21,4 % et 15,9 %).
Les équations sont vérifiées terme à terme, la délégation à ``ht`` est
contrôlée contre l'article de Cooper, et les deux corrélations,
indépendantes, sont confrontées entre elles (test).
"""

import math
from functools import lru_cache

from CoolProp.CoolProp import PropsSI

from ThermodynamicCycles.References import cite

CITATION_GW = cite('gungor_winterton_1986', page='354',
                   note="eq. (2), (3), (4), (8) a (12)")
CITATION_KANDLIKAR = cite('kandlikar_1990', page='223-224',
                          note="eq. (4)-(5), Tables 3 et 4")
CITATION_KIM_MUDAWAR = cite('kim_mudawar_2013', page='7, 11-12',
                            note='Table 4, eq. 8a-8c, 9 ; base de 10 805 points pre-dryout')
CITATION_COOPER = cite('cooper_1984', page='204',
                       note="h = 55 pr^(0,12-0,2 log Rp) (-log pr)^-0,55 M^-0,5 q^0,67")

G_ACCEL = 9.80665

#: Kandlikar (1990) Table 3 : (C1, C2, C3, C4, C5), régions convective et nucléée.
KANDLIKAR_CONSTANTS = {
    'convective': (1.1360, -0.9, 667.2, 0.7, 0.3),
    'nucleate': (0.6683, -0.2, 1058.0, 0.7, 0.3),
}
#: Kandlikar (1990) Table 4 : facteur fluide-surface F_fl (noms CoolProp).
KANDLIKAR_FFL = {
    'Water': 1.00, 'R11': 1.30, 'R12': 1.50, 'R13B1': 1.31, 'R22': 2.20,
    'R113': 1.30, 'R114': 1.24, 'R152A': 1.10, 'Nitrogen': 4.70, 'Neon': 3.50,
}


@lru_cache(maxsize=4096)
def _props_sat(name, P, Q, fluid):
    """PropsSI mis en cache (déterministe : valeurs identiques au bit près).
    Les corrélations locales sont appelées des milliers de fois au même
    P de saturation par les échangeurs segmentés."""
    if P is None:
        return float(PropsSI(name, fluid))
    return float(PropsSI(name, 'P', P, 'Q', Q, fluid))


class SaturationProperties:
    """Propriétés du liquide et de la vapeur saturés à P (CoolProp)."""

    def __init__(self, fluid, P):
        self.fluid, self.P = fluid, float(P)
        q = lambda name, Q: _props_sat(name, self.P, Q, fluid)
        self.T_sat = q('T', 0)
        self.rho_l, self.rho_v = q('D', 0), q('D', 1)
        self.mu_l, self.mu_v = q('V', 0), q('V', 1)
        self.k_l = q('L', 0)
        self.cp_l = q('C', 0)
        self.h_lv = q('H', 1) - q('H', 0)
        self.Pr_l = self.cp_l * self.mu_l / self.k_l
        self.P_crit = _props_sat('Pcrit', None, None, fluid)
        self.M_g_mol = _props_sat('M', None, None, fluid) * 1000.0


def _check(x, G, d, q):
    if not 0.0 < x < 1.0:
        raise ValueError("titre x = %r hors de ]0, 1[ : ebullition saturee seulement" % x)
    if G <= 0 or d <= 0:
        raise ValueError("flux massique et diametre doivent etre > 0")
    if q is None or q <= 0:
        raise ValueError("densite de flux q (W/m2) > 0 requise")


def liquid_only_dittus_boelter(props, G, x, d):
    """h_l = 0,023 Re_l^0,8 Pr_l^0,4 k_l/d, liquide seul (GW eq. 3 ; Kandlikar eq. 5)."""
    Re_l = G * (1.0 - x) * d / props.mu_l
    return 0.023 * Re_l ** 0.8 * props.Pr_l ** 0.4 * props.k_l / d, Re_l


def martinelli_xtt(props, x):
    """X_tt (Gungor & Winterton eq. 4)."""
    return (((1.0 - x) / x) ** 0.9 * (props.rho_v / props.rho_l) ** 0.5
            * (props.mu_l / props.mu_v) ** 0.1)


def cooper_pool_boiling(props, q, Rp_um=1.0):
    """Ébullition nucléée en vase, Cooper (1984) p.204, via ``ht``.

    ``ht.boiling_nucleic.Cooper`` prend la rugosité en mètres."""
    from ht.boiling_nucleic import Cooper
    return float(Cooper(P=props.P, Pc=props.P_crit, MW=props.M_g_mol, q=q,
                        Rp=Rp_um * 1e-6))


def gungor_winterton_1986(fluid, P, G, x, d, q, horizontal=True):
    """Coefficient d'ébullition saturée h_TP (W/m²K), Gungor & Winterton (1986).

    fluid : nom CoolProp ; P : pression de saturation (Pa) ; G : flux
    massique (kg/m²s) ; x : titre ; d : diamètre (m) ; q : densité de flux
    (W/m²) ; horizontal : tube horizontal (correction de Froude si
    Fr_l < 0,05). Rend un dict (h_TP et termes)."""
    _check(x, G, d, q)
    props = SaturationProperties(fluid, P)
    h_l, Re_l = liquid_only_dittus_boelter(props, G, x, d)
    Xtt = martinelli_xtt(props, x)
    Bo = q / (G * props.h_lv)
    E = 1.0 + 24000.0 * Bo ** 1.16 + 1.37 * (1.0 / Xtt) ** 0.86
    S = 1.0 / (1.0 + 1.15e-6 * E * E * Re_l ** 1.17)
    Fr_l = G * G / (props.rho_l ** 2 * G_ACCEL * d)
    E2 = S2 = 1.0
    if horizontal and Fr_l < 0.05:
        E2 = Fr_l ** (0.1 - 2.0 * Fr_l)
        S2 = Fr_l ** 0.5
    h_pool = cooper_pool_boiling(props, q, Rp_um=1.0)
    h = E * E2 * h_l + S * S2 * h_pool
    return {'h': h, 'h_l': h_l, 'h_pool': h_pool, 'E': E * E2, 'S': S * S2,
            'Re_l': Re_l, 'Xtt': Xtt, 'Bo': Bo, 'Fr_l': Fr_l,
            'citations': [CITATION_GW, CITATION_COOPER]}


def kandlikar_1990(fluid, P, G, x, d, q, horizontal=True, F_fl=None):
    """Coefficient d'ébullition saturée h_TP (W/m²K), Kandlikar (1990).

    F_fl : facteur fluide-surface ; lu dans la Table 4 si le fluide y
    figure, sinon OBLIGATOIRE (aucune valeur par défaut). Rend un dict avec
    la région retenue ('convective' ou 'nucleate')."""
    _check(x, G, d, q)
    if F_fl is None:
        if fluid not in KANDLIKAR_FFL:
            raise ValueError(
                "Kandlikar (1990) : F_fl n'est tabule (Table 4) que pour %s ; "
                "fournir F_fl pour %r." % (", ".join(sorted(KANDLIKAR_FFL)), fluid))
        F_fl = KANDLIKAR_FFL[fluid]
    props = SaturationProperties(fluid, P)
    h_l, Re_l = liquid_only_dittus_boelter(props, G, x, d)
    Co = ((1.0 - x) / x) ** 0.8 * (props.rho_v / props.rho_l) ** 0.5
    Bo = q / (G * props.h_lv)
    Fr_lo = G * G / (props.rho_l ** 2 * G_ACCEL * d)
    use_froude = horizontal and Fr_lo < 0.04
    ratios = {}
    for region, (C1, C2, C3, C4, C5) in KANDLIKAR_CONSTANTS.items():
        froude = (25.0 * Fr_lo) ** C5 if use_froude else 1.0
        ratios[region] = C1 * Co ** C2 * froude + C3 * Bo ** C4 * F_fl
    region = max(ratios, key=ratios.get)
    return {'h': ratios[region] * h_l, 'h_l': h_l, 'region': region,
            'Co': Co, 'Bo': Bo, 'Fr_lo': Fr_lo, 'Re_l': Re_l, 'F_fl': F_fl,
            'citations': [CITATION_KANDLIKAR]}


#: Domaine de la base de Kim & Mudawar (2013), résumé p. 1 : 18 fluides.
KIM_MUDAWAR_DOMAINE = dict(Dh=(0.19e-3, 6.5e-3), G=(19.0, 1608.0), Re_fo=(57.0, 49820.0),
                           P_R=(0.005, 0.69))


class KimMudawarRangeError(ValueError):
    """Point hors de la base de données de Kim & Mudawar (2013)."""


def kim_mudawar_2013(fluid, P, G, x, Dh, q_H, P_H_over_P_F=1.0):
    """Ébullition saturée AVANT assèchement en mini/micro-canaux, Kim & Mudawar
    (2013) Table 4 p. 7 / éq. 8a-8c p. 11-12 :

        h_tp = (h_nb² + h_cb²)^0,5
        h_nb = [2345 (Bo P_H/P_F)^0,70 P_R^0,38 (1 − x)^-0,51] h_f
        h_cb = [5,2 (Bo P_H/P_F)^0,08 We_fo^-0,54 + 3,5 (1/X_tt)^0,94 (ρ_g/ρ_f)^0,25] h_f

    h_f = 0,023 Re_f^0,8 Pr_f^0,4 k_f/D_h (``liquid_only_dittus_boelter`` réutilisé),
    Bo = q_H/(G h_fg) (éq. 9, flux moyenné sur le périmètre CHAUFFÉ), X_tt
    (``martinelli_xtt`` réutilisé), We_fo = G² D_h/(ρ_f σ), P_R = P/P_crit.
    ``P_H_over_P_F`` : périmètre chauffé / mouillé (1 = chauffage sur tout le
    périmètre). L'exposant de We_fo est NÉGATIF (éq. 8c ; le signe est perdu
    dans le texte extrait du Table 4). Hors du domaine de la base (D_h, G,
    Re_fo, P_R) : ``KimMudawarRangeError``. Précision annoncée : écart absolu
    moyen 20,3 % sur 10 805 points (p. 12)."""
    _check(x, G, Dh, q_H)
    props = SaturationProperties(fluid, P)
    sigma = float(PropsSI('I', 'P', props.P, 'Q', 0, fluid))
    Re_fo = G * Dh / props.mu_l
    P_R = props.P / props.P_crit
    for nom, v in (('Dh', Dh), ('G', G), ('Re_fo', Re_fo), ('P_R', P_R)):
        lo, hi = KIM_MUDAWAR_DOMAINE[nom]
        if not lo <= v <= hi:
            raise KimMudawarRangeError("%s = %.4g hors de la base [%g ; %g] (Kim & Mudawar 2013)"
                                       % (nom, v, lo, hi))
    h_f, _ = liquid_only_dittus_boelter(props, G, x, Dh)
    Bo = q_H / (G * props.h_lv)
    We_fo = G * G * Dh / (props.rho_l * sigma)
    Xtt = martinelli_xtt(props, x)
    h_nb = 2345.0 * (Bo * P_H_over_P_F) ** 0.70 * P_R ** 0.38 * (1.0 - x) ** -0.51 * h_f
    h_cb = (5.2 * (Bo * P_H_over_P_F) ** 0.08 * We_fo ** -0.54
            + 3.5 * (1.0 / Xtt) ** 0.94 * (props.rho_v / props.rho_l) ** 0.25) * h_f
    return (h_nb ** 2 + h_cb ** 2) ** 0.5
