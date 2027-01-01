# -*- coding: utf-8 -*-
"""Séchage en lit épais fixe (grains, granulés) traversé par l'air chaud (COMPORTEMENT, modèle logarithmique).

Couche mince : dM/dt = -k (M - M_e). Le front de séchage avance de l'entrée d'air vers la sortie :

    M_R = (M - M_e)/(M_0 - M_e) = e^D/(e^D + e^Y - 1)          Y = k t
    T_R = (T - T_e)/(T_0 - T_e) = e^Y/(e^D + e^Y - 1)          D = L_g k rho_d (M_0 - M_e) z/(G_a c_pa (T_0 - T_e))
    moyenne du lit = ln[1 + (e^DL - 1) e^-Y]/DL                 DL : D à la profondeur totale

La moyenne est l'intégrale exacte de M_R sur la profondeur ; l'eau perdue par le lit est celle qu'emporte l'air refroidi.
``solve`` = 'etat' : état après ``t_drying`` ; 'duree' : durée pour que la teneur moyenne du lit atteigne ``M_target``.
Teneurs M en kg d'eau par kg de solide SEC. L'air relié à ``Inlet`` (AHU.AirPort) remplace ``T_air``, ``w_air`` et ``G_air``.

SOURCES (``references()``) : Bala 2017, § 7.3.1, éq. 7.3 à 7.20, p. 150 à 156 (modèle de Hukill modifié par Baughman et al.).

VALIDATION (test/Reference/test_vb145_deep_bed_dryer.py), calculé / publié
    Bala 2017, Example 7.1, p. 153 et 154 (riz, 0,27 m) : D à mi-hauteur 0,875 / 0,875 ; teneur à mi-hauteur de 0 à 15 h, 16
        valeurs : écart de 0,08 point au plus (la source arrondit M_R à deux chiffres).
    Bala 2017, Example 7.2, p. 154 à 156 (blé, 0,50 m) : température à mi-hauteur de 0 à 5 h, 6 valeurs : 0,10 K au plus.
    Bilan : l'eau perdue par le lit égale l'intégrale de l'eau emportée par l'air, à 1e-6 près.

LIMITES
    * T_e : température d'équilibre de l'air avec le grain humide, à donner. Trop basse, elle rend l'air de sortie sursaturé :
      ``warning`` le dit et ``RH_out`` dépasse 100 %.
    * k et M_e constants (air d'entrée constant) ; ni chaleur sensible du grain, ni retrait du lit, ni condensation en tête.
    * Perte de charge : ``Hydraulic.ErgunPackedBed`` en amont ou en aval ; elle n'est pas comptée ici.
"""
import math

import numpy as np

from AHU.air_humide import air_humide
from AHU.AirPort.AirPort import AirPort
from ThermodynamicCycles.SolidsHandling._units import SolidsHandlingError as DryerError
from ThermodynamicCycles.SolidsHandling._units import not_negative, positive
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus


def moisture_ratio(D, Y):
    """M_R à la profondeur réduite D et au temps réduit Y, éq. 7.15."""
    return 1.0 / (1.0 + math.exp(-D) * math.expm1(Y)) if Y < 700 else 0.0


def temperature_ratio(D, Y):
    """T_R, éq. 7.20."""
    return 1.0 / (1.0 + math.exp(-Y) * math.expm1(D))


def mean_moisture_ratio(DL, Y):
    """Moyenne de M_R entre 0 et DL."""
    return math.log1p(math.expm1(DL) * math.exp(-Y)) / DL


def time_for_mean(DL, ratio):
    """Temps réduit Y pour lequel la moyenne du lit vaut ``ratio``."""
    return math.log(math.expm1(DL) / math.expm1(ratio * DL))


class Object:
    INTERFACE = {
        'titre': 'Séchage en lit épais (grains)', 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'area', 'l': 'Section du lit', 'u': 'm2', 'defaut': 1.0},
            {'k': 'depth', 'l': 'Profondeur du lit', 'u': 'm', 'defaut': None},
            {'k': 'rho_d', 'l': 'Masse de solide sec par volume de lit', 'u': 'kg/m3', 'defaut': None},
            {'k': 'M_0', 'l': 'Teneur en eau initiale', 'u': 'kg/kg sec', 'defaut': None},
            {'k': 'M_e', 'l': "Teneur en eau d'équilibre", 'u': 'kg/kg sec', 'defaut': None},
            {'k': 'k_dry', 'l': 'Constante de séchage en couche mince', 'u': '1/s', 'defaut': None},
            {'k': 'L_g', 'l': "Chaleur de vaporisation de l'eau du grain", 'u': 'J/kg', 'defaut': None},
            {'k': 'T_e', 'l': "Température d'équilibre de l'air dans le grain humide", 'u': '°C', 'defaut': None},
            {'k': 'T_air', 'l': "Température de l'air (sans effet si relié)", 'u': '°C', 'defaut': None},
            {'k': 'w_air', 'l': "Humidité de l'air (sans effet si relié)", 'u': 'g/kg air sec', 'defaut': 10.0},
            {'k': 'G_air', 'l': "Débit d'air sec par m2 (sans effet si relié)", 'u': 'kg/s/m2', 'defaut': None},
            {'k': 'c_pa', 'l': "Chaleur massique de l'air (vide = air humide)", 'u': 'J/kg/K', 'defaut': None},
            {'k': 't_drying', 'l': 'Durée (solve = etat)', 'u': 's', 'defaut': None},
            {'k': 'M_target', 'l': 'Teneur moyenne visée (solve = duree)', 'u': 'kg/kg sec', 'defaut': None}],
        'choix': [{'k': 'solve', 'l': 'Grandeur cherchée', 'options': ['etat', 'duree'], 'defaut': 'etat'}],
        'resultats': [
            {'k': 't', 'l': 'Durée de séchage', 'u': 's'},
            {'k': 'M_mean', 'l': 'Teneur moyenne du lit', 'u': 'kg/kg sec'},
            {'k': 'M_in', 'l': "Teneur côté entrée d'air", 'u': 'kg/kg sec'},
            {'k': 'M_mid', 'l': 'Teneur à mi-profondeur', 'u': 'kg/kg sec'},
            {'k': 'M_out', 'l': "Teneur côté sortie d'air", 'u': 'kg/kg sec'},
            {'k': 'T_mid', 'l': "Température de l'air à mi-profondeur", 'u': '°C'},
            {'k': 'T_out', 'l': "Température de l'air en sortie", 'u': '°C'},
            {'k': 'w_out', 'l': "Humidité de l'air en sortie", 'u': 'g/kg air sec'},
            {'k': 'RH_out', 'l': "Humidité relative de l'air en sortie", 'u': '%'},
            {'k': 'D_L', 'l': 'Profondeur réduite du lit', 'u': ''},
            {'k': 'm_water', 'l': 'Eau évaporée depuis le départ', 'u': 'kg'},
            {'k': 'E_rate', 'l': 'Eau évaporée à cet instant', 'u': 'kg/s'},
            {'k': 'warning', 'l': 'Avertissement', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = AirPort(), AirPort()
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        self.profile = []
        clear_results(self)

    def _air(self):
        """(T °C, w kg/kg, débit d'air sec kg/s/m2, P Pa)."""
        a = self.Inlet
        if a.h is None or a.w is None:
            return self.T_air, self.w_air / 1e3, self.G_air, a.P
        F_dry = a.F_dry if a.F_dry is not None else a.F / (1 + a.w / 1e3)
        return a.T, a.w / 1e3, F_dry / self.area, a.P

    @vider_si_refus
    def calculate(self):
        self.profile = []
        clear_results(self)
        positive(area=self.area, depth=self.depth, rho_d=self.rho_d, k_dry=self.k_dry, L_g=self.L_g)
        not_negative(M_e=self.M_e)
        T0, w0, G, P = self._air()
        positive(G_air=G)
        if not self.M_e < self.M_0:
            raise DryerError('il faut M_e < M_0 (reçu %g et %g) : le grain ne sèche pas' % (self.M_e, self.M_0))
        if not self.T_e < T0:
            raise DryerError("il faut T_e < température de l'air (reçu %g et %g °C)" % (self.T_e, T0))
        cp = 1006.0 + 1860.0 * w0 if self.c_pa is None else self.c_pa
        positive(c_pa=cp)
        DL = self.L_g * self.k_dry * self.rho_d * (self.M_0 - self.M_e) * self.depth / (G * cp * (T0 - self.T_e))
        if DL > 500:
            raise DryerError("profondeur réduite D = %.3g : débit d'air trop faible pour ce lit" % DL)
        if self.solve == 'duree':
            if self.M_target is None or not self.M_e < self.M_target < self.M_0:
                raise DryerError('il faut M_e < M_target < M_0 (reçu %g, %r, %g)' % (self.M_e, self.M_target, self.M_0))
            Y = time_for_mean(DL, (self.M_target - self.M_e) / (self.M_0 - self.M_e))
        elif self.solve == 'etat':
            not_negative(t_drying=self.t_drying)
            Y = self.k_dry * self.t_drying
        else:
            raise DryerError("solve : 'etat' ou 'duree' (reçu %r)" % (self.solve,))

        def M(D):
            return self.M_e + (self.M_0 - self.M_e) * moisture_ratio(D, Y)

        def T(D):
            return self.T_e + (T0 - self.T_e) * temperature_ratio(D, Y)
        self.t, self.D_L = Y / self.k_dry, DL
        self.M_in, self.M_mid, self.M_out = M(0.0), M(DL / 2), M(DL)
        self.M_mean = self.M_e + (self.M_0 - self.M_e) * mean_moisture_ratio(DL, Y)
        self.T_mid, self.T_out = T(DL / 2), T(DL)
        self.m_water = self.area * self.depth * self.rho_d * (self.M_0 - self.M_mean)
        self.E_rate = G * self.area * cp * (T0 - self.T_out) / self.L_g
        w_out = w0 + self.E_rate / (G * self.area)
        self.w_out = 1e3 * w_out
        P_sat = air_humide.Air_Pv_sat(self.T_out)
        self.RH_out = 100 * P * w_out / (0.621945 + w_out) / P_sat
        self.warning = '' if self.RH_out <= 100 else 'air de sortie sursaturé : T_e trop basse pour cet air'
        self.profile = [(float(x * self.depth), M(x * DL), T(x * DL)) for x in np.linspace(0, 1, 11)]
        o = self.Outlet
        o.w, o.P, o.F_dry, o.F = self.w_out, P, G * self.area, G * self.area * (1 + w_out)
        o.h = air_humide.Air_h(T_db=self.T_out, w=self.w_out)
        self.df = build_df(self, {
            'Durée (h)': self.t / 3600, 'Teneur moyenne (% sec)': 100 * self.M_mean, "Teneur côté entrée (% sec)": 100 * self.M_in,
            'Teneur côté sortie (% sec)': 100 * self.M_out, "Air en sortie (°C)": self.T_out, 'HR en sortie (%)': self.RH_out,
            'Eau évaporée (kg)': self.m_water, "Eau évaporée à cet instant (kg/h)": 3600 * self.E_rate,
            'Profondeur réduite': DL, 'Avertissement': self.warning})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('bala_2017', chapter='7', page='150 à 156', note='éq. 7.3 à 7.20, Examples 7.1 et 7.2')]
