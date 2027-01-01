# -*- coding: utf-8 -*-
"""Centrale d'air comprimé -- modèle de CONSIGNE / BILAN (VB98, 19/12/2026).

Bilans d'une centrale autour du compresseur, à partir de ses données
(débit en air libre, puissances, fractions de chaleur du constructeur).
Règle de Zoheir du 2026-12-02 (classes séparées) :

* DESIGN du réservoir : ``FlashTank.receiver_sizing`` (inchangé) ;
* COMPORTEMENT charge / vide / arrêt : ``Signals.OnOffController`` (inchangé) ;
* COMPRESSION de l'air (travail, refoulement, pertes, Wh/Sm³) :
  ``Compressor.Compressor`` (inchangé), réutilisé tel quel ;
* ici : air libre aspiré, condensats, chaleur dégagée et ventilation de la
  salle, récupération de chaleur sur l'eau, travail isotherme de référence.

Propriétés déléguées à CoolProp (invariant n°6) : vapeur d'eau saturante,
cp de l'air et de l'eau, masse volumique de l'air.

SOURCE : Atlas Copco, *Compressed Air Manual* 8e éd. (2015), registre
``atlas_copco_2015`` (formules en IMAGE, lues sur les pages) :

* § 1.5.5 p. 23 : à 7 bar(e), la compression isentropique demande en théorie
  37 % de travail de plus que l'isotherme ;
* § 5.3 p. 115 : q_FAD = q_N · (T_FAD / T_N) · (p_N / p_FAD) ;
* § 5.4.1 p. 118 : condensats f1 = HR · ρv,sat(T_asp) · q ;
  f2 = ρv,sat(T_rosée) · q / (p / p_asp) ; f3 = f1 − f2 ;
* § 5.4.2 p. 118-119 : P = 0,94 · P_arbre + (P_totale − P_arbre) + P_sécheur ;
  m = P / (cp ΔT) ;
* § 5.7 p. 121-122 : P_E = 0,70 · P_arbre ; m_E = P_E / (cp (t_E2 − t_E1)).

Les fractions 0,94 et 0,70 sont des DONNÉES du constructeur (« roughly
94 % », « 70 % of the supplied shaft power ») : arguments sans défaut.

VALIDATION (test/Reference/test_atlas_copco_2015_centrale_air.py, 19/12/2026)
------------------------------------------------------------------------------
Exemple du chapitre 5 (450 l/s, 162 kW sur l'arbre, 175 kW au total) :

* § 5.3 : 200 Nl/s -> 224,85 l/s pour « 225 » ; § 5.5 (2 500 m, 35 °C,
  0,74 bar) : 308,86 l/s pour « 309 » ;
* § 5.4.2 : 179,38 kW pour « ≈ 180 » ; 17,83 kg/s pour « 17,9 » (le livre
  divise l'arrondi 180 kW) ; 15,00 m³/s pour « ≈ 15 » (ρ CoolProp 1,189 au
  lieu de 1,2 du livre) ;
* § 5.7 : 113,4 kW pour « 113 » ; 1,353 kg/s pour « 1,35 l/s » (cp de l'eau
  CoolProp à 70 °C, 4,190 au lieu de 4,185) ;
* § 1.5.5 : 1,366 (Compressor existant, η = 1, contre ce travail isotherme)
  pour « 37 % » de plus ;
* § 5.4.1 : ÉCART DE LA SOURCE, DOCUMENTÉ : f1 8,12 g/s pour « 8,0 »
  (+1,5 %) ; le manuel prend 0,030078 g/l à 30 °C, CoolProp donne 0,030415
  (pression de vapeur saturante IAPWS) ; f2 0,404 pour « 0,4 », f3 7,72 pour
  « 7,6 ».
"""
from __future__ import annotations

from CoolProp.CoolProp import PropsSI

#: conditions normales du § 5.3 (« 0 °C », « 1.013 bar(a) »)
T_NORMAL_K = 273.15
P_NORMAL_BAR = 1.013


def _positif(fonction, **valeurs):
    for nom, v in valeurs.items():
        if v is None or not v > 0:
            raise ValueError("%s : %s > 0 attendu (reçu %r)" % (fonction, nom, v))


def free_air_delivery(q_normal, T_inlet_K, p_inlet_bar, T_normal_K=T_NORMAL_K,
                      p_normal_bar=P_NORMAL_BAR):
    """Débit en air libre aspiré (FAD) équivalent à un débit normal (§ 5.3).

    Même unité en entrée et en sortie (Nl/s -> l/s, Nm³/h -> m³/h)."""
    _positif("free_air_delivery", q_normal=q_normal, T_inlet_K=T_inlet_K,
             p_inlet_bar=p_inlet_bar)
    return q_normal * (T_inlet_K / T_normal_K) * (p_normal_bar / p_inlet_bar)


def _vapeur_saturante_g_par_l(T_K):
    """Masse volumique de la vapeur d'eau saturante (g/l = kg/m³)."""
    return PropsSI("D", "T", T_K, "Q", 1, "Water")


def condensate_flow(q_fad_ls, relative_humidity, T_inlet_K, pressure_ratio,
                    T_dewpoint_K):
    """Condensats d'une centrale (§ 5.4.1), en g/s.

    q_fad_ls : débit aspiré (l/s) ; relative_humidity : 0-1 ;
    pressure_ratio : p_service(a) / p_aspiration(a) ; T_dewpoint_K : point de
    rosée sous pression après séchage. Renvoie (f1, f2, f3)."""
    _positif("condensate_flow", q_fad_ls=q_fad_ls, T_inlet_K=T_inlet_K,
             pressure_ratio=pressure_ratio, T_dewpoint_K=T_dewpoint_K)
    if not 0.0 <= relative_humidity <= 1.0:
        raise ValueError("condensate_flow : humidité relative entre 0 et 1 attendue")
    f1 = relative_humidity * _vapeur_saturante_g_par_l(T_inlet_K) * q_fad_ls
    f2 = _vapeur_saturante_g_par_l(T_dewpoint_K) * q_fad_ls / pressure_ratio
    if f2 > f1:
        raise ValueError("condensate_flow : rosée après séchage plus humide que l'air "
                         "aspiré (f2 %.3g > f1 %.3g g/s)" % (f2, f1))
    return f1, f2, f1 - f2


def room_heat_and_ventilation(shaft_power_kW, package_power_kW, dryer_heat_kW,
                              shaft_heat_fraction, delta_T_K, T_air_K=293.15,
                              p_air_Pa=1e5):
    """Chaleur rejetée dans la salle et ventilation (§ 5.4.2).

    shaft_heat_fraction : part de la puissance sur l'arbre rejetée en chaleur
    (DONNÉE constructeur, « roughly 94 % » au § 5.4.2). cp et masse volumique
    de l'air par CoolProp à (T_air_K, p_air_Pa). Renvoie (P kW, m kg/s, V m³/s)."""
    _positif("room_heat_and_ventilation", shaft_power_kW=shaft_power_kW,
             delta_T_K=delta_T_K, shaft_heat_fraction=shaft_heat_fraction)
    if package_power_kW < shaft_power_kW:
        raise ValueError("room_heat_and_ventilation : puissance totale < puissance "
                         "sur l'arbre")
    if dryer_heat_kW < 0:
        raise ValueError("room_heat_and_ventilation : chaleur du sécheur >= 0 attendue")
    P = shaft_heat_fraction * shaft_power_kW + (package_power_kW - shaft_power_kW) + dryer_heat_kW
    cp = PropsSI("CPMASS", "T", T_air_K, "P", p_air_Pa, "Air") / 1e3
    rho = PropsSI("D", "T", T_air_K, "P", p_air_Pa, "Air")
    m = P / (cp * delta_T_K)
    return P, m, m / rho


def waterborne_heat_recovery(shaft_power_kW, recovery_fraction, t_in_C, t_out_C,
                             p_water_Pa=3e5):
    """Récupération de chaleur sur l'eau de refroidissement (§ 5.7).

    recovery_fraction : part de la puissance sur l'arbre récupérable (DONNÉE
    constructeur, 70 % au § 5.7.2). cp de l'eau par CoolProp à la température
    moyenne. Renvoie (P_E kW, débit d'eau kg/s)."""
    _positif("waterborne_heat_recovery", shaft_power_kW=shaft_power_kW,
             recovery_fraction=recovery_fraction)
    if recovery_fraction > 1.0:
        raise ValueError("waterborne_heat_recovery : fraction récupérée <= 1 attendue")
    if not t_out_C > t_in_C:
        raise ValueError("waterborne_heat_recovery : t_out > t_in attendu")
    P = recovery_fraction * shaft_power_kW
    cp = PropsSI("CPMASS", "T", 273.15 + 0.5 * (t_in_C + t_out_C), "P", p_water_Pa,
                 "Water") / 1e3
    return P, P / (cp * (t_out_C - t_in_C))


def isothermal_work(fluid, T_K, p1_Pa, p2_Pa):
    """Travail réversible isotherme de compression (J/kg) : Δh − T Δs."""
    _positif("isothermal_work", T_K=T_K, p1_Pa=p1_Pa, p2_Pa=p2_Pa)
    h1, s1 = PropsSI("H", "T", T_K, "P", p1_Pa, fluid), PropsSI("S", "T", T_K, "P", p1_Pa, fluid)
    h2, s2 = PropsSI("H", "T", T_K, "P", p2_Pa, fluid), PropsSI("S", "T", T_K, "P", p2_Pa, fluid)
    return (h2 - h1) - T_K * (s2 - s1)


# ---------------------------------------------------------------------------
# Réseau : fuites et sur-pression (VB99, 20/12/2026)
# SOURCE : Atlas Copco 2015, § 4.2.3, p. 104-105 : « Leakage is also
# proportional to the working pressure » ; « Lowering the pressure by only
# 0.3 bar reduces leakage by 4% » ; « For a 300 l/s compressor, raising the
# working pressure by 1 bar means 6 kW higher power consumption ».
# Hypothèse déclarée : fuite proportionnelle à la pression ABSOLUE (écoulement
# critique dans l'orifice) -- 0,3 / 8,013 = 3,7 %, que la source arrondit à 4 %.
# ---------------------------------------------------------------------------

P_ATM_BAR = 1.01325


def leak_flow_at_pressure(q_leak_ref, p_ref_barg, p_new_barg, p_atm_bar=P_ATM_BAR):
    """Débit de fuite (même unité que ``q_leak_ref``) à une autre pression de
    service, fuite proportionnelle à la pression absolue (§ 4.2.3)."""
    _positif("leak_flow_at_pressure", q_leak_ref=q_leak_ref,
             p_ref_abs=p_ref_barg + p_atm_bar, p_new_abs=p_new_barg + p_atm_bar)
    return q_leak_ref * (p_new_barg + p_atm_bar) / (p_ref_barg + p_atm_bar)


def compression_power_kW(q_fad_ls, p_out_barg, isothermal_efficiency,
                         T_inlet_K=293.15, p_inlet_bar=P_ATM_BAR, fluid="Air"):
    """Puissance absorbée (kW) pour comprimer ``q_fad_ls`` (air libre, l/s)
    jusqu'à ``p_out_barg`` : travail isotherme CoolProp / rendement isotherme.

    Le rendement isotherme est une DONNÉE de la machine (aucun défaut) ; le
    manuel ne le donne pas, il se déduit de son cas « 300 l/s, +1 bar, +6 kW »
    (≈ 0,594) -- voir le test de référence."""
    _positif("compression_power_kW", q_fad_ls=q_fad_ls, T_inlet_K=T_inlet_K,
             isothermal_efficiency=isothermal_efficiency)
    if isothermal_efficiency > 1:
        raise ValueError("compression_power_kW : rendement isotherme <= 1 attendu")
    p1 = p_inlet_bar * 1e5
    rho = PropsSI("D", "T", T_inlet_K, "P", p1, fluid)
    w = isothermal_work(fluid, T_inlet_K, p1, p1 + p_out_barg * 1e5)
    return rho * q_fad_ls / 1000.0 * w / isothermal_efficiency / 1000.0


# ---------------------------------------------------------------------------
# Sécheurs (VB99, 20/12/2026) -- Atlas Copco 2015
# * § 5.3.4 p. 116-117 (PDF 118-119) : capacité requise = débit x facteurs de
#   correction du constructeur (« unique to each refrigerant dryer model »),
#   exemple 450 x 0,95 x 1,0 x 0,95 = 406 l/s ;
# * § 5.3.1 et 5.3.6 : pression du compresseur = besoin + pertes de charge
#   (6 + 1,5 = 7,5 bar(e)) ;
# * § 2.4.1.5 p. 48 (PDF 50) : air de purge d'un sécheur à adsorption, « approx.
#   15-20 % » de la capacité nominale à 7 bar(e) sans chauffage, « around 8 % »
#   avec réchauffeur -- fraction à fournir (donnée constructeur, aucun défaut).
# Les condensats du sécheur sont déjà couverts par ``condensate_flow`` (§ 5.4.1).
# ---------------------------------------------------------------------------

def dryer_required_capacity(q_ls, correction_factors):
    """Capacité de sécheur requise (même unité que ``q_ls``) : débit multiplié
    par les facteurs de correction du constructeur (§ 5.3.4)."""
    _positif("dryer_required_capacity", q_ls=q_ls)
    q = q_ls
    for f in correction_factors:
        _positif("dryer_required_capacity", facteur=f)
        q *= f
    return q


def required_compressor_pressure(p_demand_barg, pressure_drops_bar):
    """Pression de service du compresseur (bar(e)) : besoin le plus haut des
    consommateurs + somme des pertes de charge (sécheur, filtres, tuyauterie),
    § 5.3.1 / 5.3.6."""
    for dp in pressure_drops_bar:
        if dp < 0:
            raise ValueError("required_compressor_pressure : perte de charge >= 0 attendue")
    return p_demand_barg + sum(pressure_drops_bar)


def dryer_purge_power_kW(q_nominal_ls, purge_fraction, p_out_barg,
                         isothermal_efficiency, T_inlet_K=293.15):
    """Puissance de compression perdue dans l'air de purge d'un sécheur à
    adsorption (kW) : fraction de purge x capacité nominale, comprimée par
    ``compression_power_kW`` (§ 2.4.1.5 : 15-20 % sans chauffage, ≈ 8 % avec)."""
    if not 0.0 < purge_fraction < 1.0:
        raise ValueError("dryer_purge_power_kW : fraction de purge entre 0 et 1 attendue")
    return compression_power_kW(q_nominal_ls * purge_fraction, p_out_barg,
                                isothermal_efficiency, T_inlet_K=T_inlet_K)
