# -*- coding: utf-8 -*-
"""Pompe à vide à anneau liquide : débit aspiré et puissance (COMPORTEMENT).

    S = S_catalogue(p) f2/f1             débit aspiré réel                  (éq. 1-175)
    P_is = p S_catalogue ln(p2/p)        compression isotherme              (éq. 3-21)
    P = P_is/eta_is                      puissance à l'arbre                (éq. 3-23)

``X_P``, ``Y_S`` : courbe constructeur, air sec à 20 °C et eau à 15 °C. Pour la puissance, donner la courbe ``Y_W``
OU le rendement isotherme ``eta_input`` (0,25 à 0,40 au mieux, vers 60 % de vide, p. 192).
``f1`` : eau plus chaude que 15 °C (figure 1-34) ; ``f2`` : condensation d'un gaz saturé (figure 1-35). Les deux se
lisent sur les figures ou chez le constructeur ; 1 = conditions du catalogue.

SOURCE (``references()``) : Bannwarth 2005, § 1.8.6 et 3.10.

VALIDATION (test/Reference/test_vb103_pump_selection.py), calculé / publié
    Figure 3-38, p. 193 (p/p2 = 0,2 ; 0,4 ; 0,6), courbes lues à 2 % près : puissance isotherme
        2,61 ; 3,53 ; 3,02 / 2,7 ; 3,6 ; 3,1 kW ; rendement 0,28 ; 0,40 ; 0,36 / 0,30 ; 0,41 ; 0,37.
    Example 1.18 f et h, p. 92 et 96 : débit réel 279,2 / 279,21 et 200,8 / 200,79 m3/h.

LIMITES
    * f1 et f2 ne sont pas calculés. Le modèle d'équilibre de Jorisch 2015 (éq. 3.15, p. 45) a été essayé et écarté :
      sur l'exemple 1.18 il multiplie le débit par 2,1 là où Bannwarth donne 1,15.
    * Puissance lue sans tenir compte de f1 et f2, de la densité ni de la viscosité du liquide.
    * Vitesse de la courbe seulement ; aucune extrapolation en pression ; cavitation non contrôlée.
"""
import math

from ThermodynamicCycles.Pump._pump_curve import PumpSelectionError, clear_results, interpolator, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


def isothermal_power(P_suction, S_m3h, P_discharge):
    """Puissance de compression isotherme (W) ; pressions absolues en Pa, débit aspiré en m3/h."""
    positive(P_suction=P_suction, S_m3h=S_m3h, P_discharge=P_discharge)
    if P_discharge <= P_suction:
        raise PumpSelectionError("pression de refoulement supérieure à l'aspiration exigée")
    return P_suction * S_m3h / 3600 * math.log(P_discharge / P_suction)


class Object:
    INTERFACE = {
        'titre': 'Pompe à vide à anneau liquide', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'X_P', 'l': "Pressions d'aspiration de la courbe", 'u': 'Pa', 'defaut': None},
            {'k': 'Y_S', 'l': 'Débits aspirés de la courbe', 'u': 'm3/h', 'defaut': None},
            {'k': 'Y_W', 'l': "Puissances à l'arbre de la courbe", 'u': 'W', 'defaut': None},
            {'k': 'eta_input', 'l': 'Rendement isotherme (sinon : courbe de puissance)', 'u': '-', 'defaut': None},
            {'k': 'P_suction', 'l': "Pression absolue d'aspiration", 'u': 'Pa', 'defaut': None},
            {'k': 'P_discharge', 'l': 'Pression absolue de refoulement', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'f1', 'l': 'Facteur de température du liquide (figure 1-34)', 'u': '-', 'defaut': 1.0},
            {'k': 'f2', 'l': 'Facteur de condensation (figure 1-35)', 'u': '-', 'defaut': 1.0},
            {'k': 'V_required_m3h', 'l': 'Débit à aspirer (vide = non contrôlé)', 'u': 'm3/h', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'S_catalog', 'l': 'Débit aspiré du catalogue', 'u': 'm3/h'},
            {'k': 'S_actual', 'l': 'Débit aspiré réel', 'u': 'm3/h'},
            {'k': 'margin', 'l': 'Débit réel sur débit à aspirer', 'u': '-'},
            {'k': 'W_isothermal', 'l': 'Puissance isotherme', 'u': 'W'},
            {'k': 'W_shaft', 'l': "Puissance à l'arbre", 'u': 'W'},
            {'k': 'eta_is', 'l': 'Rendement isotherme', 'u': '-'}]}

    def __init__(self):
        self.Timestamp = None
        self.X_P = self.Y_S = self.Y_W = self.eta_input = self.P_suction = self.V_required_m3h = None
        self.P_discharge, self.f1, self.f2 = 101325.0, 1.0, 1.0
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(P_suction=self.P_suction, f1=self.f1, f2=self.f2)
        if (self.Y_W is None) == (self.eta_input is None):
            raise PumpSelectionError('donner Y_W OU eta_input')
        courbe = interpolator(self.X_P, self.Y_S, 'courbe de débit aspiré')
        if not self.X_P[0] <= self.P_suction <= self.X_P[-1]:
            raise PumpSelectionError('aspiration %.0f Pa hors de la courbe [%.0f ; %.0f] Pa : non extrapolée'
                                     % (self.P_suction, self.X_P[0], self.X_P[-1]))
        S = float(courbe(self.P_suction))
        W_is = isothermal_power(self.P_suction, S, self.P_discharge)
        if self.eta_input is not None:
            if not 0 < self.eta_input < 1:
                raise PumpSelectionError('eta_input : entre 0 et 1')
            W = W_is / self.eta_input
        else:
            W = float(interpolator(self.X_P, self.Y_W, 'courbe de puissance')(self.P_suction))
            if W <= W_is:
                raise PumpSelectionError("puissance à l'arbre %.0f W <= puissance isotherme %.0f W : courbes "
                                         'incohérentes' % (W, W_is))
        S_actual = S * self.f2 / self.f1
        if self.V_required_m3h is not None:
            positive(V_required_m3h=self.V_required_m3h)
            self.margin = S_actual / self.V_required_m3h
        self.S_catalog, self.S_actual = S, S_actual
        self.W_isothermal, self.W_shaft, self.eta_is = W_is, W, W_is / W
        self.df = build_df(self, {
            'Débit du catalogue (m3/h)': S, 'Débit réel (m3/h)': S_actual, 'Marge': self.margin,
            'Puissance isotherme (W)': W_is, "Puissance à l'arbre (W)": W, 'Rendement isotherme': self.eta_is})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('bannwarth_2005', section='1.8.6 et 3.10', page='88 à 96 et 191 à 193')]
