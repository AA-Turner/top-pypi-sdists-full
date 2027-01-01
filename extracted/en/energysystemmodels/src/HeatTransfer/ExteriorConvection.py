# -*- coding: utf-8 -*-
"""Convection sur une face extérieure exposée au vent (modèle DOE-2) :
corrélations seules, utilisables par tout calcul thermique.

Éléments : :class:`HeatTransfer.ThermalNetwork.ExteriorSurfaceConvection`
(régime permanent) et ``Building.convection_exterieure`` (année horaire d'un
bâtiment). Pour la convection NATURELLE seule sur une plaque, à partir du
Rayleigh : ``HeatTransfer.PlateHeatTransfer`` (Cengel).

SOURCE : Engineering Reference EnergyPlus 26.2, § 3.5.4 et 3.5.5.

VÉRIFIÉ contre EnergyPlus 26.2 pas de temps par pas de temps (bâtiment de 3 m,
Palerme et Vienne, hors pluie) : écart médian au plus 0,022 W/m2.K sur les
murs, la toiture et les vitres.

ÉCART DANS LA SOURCE : les coefficients ``a`` des éq. 3.97 et 3.98 (2,38 et
2,86) diffèrent de ceux de la table 3.9 (3,26 et 3,55). Ce sont ceux de la
TABLE qui redonnent le coefficient calculé par EnergyPlus (les autres le
sous-estiment de 15 à 27 % en moyenne) : ils sont retenus. Origine de l'écart :
2,38 et 2,86 sont les coefficients de la formule MoWiTT d'origine, écrite avec
le vent à 10 m (Mirsadeghi et al. 2013, éq. 30 et table 9 p. 141) ; EnergyPlus
applique 3,26 et 3,55 au vent LOCAL. Chaque jeu va avec sa vitesse : ne pas les
échanger.

NON REPRIS : le rapport d'ajustement du coefficient des vitrages simplifiés
(§ 7.7.4.8).
"""
import numpy as np

from ThermodynamicCycles.References import cite

_SOURCE = 'energyplus_26_2_eng_ref'
CITATION_VENT = cite(_SOURCE, chapter='3', section='3.5.4.2, eq. 3.84',
                     table='3.4', page='97-98')
CITATION_PLUIE = cite(_SOURCE, chapter='3', section='3.5.5', page='98')
CITATION_NATURELLE = cite(_SOURCE, chapter='3',
                          section='3.5.5.2, eq. 3.89-3.91', page='101-102')
CITATION_RUGOSITE = cite(_SOURCE, chapter='3', section='3.5.5.2',
                         table='3.7', page='101')
CITATION_DOE2 = cite(_SOURCE, chapter='3',
                     section='3.5.5.4, eq. 3.93-3.94', table='3.9',
                     page='103')

#: Table 3.4 : (exposant alpha, épaisseur de couche limite delta en m).
TERRAINS = {
    'campagne_plate': (0.14, 270.0),
    'campagne_boisee': (0.22, 370.0),
    'ville': (0.33, 460.0),
    'ocean': (0.10, 210.0),
    'zone_urbaine_industrielle_foret': (0.22, 370.0),
}
#: Station météo (p. 98) : anémomètre à 10 m en terrain découvert.
HAUTEUR_STATION_M = 10.0
ALPHA_STATION, DELTA_STATION_M = 0.14, 270.0
#: Table 3.7 : multiplicateur de rugosité.
RUGOSITES = {
    'tres_rugueux': 2.17, 'rugueux': 1.67, 'moyennement_rugueux': 1.52,
    'moyennement_lisse': 1.13, 'lisse': 1.11, 'tres_lisse': 1.00,
}
#: Table 3.9 : (a, b) au vent et sous le vent.
A_B_AU_VENT = (3.26, 0.89)
A_B_SOUS_LE_VENT = (3.55, 0.617)
#: § 3.5.5 : coefficient d'une surface mouillée par la pluie, W/m2.K.
H_PLUIE_W_M2K = 1000.0


def vitesse_locale(vitesse_station_m_s, hauteur_m, terrain):
    """Vent à la hauteur du centre de la surface (éq. 3.84)."""
    if terrain not in TERRAINS:
        raise ValueError("terrain %r inconnu (%s)"
                         % (terrain, ", ".join(TERRAINS)))
    if not hauteur_m > 0:
        raise ValueError("hauteur du centre de la surface > 0 attendue")
    alpha, delta = TERRAINS[terrain]
    return (np.asarray(vitesse_station_m_s, dtype=float)
            * (DELTA_STATION_M / HAUTEUR_STATION_M) ** ALPHA_STATION
            * (hauteur_m / delta) ** alpha)


def sous_le_vent(direction_vent_deg, azimut_deg, inclinaison_deg):
    """Vrai si le vent arrive à plus de 90° de la normale. Une surface
    horizontale est toujours « au vent » (constaté sur EnergyPlus)."""
    if inclinaison_deg == 0:
        return False
    ecart = abs((direction_vent_deg - azimut_deg + 180.0) % 360.0 - 180.0)
    return ecart > 90.0


def h_naturelle(t_surface_C, t_air_C, inclinaison_deg):
    """Convection naturelle (éq. 3.89 à 3.91). ``inclinaison_deg`` : 0 pour
    une face tournée vers le haut, 90 verticale, 180 vers le bas."""
    dt = t_surface_C - t_air_C
    racine = abs(dt) ** (1.0 / 3.0)
    cos_sigma = float(np.cos(np.radians(inclinaison_deg)))
    if dt == 0 or abs(cos_sigma) < 1e-9:
        return 1.31 * racine
    # renforcee : face chaude vers le haut ou froide vers le bas
    if (dt > 0) == (cos_sigma > 0):
        return 9.482 * racine / (7.283 - abs(cos_sigma))
    return 1.810 * racine / (1.382 + abs(cos_sigma))


def h_doe2(h_nat, vitesse_locale_m_s, rugosite, abrite):
    """Coefficient convectif DOE-2 d'une surface sèche (éq. 3.93 et 3.94).
    ``abrite`` : surface sous le vent."""
    if rugosite not in RUGOSITES:
        raise ValueError("rugosite %r inconnue (%s)"
                         % (rugosite, ", ".join(RUGOSITES)))
    a, b = A_B_SOUS_LE_VENT if abrite else A_B_AU_VENT
    verre = (h_nat ** 2 + (a * vitesse_locale_m_s ** b) ** 2) ** 0.5
    return h_nat + RUGOSITES[rugosite] * (verre - h_nat)


# ---------------------------------------------------------------------------
# Autres corrélations de BES -- comparaison et incertitude (2026-12-02)
# ---------------------------------------------------------------------------
# SOURCE : M. Mirsadeghi, D. Cóstola, B. Blocken, J.L.M. Hensen, *Review of
# external convective heat transfer coefficient models in building energy
# simulation programs*, Appl. Therm. Eng. 56 (2013) 134-151 (`mirsadeghi_2013`).
# Ajoutées EN OPTION pour chiffrer l'incertitude du choix de corrélation ; le
# modèle DOE-2 ci-dessus reste celui des éléments du dépôt (aucun défaut
# changé). Les vitesses sont celles de CHAQUE modèle (V_f, V_loc, V_R, V_10) :
# l'article insiste sur le fait que leur confusion est la première source
# d'écart entre programmes (§ 2, Fig. 1).
#
# VALIDATION (test/HeatTransfer/test_convection_exterieure_modeles.py)
# * rugueux / lisse de McAdams : +6 % à +10 % de 0 à 15 m/s (p. 136) : retrouvé
#   (6,0 % à 10,1 %) ;
# * CIBS, V_loc = V_10 (TAS) contre V_loc = 2/3 V_10 (ESP-r) : « 30 à 45 % plus
#   haut » de 3 à 15 m/s (p. 138) : 29,3 % à 43,8 % ;
# * linéarisation de McAdams (éq. 4) : « erreur jusqu'à 3 % jusqu'à 15 m/s »
#   (p. 137) : VRAI seulement en régime forcé (V >= 5 m/s : 3,2 % au plus) ;
#   ÉCART DOCUMENTÉ : en vent faible (V < 4,88 m/s, premier jeu de la Table 2)
#   l'éq. 4 dépasse l'éq. 2 de 16 % (lisse) à 20 % (rugueux) à V = 0.
# Incertitude chiffrée par l'article (Fig. 3, cube de 10 m, Bruxelles, ESP-r) :
# besoin de froid annuel d'environ 3,1 à 5,7 MWh selon le modèle (facteur 1,8, lu sur la figure) ;
# besoin de chaud 18 à 21 MWh (±8 %) -- non rejoué ici (simulation ESP-r).

CITATION_MIRSADEGHI = cite('mirsadeghi_2013', page='136-140',
                           note='eq. 2, 4, 9, 22-26, 28-29 ; Table 2 ; Fig. 3')

#: Table 2 p. 137 : (m, n, p) pour V_f < 4,88 m/s puis 4,88 <= V_f < 30,48 m/s.
MCADAMS_TABLE_2 = {
    'lisse': ((0.99, 0.21, 1.0), (0.0, 0.50, 0.78)),
    'rugueux': ((1.09, 0.23, 1.0), (0.0, 0.53, 0.78)),
}


def h_mcadams(v_f_m_s, surface='lisse'):
    """McAdams (Jürges), éq. 2 : h = 5,678 [m + n (V_f / 0,3048)^p]."""
    if surface not in MCADAMS_TABLE_2:
        raise ValueError("surface %r : 'lisse' ou 'rugueux'" % (surface,))
    if not 0.0 <= v_f_m_s < 30.48:
        raise ValueError("McAdams : V_f hors de [0 ; 30,48[ m/s (Table 2)")
    m, n, p = MCADAMS_TABLE_2[surface][0 if v_f_m_s < 4.88 else 1]
    return 5.678 * (m + n * (v_f_m_s / 0.3048) ** p)


def h_mcadams_lineaire(v_loc_m_s, surface='lisse'):
    """Forme linéarisée de McAdams, éq. 4 (3,6 V + 6,5 lisse ; 3,8 V + 7,4 rugueux)."""
    a, b = (3.6, 6.5) if surface == 'lisse' else (3.8, 7.4)
    if surface not in ('lisse', 'rugueux'):
        raise ValueError("surface %r : 'lisse' ou 'rugueux'" % (surface,))
    return a * v_loc_m_s + b


def h_cibs(v_loc_m_s):
    """Guide CIBS (1979), éq. 9 : h = 4,1 V_loc + 5,8."""
    return 4.1 * v_loc_m_s + 5.8


def h_sturrock(v_r_m_s, expose=True):
    """Sturrock, éq. 22 (exposée : 6,1 V_R + 11,4) et 23 (normale : 6 V_R + 5,7)."""
    return 6.1 * v_r_m_s + 11.4 if expose else 6.0 * v_r_m_s + 5.7


def h_ashrae_task_group(v10_m_s, au_vent=True):
    """Groupe de travail ASHRAE (Ito et al.), éq. 24 à 26 : h = 18,6 V_loc^0,605,
    V_loc = 0,5 m/s (V_10 < 2) ou 0,25 V_10 au vent ; 0,05 V_10 + 0,3 sous le vent."""
    if au_vent:
        v_loc = 0.5 if v10_m_s < 2.0 else 0.25 * v10_m_s
    else:
        v_loc = 0.05 * v10_m_s + 0.3
    return 18.6 * v_loc ** 0.605


def h_hagishima_tanimoto(v_m_s, verticale=True):
    """Hagishima & Tanimoto, éq. 29 (verticale : 10,21 V_loc + 4,47) et 28
    (horizontale : 2,28 V_R + 8,18)."""
    return 10.21 * v_m_s + 4.47 if verticale else 2.28 * v_m_s + 8.18
