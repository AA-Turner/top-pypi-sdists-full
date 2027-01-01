# -*- coding: utf-8 -*-
"""Condensation en film à l'intérieur d'un tube lisse : coefficient local.

Quatre corrélations, écrites telles que publiées. Propriétés à saturation
par CoolProp (``FlowBoiling.SaturationProperties``).

* **Shah (1979)**, Int. J. Heat Mass Transfer 22(4) 547-556, eq. (8) p.548 :
      h_TP = h_LT [(1-x)^0,8 + 3,8 x^0,76 (1-x)^0,04 / p_r^0,38]
  h_LT = Dittus-Boelter, tout le débit en liquide (Re_LT = G d / mu_l).
  Délégué à ``ht.condensation.Shah`` (contrôlé contre l'équation, test).
  Domaine RECOMMANDÉ, Table 2 p.550 : d 7-40 mm, p_r 0,002-0,44,
  Re_LT >= 350, vitesse vapeur nominale V_GT = G/rho_v 3-300 m/s,
  Pr_l > 0,5.
* **Shah (2009)**, HVAC&R Research 15(5) 889-913, eq. (4) à (12) p.890-892 :
      J_g = x G / [g d rho_v (rho_l - rho_v)]^0,5                    (6)
      Z   = (1/x - 1)^0,8 p_r^0,4                       (Shah 1979, eq. 6)
      h_I = h_LT (mu_l / 14 mu_v)^n [(1-x)^0,8 + 3,8 x^0,76 (1-x)^0,04 / p_r^0,38]
            n = 0,0058 + 0,557 p_r                                   (8a-b)
      h_Nu = 1,32 Re_LS^(-1/3) [rho_l (rho_l - rho_v) g k_l³ / mu_l²]^(1/3)  (9)
  Tube horizontal : régime I si J_g >= 0,98 (Z + 0,263)^-0,62 (7), sinon
  régime II ; le régime II n'est recommandé qu'à Re_GT > 35 000 (p.892).
  Tube vertical (ou incliné vers le bas de 15° et plus, p.893) : régime I
  si J_g >= 1/(2,4 Z + 0,73) (4) ; régime III si
  J_g <= 0,89 - 0,93 exp(-0,087 Z^-1,17) (5) ; sinon régime II.
  h_TP = h_I (I, eq. 10) ; h_I + h_Nu (II, eq. 11) ; h_Nu (III, eq. 12).
  L'écoulement ascendant n'est PAS couvert (« except upward flow », p.892).
* **Cavallini et al. (2006)**, Heat Transfer Eng. 27(8) 31-38, eq. (1)-(5)
  p.33, tube HORIZONTAL :
      J_G^T = {[7,5 / (4,3 X_tt^1,111 + 1)]^-3 + C_T^-3}^(-1/3)       (1)
      C_T = 1,6 (hydrocarbures), 2,6 (autres fluides)
      alpha_A = alpha_LO [1 + 1,128 x^0,8170 (rho_l/rho_v)^0,3685
                (mu_l/mu_v)^0,2363 (1 - mu_v/mu_l)^2,144 Pr_l^-0,100]  (2)
      alpha_D = [alpha_A (J_G^T/J_G)^0,8 - alpha_STRAT] (J_G/J_G^T)
                + alpha_STRAT                                         (3)
      alpha_LO = 0,023 Re_LO^0,8 Pr_l^0,4 k_l / d                     (4)
      alpha_STRAT = 0,725 {1 + 0,741 [(1-x)/x]^0,3321}^-1
                [k_l³ rho_l (rho_l - rho_v) g h_lv / (mu_l d DeltaT)]^0,25
                + (1 - x^0,087) alpha_LO                              (5)
  J_G > J_G^T : régime indépendant de DeltaT (alpha_A), sinon dépendant
  (alpha_D, DeltaT = T_sat - T_paroi OBLIGATOIRE). « À appliquer avec
  prudence » à p_r >= 0,8 (p.34).
* **Dobson & Chato (1998)**, J. Heat Transfer 120(1) 193-213, tube
  HORIZONTAL, recommandations p.210 : G >= 500 kg/m²s, ou Fr_so > 20 →
  annulaire, eq. (32) p.209 :
      Nu = 0,023 Re_l^0,8 Pr_l^0,4 [1 + 2,22 / X_tt^0,89]
  sinon ondulé, eq. (33)-(37) p.209 (DeltaT OBLIGATOIRE) :
      Nu = 0,23 Re_vo^0,12 / (1 + 1,11 X_tt^0,58) [Ga Pr_l / Ja_l]^0,25
           + (1 - theta_l/pi) Nu_forced
      Nu_forced = 0,0195 Re_l^0,8 Pr_l^0,4 phi_l(X_tt),
      phi_l = (1,376 + c1 / X_tt^c2)^0,5 ;
      Fr_l <= 0,7 : c1 = 4,172 + 5,48 Fr_l - 1,564 Fr_l², c2 = 1,773 - 0,169 Fr_l
      Fr_l > 0,7  : c1 = 7,242, c2 = 1,655
      1 - theta_l/pi = arccos(2 alpha - 1)/pi (39), alpha de Zivi (13) p.196 :
      alpha = [1 + (1-x)/x (rho_v/rho_l)^(2/3)]^-1
  Fr_so de Soliman, eq. (4a)-(4b) p.195 :
      Fr_so = 0,025 Re_l^1,59 [(1 + 1,09 X_tt^0,039)/X_tt]^1,5 / Ga^0,5  (Re_l <= 1250)
      Fr_so = 1,26  Re_l^1,04 [(1 + 1,09 X_tt^0,039)/X_tt]^1,5 / Ga^0,5  (Re_l > 1250)
  Re_l = G (1-x) d / mu_l, Re_vo = G d / mu_v, Ga = g rho_l (rho_l-rho_v) d³/mu_l²,
  Ja_l = cp_l DeltaT / h_lv, Fr_l = G² / (rho_l² g d).

X_tt = ((1-x)/x)^0,9 (rho_v/rho_l)^0,5 (mu_l/mu_v)^0,1 pour les trois
corrélations qui l'emploient (définitions identiques).

DOMAINE : un cas hors du domaine recommandé n'est PAS refusé en silence ni
corrigé : il est listé dans ``hors_domaine``. Les situations SANS méthode
publiée (Shah 2009 : écoulement ascendant, régime II horizontal à
Re_GT <= 35 000 ; Cavallini et Dobson : régime dépendant de DeltaT sans
DeltaT) lèvent une erreur.

VALIDATION : les articles ne publient pas de points chiffrés isolés, mais
la figure 11 de Cavallini (2006) trace le modèle pour R-134a, 40 °C,
d = 8 mm, DeltaT = 4 K, G = 50 à 800 kg/m²s : relue sur l'image de la
page et comparée (test). Les corrélations indépendantes sont aussi
confrontées entre elles en écoulement annulaire (test).
"""

import math

from ThermodynamicCycles.References import cite

from HeatTransfer.FlowBoiling import G_ACCEL, SaturationProperties, martinelli_xtt

CITATION_SHAH_1979 = cite('shah_1979', page='548, 550',
                          note="eq. (8) ; domaine recommande Table 2")
CITATION_SHAH_2009 = cite('shah_2009', page='890-893', note="eq. (4) a (12)")
CITATION_CAVALLINI = cite('cavallini_2006', page='33-34', note="eq. (1) a (5)")
CITATION_DOBSON = cite('dobson_chato_1998', page='195, 196, 209, 210',
                       note="eq. (4a-b), (13), (32) a (39), recommandations")

#: Cavallini et al. (2006) eq. (1) : C_T = 1,6 pour les hydrocarbures.
#: Noms CoolProp des hydrocarbures purs courants ; pour un autre fluide,
#: passer ``hydrocarbon`` explicitement.
HYDROCARBONS = frozenset({
    'Methane', 'Ethane', 'Propane', 'n-Butane', 'IsoButane', 'n-Pentane',
    'Isopentane', 'Neopentane', 'n-Hexane', 'Ethylene', 'Propylene',
    'Cyclopropane', 'Cyclopentane', 'R290', 'R600', 'R600a', 'R1270',
})


def _check(x, G, d):
    if not 0.0 < x < 1.0:
        raise ValueError("titre x = %r hors de ]0, 1[ : condensation saturee seulement" % x)
    if G <= 0 or d <= 0:
        raise ValueError("flux massique et diametre doivent etre > 0")


def _dittus_boelter_lo(props, G, d):
    """h_LT = 0,023 Re_LT^0,8 Pr_l^0,4 k_l/d, tout le débit en liquide."""
    Re_LT = G * d / props.mu_l
    return 0.023 * Re_LT ** 0.8 * props.Pr_l ** 0.4 * props.k_l / d, Re_LT


def _shah_bracket(x, pr):
    return (1.0 - x) ** 0.8 + 3.8 * x ** 0.76 * (1.0 - x) ** 0.04 / pr ** 0.38


def _jg(props, G, x, d):
    return x * G / math.sqrt(G_ACCEL * d * props.rho_v * (props.rho_l - props.rho_v))


def shah_1979(fluid, P, G, x, d):
    """Condensation en tube, Shah (1979) eq. (8), via ``ht``.

    Rend un dict : h (W/m²K), termes, et ``hors_domaine`` (conditions de la
    Table 2 non respectées, liste vide si dans le domaine recommandé)."""
    _check(x, G, d)
    from ht.condensation import Shah
    props = SaturationProperties(fluid, P)
    m = G * math.pi * d * d / 4.0
    h = float(Shah(m=m, x=x, D=d, rhol=props.rho_l, mul=props.mu_l,
                   kl=props.k_l, Cpl=props.cp_l, P=props.P, Pc=props.P_crit))
    pr = props.P / props.P_crit
    Re_LT = G * d / props.mu_l
    V_GT = G / props.rho_v
    hors = []
    if not 0.007 <= d <= 0.040:
        hors.append("d = %.1f mm hors de 7-40 mm" % (d * 1e3))
    if not 0.002 <= pr <= 0.44:
        hors.append("p_r = %.3f hors de 0,002-0,44" % pr)
    if Re_LT < 350:
        hors.append("Re_LT = %.0f < 350" % Re_LT)
    if not 3.0 <= V_GT <= 300.0:
        hors.append("V_GT = %.2f m/s hors de 3-300 m/s" % V_GT)
    if props.Pr_l <= 0.5:
        hors.append("Pr_l = %.2f <= 0,5" % props.Pr_l)
    return {'h': h, 'p_r': pr, 'Re_LT': Re_LT, 'V_GT': V_GT,
            'hors_domaine': hors, 'citations': [CITATION_SHAH_1979]}


def shah_2009(fluid, P, G, x, d, orientation='horizontal'):
    """Condensation en tube, Shah (2009).

    orientation : 'horizontal', 'vertical' (écoulement descendant) ou
    'inclined_down' (incliné vers le bas de 15° et plus : régimes du tube
    vertical, p.893). L'écoulement ascendant n'est pas couvert."""
    _check(x, G, d)
    if orientation not in ('horizontal', 'vertical', 'inclined_down'):
        raise ValueError(
            "Shah (2009) couvre les tubes horizontaux, verticaux descendants et "
            "inclines vers le bas ; pas l'ecoulement ascendant (%r)." % orientation)
    props = SaturationProperties(fluid, P)
    pr = props.P / props.P_crit
    h_LT, Re_LT = _dittus_boelter_lo(props, G, d)
    n = 0.0058 + 0.557 * pr
    h_I = h_LT * (props.mu_l / (14.0 * props.mu_v)) ** n * _shah_bracket(x, pr)
    Re_LS = G * (1.0 - x) * d / props.mu_l
    h_Nu = (1.32 * Re_LS ** (-1.0 / 3.0)
            * (props.rho_l * (props.rho_l - props.rho_v) * G_ACCEL
               * props.k_l ** 3 / props.mu_l ** 2) ** (1.0 / 3.0))
    Jg = _jg(props, G, x, d)
    Z = (1.0 / x - 1.0) ** 0.8 * pr ** 0.4
    Re_GT = G * d / props.mu_v
    if orientation == 'horizontal':
        regime = 'I' if Jg >= 0.98 * (Z + 0.263) ** -0.62 else 'II'
        if regime == 'II' and Re_GT <= 35000.0:
            raise ValueError(
                "Shah (2009) p.892 : en tube horizontal, le regime II n'est "
                "recommande qu'a Re_GT > 35 000 (ici %.0f) ; aucune methode "
                "publiee en dessous." % Re_GT)
    else:
        if Jg >= 1.0 / (2.4 * Z + 0.73):
            regime = 'I'
        elif Jg <= 0.89 - 0.93 * math.exp(-0.087 * Z ** -1.17):
            regime = 'III'
        else:
            regime = 'II'
    h = {'I': h_I, 'II': h_I + h_Nu, 'III': h_Nu}[regime]
    hors = []
    if not 0.0008 <= pr <= 0.9:
        hors.append("p_r = %.4f hors de la plage verifiee 0,0008-0,9 (p.889)" % pr)
    if not 0.002 <= d <= 0.049:
        hors.append("d = %.1f mm hors de 2-49 mm (p.889)" % (d * 1e3))
    return {'h': h, 'regime': regime, 'h_I': h_I, 'h_Nu': h_Nu, 'J_g': Jg,
            'Z': Z, 'Re_GT': Re_GT, 'n': n, 'hors_domaine': hors,
            'citations': [CITATION_SHAH_2009]}


def cavallini_2006(fluid, P, G, x, d, delta_T=None, hydrocarbon=None):
    """Condensation en tube horizontal lisse, Cavallini et al. (2006).

    delta_T : T_sat - T_paroi (K), obligatoire dans le régime dépendant de
    DeltaT (J_G <= J_G^T). hydrocarbon : C_T = 1,6 si vrai, 2,6 sinon ;
    par défaut, déduit de ``HYDROCARBONS``."""
    _check(x, G, d)
    if hydrocarbon is None:
        hydrocarbon = fluid in HYDROCARBONS
    C_T = 1.6 if hydrocarbon else 2.6
    props = SaturationProperties(fluid, P)
    Xtt = martinelli_xtt(props, x)
    JG = _jg(props, G, x, d)
    JGT = ((7.5 / (4.3 * Xtt ** 1.111 + 1.0)) ** -3 + C_T ** -3) ** (-1.0 / 3.0)
    alpha_LO, Re_LO = _dittus_boelter_lo(props, G, d)
    alpha_A = alpha_LO * (1.0 + 1.128 * x ** 0.8170
                          * (props.rho_l / props.rho_v) ** 0.3685
                          * (props.mu_l / props.mu_v) ** 0.2363
                          * (1.0 - props.mu_v / props.mu_l) ** 2.144
                          * props.Pr_l ** -0.100)
    pr = props.P / props.P_crit
    hors = ["p_r = %.2f >= 0,8 : a appliquer avec prudence (p.34)" % pr] if pr >= 0.8 else []
    out = {'J_G': JG, 'J_G_T': JGT, 'C_T': C_T, 'X_tt': Xtt,
           'alpha_LO': alpha_LO, 'alpha_A': alpha_A, 'hors_domaine': hors,
           'citations': [CITATION_CAVALLINI]}
    if JG > JGT:
        out.update(h=alpha_A, regime='DeltaT-independant')
        return out
    if delta_T is None or delta_T <= 0:
        raise ValueError(
            "Cavallini (2006) : J_G = %.2f <= J_G^T = %.2f, regime dependant de "
            "DeltaT ; fournir delta_T = T_sat - T_paroi > 0." % (JG, JGT))
    alpha_STRAT = (0.725 / (1.0 + 0.741 * ((1.0 - x) / x) ** 0.3321)
                   * (props.k_l ** 3 * props.rho_l * (props.rho_l - props.rho_v)
                      * G_ACCEL * props.h_lv / (props.mu_l * d * delta_T)) ** 0.25
                   + (1.0 - x ** 0.087) * alpha_LO)
    alpha_D = (alpha_A * (JGT / JG) ** 0.8 - alpha_STRAT) * (JG / JGT) + alpha_STRAT
    out.update(h=alpha_D, regime='DeltaT-dependant', alpha_STRAT=alpha_STRAT)
    return out


def soliman_froude(props, G, x, d):
    """Fr_so de Soliman, Dobson & Chato (1998) eq. (4a)-(4b) p.195."""
    Re_l = G * (1.0 - x) * d / props.mu_l
    Xtt = martinelli_xtt(props, x)
    Ga = G_ACCEL * props.rho_l * (props.rho_l - props.rho_v) * d ** 3 / props.mu_l ** 2
    core = ((1.0 + 1.09 * Xtt ** 0.039) / Xtt) ** 1.5 / Ga ** 0.5
    if Re_l <= 1250.0:
        return 0.025 * Re_l ** 1.59 * core
    return 1.26 * Re_l ** 1.04 * core


def dobson_chato_1998(fluid, P, G, x, d, delta_T=None):
    """Condensation en tube horizontal lisse, Dobson & Chato (1998).

    Annulaire (eq. 32) si G >= 500 kg/m²s ou Fr_so > 20 ; sinon ondulé
    (eq. 33), qui exige delta_T = T_sat - T_paroi (K)."""
    _check(x, G, d)
    props = SaturationProperties(fluid, P)
    Xtt = martinelli_xtt(props, x)
    Re_l = G * (1.0 - x) * d / props.mu_l
    Fr_so = soliman_froude(props, G, x, d)
    k_d = props.k_l / d
    out = {'X_tt': Xtt, 'Re_l': Re_l, 'Fr_so': Fr_so, 'hors_domaine': [],
           'citations': [CITATION_DOBSON]}
    if G >= 500.0 or Fr_so > 20.0:
        Nu = 0.023 * Re_l ** 0.8 * props.Pr_l ** 0.4 * (1.0 + 2.22 / Xtt ** 0.89)
        out.update(h=Nu * k_d, Nu=Nu, regime='annulaire')
        return out
    if delta_T is None or delta_T <= 0:
        raise ValueError(
            "Dobson & Chato (1998) : ecoulement ondule (G = %.0f < 500, Fr_so = "
            "%.1f <= 20) ; fournir delta_T = T_sat - T_paroi > 0." % (G, Fr_so))
    Re_vo = G * d / props.mu_v
    Ga = G_ACCEL * props.rho_l * (props.rho_l - props.rho_v) * d ** 3 / props.mu_l ** 2
    Ja_l = props.cp_l * delta_T / props.h_lv
    Fr_l = G * G / (props.rho_l ** 2 * G_ACCEL * d)
    if Fr_l <= 0.7:
        c1 = 4.172 + 5.48 * Fr_l - 1.564 * Fr_l ** 2
        c2 = 1.773 - 0.169 * Fr_l
    else:
        c1, c2 = 7.242, 1.655
    phi_l = math.sqrt(1.376 + c1 / Xtt ** c2)
    Nu_forced = 0.0195 * Re_l ** 0.8 * props.Pr_l ** 0.4 * phi_l
    alpha = 1.0 / (1.0 + (1.0 - x) / x * (props.rho_v / props.rho_l) ** (2.0 / 3.0))
    bottom = math.acos(2.0 * alpha - 1.0) / math.pi       # 1 - theta_l/pi, eq. (39)
    Nu_film = (0.23 * Re_vo ** 0.12 / (1.0 + 1.11 * Xtt ** 0.58)
               * (Ga * props.Pr_l / Ja_l) ** 0.25)
    Nu = Nu_film + bottom * Nu_forced
    out.update(h=Nu * k_d, Nu=Nu, regime='ondule', Nu_film=Nu_film,
               Nu_forced=Nu_forced, void_fraction=alpha, Fr_l=Fr_l)
    return out
