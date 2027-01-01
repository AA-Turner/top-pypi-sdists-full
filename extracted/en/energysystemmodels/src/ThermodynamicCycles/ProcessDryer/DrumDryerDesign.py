# -*- coding: utf-8 -*-
"""Dimensionnement d'un séchoir rotatif à tambour : débit d'air, diamètre, longueur, vitesse (DESIGN).

Tambour incliné traversé par l'air chaud (« rotary dryer »), pas le cylindre chauffé à la vapeur (« drum
dryer » de la littérature anglaise).

1. Température de sortie d'air : imposée, ou par le nombre d'unités de transfert
   N_t = ln[(T_in - T_wb)/(T_out - T_wb)], économique entre 1,5 et 2,5.
2. Débit d'air, humidité de sortie, puissance du réchauffeur : bilan de ``ConvectiveDryer``.
3. Diamètre : débit d'air humide / (vitesse massique admissible x part libre de la section).
4. Longueur, au choix (``length_from``) :
     transfert      V = Q/(Ua dT_lm), Ua = K_ua G'^0,67/D (``DrumDryer``), dT_lm sur le bulbe humide de
                    l'air entrant, Q chaleur cédée par l'air moins les pertes ;
     temps_sejour   V = tau F2/(remplissage rho_bulk), tau mesuré sur pilote, F2 débit de produit séché.
5. Vitesse de rotation : N = u/(pi D), vitesse périphérique 0,3 à 0,4 m/s (Coulson & Richardson p. 929) ;
   Couper (p. 235) va plus vite, N D de 25 à 35 tr/min.ft, soit 0,40 à 0,56 m/s.
``D_imposed`` : diamètre arrondi au commerce ; refusé si la vitesse massique dépasse l'admissible.

SOURCES (``references()``) : McCabe, Smith & Harriott 2001, éq. 24.8, 24.23 et 24.24, p. 779 et 798 ;
Coulson & Richardson vol. 2 2002, p. 927 à 931 ; Mujumdar 2006, éq. 7.83 à 7.87 ; Couper 2010, § 9.6.

VALIDATION (test/Reference/test_vb105_dryer_design.py), calculé / publié
    McCabe 2001, Example 24.3, p. 798 à 800, 2 800 lb/h de 15 à 0,5 % (K_ua = 236,9, soit 0,5 en unités
        anglaises) : sortie d'air 137,9 / 137 °F ; air sec 16 812 / 16 495 lb/h (+1,9 %) ; chaleur 502 285 /
        502 040 Btu/h ; diamètre 5,56 / 5,50 ft ; longueur 35,1 / 35,4 ft (-0,9 %).
    Coulson & Richardson 2002, Example 16.5, p. 930 et 931, même problème en SI, 0,35 kg/s :
        bulbe humide 312,5 / 312 K ; air sec 2,10 / 2,05 kg/s (+2,3 %) ; sortie 0,0342 / 0,0347 kg/kg ; chaleur
        146,0 / 146 kW ; diamètre 1,69 / 1,67 m ; longueur 10,08 / 10,1 m.
    Mujumdar 2006, tables 7.7 et 7.8, pastilles de catalyseur, 350 kg/h, longueur par le temps
        de séjour : eau 210 / 210 kg/h ; air 6 057 / 6 019 kg/h ; chaleur 537 000 / 525 000 kJ/h hors pertes
        (+2,3 %) ; diamètre 0,92 / 0,9 m ; volume 3,01 / 3,0 m3 ; longueur 4,52 / 4,6 m ; réchauffeur
        899 800 / 881 447 kJ/h (+2,1 %, la source prend 1,01 kJ/kg/K pour l'air humide). Elle retient un bulbe
        humide de 40 °C ; il est de 43,5 °C à 160 °C et 10 g/kg, d'où 1,69 / 1,6 unité de transfert.
    Couper 2010, Example 9.6, p. 245, contre-courant, séjour de 3 h : air sec 11 634 / 11 633 lb/h ;
        sortie 0,0366 / 0,0366 ; diamètre 4,44 / 4,44 ft ; volume 751 / 750 ft3 ; longueur 47,2 / 47,2 ft pour
        4,5 ft retenus ; réchauffeur 652 400 / 651 733 Btu/h.
    Les écarts sur l'air viennent des bulbes humides et chaleurs massiques lus sur diagramme par les sources.

LIMITES : air et vapeur d'eau à la pression ``P`` ; fumées assimilées à de l'air humide. K_ua et le temps de
    séjour viennent d'un pilote : Perry (table 12-31) relève un rapport de 1 à 17 entre corrélations. Le
    temps de séjour d'une géométrie donnée (pente, vitesse) se vérifie avec ``DrumDryer``.
"""
import math

from scipy.optimize import brentq

from AHU.air_humide import air_humide
from ThermodynamicCycles.ProcessDryer import ConvectiveDryer
from ThermodynamicCycles.ProcessDryer.DrumDryer import SIGN, volumetric_coefficient
from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
from ThermodynamicCycles.SolidsHandling._units import SolidsHandlingError as DryerError
from ThermodynamicCycles.SolidsHandling._units import clear_results, not_negative, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


def wet_bulb(T_degC, w_gkg, P):
    """Bulbe humide (°C) d'un air sec ou chaud, 0 °C à l'ébullition.

    ``air_humide.Air_T_wb`` ne calcule pas au-delà de la température d'ébullition (100 °C à 1 atm) : on
    inverse ici ``air_humide.Air_w(T_db, T_wb)``, qui applique la même équation (31) d'ASHRAE 2021 ch. 1.
    """
    def gap(T_wb):
        return air_humide.Air_w(T_db=T_degC, T_wb=T_wb, P=P) - w_gkg

    top = min(T_degC, ThermoPropsSI('T', 'P', P, 'Q', 0, 'Water') - 273.15 - 0.1)
    if gap(0.0) > 0 or gap(top) < 0:
        raise DryerError("bulbe humide introuvable entre 0 et %.1f °C pour de l'air à %.1f °C et %.1f g/kg"
                         % (top, T_degC, w_gkg))
    return brentq(gap, 0.0, top, xtol=1e-6)


class Object:
    INTERFACE = {
        'titre': "Dimensionnement d'un séchoir rotatif à tambour", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'F_produit_kg_s', 'l': 'Débit de produit humide en entrée', 'u': 'kg/s', 'defaut': None},
            {'k': 'x_eau_in', 'l': 'Teneur en eau du produit en entrée (base humide)', 'u': '-', 'defaut': None},
            {'k': 'x_eau_out', 'l': 'Teneur en eau du produit en sortie (base humide)', 'u': '-', 'defaut': None},
            {'k': 'cp_solide_J_kgK', 'l': 'Chaleur massique du solide sec', 'u': 'J/kg/K', 'defaut': None},
            {'k': 'T_produit_in_degC', 'l': 'Température du produit en entrée', 'u': '°C', 'defaut': None},
            {'k': 'T_produit_out_degC', 'l': 'Température du produit en sortie', 'u': '°C', 'defaut': None},
            {'k': 'T_air_neuf_degC', 'l': "Température de l'air avant réchauffeur", 'u': '°C', 'defaut': 20.0},
            {'k': 'T_air_in_degC', 'l': "Température de l'air à l'entrée du tambour", 'u': '°C', 'defaut': None},
            {'k': 'w_air_in_gkg', 'l': "Humidité de l'air à l'entrée du tambour", 'u': 'g/kg air sec',
             'defaut': None},
            {'k': 'P', 'l': 'Pression', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'Q_pertes_W', 'l': 'Pertes thermiques du tambour', 'u': 'W', 'defaut': 0.0},
            {'k': 'N_t', 'l': "Nombre d'unités de transfert (1,5 à 2,5)", 'u': '', 'defaut': 1.5},
            {'k': 'T_air_out_degC', 'l': "Température de l'air en sortie (mode temperature)", 'u': '°C',
             'defaut': None},
            {'k': 'G_max', 'l': "Vitesse massique admissible de l'air humide", 'u': 'kg/m2/s', 'defaut': None},
            {'k': 'free_section', 'l': "Part de la section offerte à l'air", 'u': '-', 'defaut': 1.0},
            {'k': 'D_imposed', 'l': 'Diamètre imposé (vide = calculé)', 'u': 'm', 'defaut': None},
            {'k': 'K_ua', 'l': "Coefficient de l'échange volumique (250 à 350)", 'u': 'SI', 'defaut': 250.0},
            {'k': 'tau_required', 'l': 'Temps de séjour nécessaire (mode temps_sejour)', 'u': 's', 'defaut': None},
            {'k': 'fill', 'l': 'Taux de remplissage (mode temps_sejour, 0,07 à 0,15)', 'u': '-', 'defaut': None},
            {'k': 'rho_bulk', 'l': 'Masse volumique du produit en vrac (mode temps_sejour)', 'u': 'kg/m3',
             'defaut': None},
            {'k': 'u_shell', 'l': 'Vitesse périphérique du tambour (0,3 à 0,4)', 'u': 'm/s', 'defaut': 0.35}],
        'choix': [
            {'k': 'outlet_from', 'l': "Sortie d'air donnée par", 'options': ['unites_transfert', 'temperature'],
             'defaut': 'unites_transfert'},
            {'k': 'length_from', 'l': 'Longueur donnée par', 'options': ['transfert', 'temps_sejour'],
             'defaut': 'transfert'},
            {'k': 'flow', 'l': "Sens de l'air", 'options': ['co-courant', 'contre-courant'],
             'defaut': 'co-courant'}],
        'resultats': [
            {'k': 'D', 'l': 'Diamètre du tambour', 'u': 'm'},
            {'k': 'L', 'l': 'Longueur du tambour', 'u': 'm'},
            {'k': 'L_over_D', 'l': 'Rapport longueur / diamètre (4 à 10 conseillé)', 'u': '-'},
            {'k': 'V', 'l': 'Volume du tambour', 'u': 'm3'},
            {'k': 'N_rpm', 'l': 'Vitesse de rotation', 'u': 'tr/min'},
            {'k': 'E_kg_s', 'l': 'Eau évaporée', 'u': 'kg/s'},
            {'k': 'Ga_kg_s', 'l': "Débit d'air sec", 'u': 'kg/s'},
            {'k': 'T_out_degC', 'l': "Température de l'air en sortie", 'u': '°C'},
            {'k': 'w_out_gkg', 'l': "Humidité de l'air en sortie", 'u': 'g/kg air sec'},
            {'k': 'T_wb_degC', 'l': "Bulbe humide de l'air entrant", 'u': '°C'},
            {'k': 'N_t_used', 'l': "Nombre d'unités de transfert", 'u': ''},
            {'k': 'dT_lm', 'l': 'Écart logarithmique moyen', 'u': 'K'},
            {'k': 'Ua', 'l': "Coefficient d'échange volumique (mode transfert)", 'u': 'W/m3/K'},
            {'k': 'Q_transfer', 'l': 'Chaleur reçue par le produit', 'u': 'W'},
            {'k': 'Q_heater', 'l': 'Puissance du réchauffeur', 'u': 'W'}]}

    def __init__(self):
        self.Timestamp = None
        self.F_produit_kg_s = self.x_eau_in = self.x_eau_out = self.cp_solide_J_kgK = None
        self.T_produit_in_degC = self.T_produit_out_degC = self.T_air_in_degC = self.w_air_in_gkg = None
        self.T_air_neuf_degC, self.P, self.Q_pertes_W = 20.0, 101325.0, 0.0
        self.N_t, self.T_air_out_degC, self.G_max = 1.5, None, None
        self.free_section, self.D_imposed, self.K_ua = 1.0, None, 250.0
        self.tau_required = self.fill = self.rho_bulk = None
        self.u_shell = 0.35
        self.outlet_from, self.length_from, self.flow = 'unites_transfert', 'transfert', 'co-courant'
        self.balance = None
        self.df = []

    def _outlet_temperature(self, T_in, T_wb):
        if self.outlet_from == 'unites_transfert':
            positive(N_t=self.N_t)
            return T_wb + (T_in - T_wb) * math.exp(-self.N_t)
        if self.outlet_from != 'temperature':
            raise DryerError('outlet_from %r : unites_transfert ou temperature' % (self.outlet_from,))
        T = self.T_air_out_degC
        if T is None or not T_wb < T < T_in:
            raise DryerError("sortie d'air %r °C : à prendre entre le bulbe humide (%.1f °C) et l'entrée (%.1f °C)"
                             % (T, T_wb, T_in))
        return T

    def _balance(self, T_out):
        b = ConvectiveDryer.Object()
        b.Inlet.P, b.Inlet.w = self.P, self.w_air_in_gkg
        b.Inlet.h = air_humide.Air_h(T_db=self.T_air_neuf_degC, w=self.w_air_in_gkg)
        b.F_produit_kg_s, b.x_eau_in, b.x_eau_out = self.F_produit_kg_s, self.x_eau_in, self.x_eau_out
        b.cp_solide_J_kgK, b.Q_pertes_W = self.cp_solide_J_kgK, self.Q_pertes_W
        b.T_produit_in_degC, b.T_produit_out_degC = self.T_produit_in_degC, self.T_produit_out_degC
        b.T_air_sechoir_degC, b.T_air_sortie_degC = self.T_air_in_degC, T_out
        b.calculate()
        return b

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.balance = None
        positive(T_air_in_degC=self.T_air_in_degC, P=self.P, G_max=self.G_max, free_section=self.free_section,
                 u_shell=self.u_shell)
        not_negative(w_air_in_gkg=self.w_air_in_gkg, Q_pertes_W=self.Q_pertes_W)
        if self.free_section > 1:
            raise DryerError('free_section = %g : part de la section, 1 au plus' % self.free_section)
        if self.flow not in SIGN:
            raise DryerError("sens de l'air %r : co-courant ou contre-courant" % (self.flow,))
        if self.length_from not in ('transfert', 'temps_sejour'):
            raise DryerError('length_from %r : transfert ou temps_sejour' % (self.length_from,))
        T_in, w_in = self.T_air_in_degC, self.w_air_in_gkg
        T_wb = wet_bulb(T_in, w_in, self.P)
        T_out = self._outlet_temperature(T_in, T_wb)
        T_product, T_facing = self.T_produit_out_degC, T_out if self.flow == 'co-courant' else T_in
        if T_product is not None and T_product >= T_facing:
            raise DryerError("produit sorti à %.1f °C : à %s il reste plus froid que l'air de son côté (%.1f °C)"
                             % (T_product, self.flow, T_facing))
        b = self._balance(T_out)
        m_air = b.Ga_kg_s * (1 + w_in / 1000)
        # chaleur cédée par l'air entrant, à humidité constante (McCabe éq. 24.2)
        Q = (b.Ga_kg_s * (air_humide.Air_h(T_db=T_in, w=w_in) - air_humide.Air_h(T_db=T_out, w=w_in)) * 1000
             - self.Q_pertes_W)
        D = math.sqrt(4 * m_air / (math.pi * self.G_max * self.free_section))
        if self.D_imposed is not None:
            positive(D_imposed=self.D_imposed)
            if self.D_imposed < D * (1 - 1e-9):
                raise DryerError("diamètre imposé %.3f m : la vitesse massique dépasse %g kg/m2/s, il faut au moins "
                                 '%.3f m' % (self.D_imposed, self.G_max, D))
            D = self.D_imposed
        section = math.pi * D ** 2 / 4
        N_t = math.log((T_in - T_wb) / (T_out - T_wb))
        dT_lm = (T_in - T_out) / N_t
        Ua = None
        if self.length_from == 'transfert':
            Ua = volumetric_coefficient(m_air / section, D, self.K_ua)
            V = Q / (Ua * dT_lm)
        else:
            positive(tau_required=self.tau_required, fill=self.fill, rho_bulk=self.rho_bulk)
            if self.fill >= 1:
                raise DryerError('fill = %g : taux de remplissage inférieur à 1 exigé' % self.fill)
            V = self.tau_required * b.F_produit_sec_kg_s / (self.fill * self.rho_bulk)
        self.balance = b
        self.D, self.V, self.L = D, V, V / section
        self.L_over_D = self.L / D
        self.N_rpm = 60 * self.u_shell / (math.pi * D)
        self.E_kg_s, self.Ga_kg_s, self.T_out_degC, self.w_out_gkg = b.E_kg_s, b.Ga_kg_s, T_out, b.w_air_out_gkg
        self.T_wb_degC, self.N_t_used, self.dT_lm, self.Ua = T_wb, N_t, dT_lm, Ua
        self.Q_transfer, self.Q_heater = Q, b.Q_rechauffeur_kW * 1000
        self.df = build_df(self, {
            'Diamètre (m)': D, 'Longueur (m)': self.L, 'Longueur / diamètre': self.L_over_D,
            # plage conseillée : Mujumdar 2006, § 7.9
            'Longueur / diamètre entre 4 et 10': 'oui' if 4 <= self.L_over_D <= 10 else 'non',
            'Volume (m3)': V, 'Vitesse de rotation (tr/min)': self.N_rpm, 'Eau évaporée (kg/h)': b.E_kg_s * 3600,
            "Débit d'air sec (kg/h)": b.Ga_kg_s * 3600, "Sortie d'air (°C)": T_out,
            "Humidité de sortie (g/kg)": b.w_air_out_gkg, 'Bulbe humide (°C)': T_wb, 'Unités de transfert': N_t,
            'Écart logarithmique (K)': dT_lm, 'Ua (W/m3/K)': Ua, 'Chaleur reçue par le produit (kW)': Q / 1000,
            'Réchauffeur (kW)': b.Q_rechauffeur_kW})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('mccabe_smith_harriott_2001', chapter='24', page='779 et 798 à 800', note='Example 24.3'),
            cite('coulson_richardson_vol2_2002', section='16.5.4', page='927 à 931', note='Example 16.5'),
            cite('mujumdar_2006', chapter='7', table='7.7 et 7.8', note='§ 7.9, Case study 2'),
            cite('couper_2010', section='9.6', page='235 et 245', note='Example 9.6')]
