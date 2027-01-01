# -*- coding: utf-8 -*-
"""Débit volumique à aspirer par une pompe à vide (BILAN).

Mélange de gaz parfaits, aux conditions d'aspiration :

    V = somme(m_i/M_i) R T / p                                              (éq. 1-172)
    gaz saturé en vapeur : n_v = n_gaz p_v/(p - p_v)                        (éq. 1-151)

``m_dot`` et ``M`` : débits et masses molaires des constituants (fuites d'air comprises). ``saturation`` = 'sature' :
ces constituants sont les gaz secs et la vapeur de ``vapor`` s'y ajoute à saturation (pression de CoolProp).

SOURCE (``references()``) : Bannwarth 2005, § 1.8.6, p. 81 à 96.

VALIDATION (test/Reference/test_vb103_pump_selection.py), calculé / publié
    Example 1.17, p. 82-85 (méthanol, air, vapeur d'eau ; 65,7 mbar, 12 °C) : 1189 / 1188,5 m3/h.
    Example 1.18, p. 86-88 (12 kg/h d'air saturé, 100 mbar, 35 °C) : vapeur 9,60 / 9,56 kg/h ; volume 242,5 / 241,84 m3/h.
    Example 1.18 h, p. 95-96 (après condenseur à 30 °C) : 5,50 / 5,48 kg/h ; 181,3 / 180,71 m3/h.
    Écart de 0,3 à 0,4 % : tables de vapeur du livre (56,23 et 42,43 mbar ; CoolProp 56,29 et 42,47) et M arrondies.

LIMITES : gaz parfaits ; taux de fuite à fournir (tables 6-2 et 6-3 du livre).
"""
from CoolProp.CoolProp import PropsSI

from ThermodynamicCycles.Pump._pump_curve import PumpSelectionError, clear_results, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

R = 8314.462618      # J/(kmol.K)


class Object:
    INTERFACE = {
        'titre': 'Débit à aspirer sous vide', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_dot', 'l': 'Débits massiques des constituants', 'u': 'kg/s', 'defaut': None},
            {'k': 'M', 'l': 'Masses molaires des constituants', 'u': 'kg/kmol', 'defaut': None},
            {'k': 'P_suction', 'l': "Pression absolue d'aspiration", 'u': 'Pa', 'defaut': None},
            {'k': 'T_suction', 'l': "Température d'aspiration", 'u': '°C', 'defaut': None},
            {'k': 'vapor', 'l': 'Vapeur à saturation (nom CoolProp)', 'u': '', 'defaut': 'Water'}],
        'choix': [{'k': 'saturation', 'l': 'État du gaz', 'options': ['sec', 'sature'], 'defaut': 'sec'}],
        'resultats': [
            {'k': 'n_dot', 'l': 'Débit molaire total', 'u': 'kmol/s'},
            {'k': 'P_vapor', 'l': 'Pression partielle de la vapeur ajoutée', 'u': 'Pa'},
            {'k': 'm_vapor', 'l': 'Débit de vapeur ajoutée', 'u': 'kg/s'},
            {'k': 'V_dot_m3h', 'l': 'Débit volumique à aspirer', 'u': 'm3/h'}]}

    def __init__(self):
        self.Timestamp = None
        self.m_dot = self.M = self.P_suction = self.T_suction = None
        self.vapor, self.saturation = 'Water', 'sec'
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(P_suction=self.P_suction)
        if self.T_suction is None or not self.T_suction > -273.15:
            raise PumpSelectionError("T_suction : température d'aspiration exigée (°C)")
        if not self.m_dot or not self.M or len(self.m_dot) != len(self.M):
            raise PumpSelectionError('m_dot et M : deux listes de même longueur exigées')
        for m, M in zip(self.m_dot, self.M):
            positive(m_dot=m, M=M)
        if self.saturation not in ('sec', 'sature'):
            raise PumpSelectionError("saturation : 'sec' ou 'sature'")
        T = self.T_suction + 273.15
        n, pv, mv = sum(m / M for m, M in zip(self.m_dot, self.M)), 0.0, 0.0
        if self.saturation == 'sature':
            if not isinstance(self.vapor, str) or not self.vapor:
                raise PumpSelectionError('vapor : nom CoolProp exigé (reçu %r)' % (self.vapor,))
            pv = PropsSI('P', 'T', T, 'Q', 1, self.vapor)
            if pv >= self.P_suction:
                raise PumpSelectionError('pression de vapeur %.0f Pa >= pression d\'aspiration : le liquide bout, '
                                         'aucun débit fini' % pv)
            nv = n * pv / (self.P_suction - pv)
            mv = nv * PropsSI('M', self.vapor) * 1000
            n += nv
        self.n_dot, self.P_vapor, self.m_vapor = n, pv, mv
        self.V_dot_m3h = 3600 * n * R * T / self.P_suction
        self.df = build_df(self, {
            'Débit molaire (kmol/h)': 3600 * n, 'Pression de vapeur (Pa)': pv, 'Vapeur ajoutée (kg/h)': 3600 * mv,
            'Débit à aspirer (m3/h)': self.V_dot_m3h})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('bannwarth_2005', section='1.8.6', page='81 à 96', note='Examples 1.17 et 1.18')]
