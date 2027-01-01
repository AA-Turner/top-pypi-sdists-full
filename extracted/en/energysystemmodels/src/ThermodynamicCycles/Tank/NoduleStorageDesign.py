# -*- coding: utf-8 -*-
"""Stockage de froid (ou de chaud) par changement de phase en nodules : groupe et volume de cuve (DIMENSIONNEMENT).

La journée type est donnée par 24 puissances appelées (heure 1 : 0 h à 1 h). Le groupe charge la cuve pendant les heures de
charge et alimente directement l'installation le reste du temps, à pleine puissance dès que l'appel dépasse P_r :

    Q_j = P_r (f t_charge + somme sur la production directe de min(1, P/P_r))            f = 1 - r (T_direct - T_charge)
    densité = Q_latent + c_liquide (T_direct - T_st) + c_solide (T_st - T_m)      T_m : moyenne du glycol en charge
    V >= Q_st/densité ; V k_vcr DTLM_charge >= f P_r ; V k_vfu DTLM_décharge + P_r >= P à toute heure

``volume_from`` dit laquelle des trois conditions fixe le volume. Caractéristiques des nodules : table d'un fabricant publiée
par la source, ou ``nodule`` = 'autre' avec les valeurs du produit. ``latent_storage_energy`` donne le bilan d'une masse de
matériau à changement de phase quelconque.

SOURCES (``references()``) : Desmons 2009, § 11.6 à 11.8, p. 357 à 362, et tableau 11.1, p. 346 ; Demirel 2016, éq. 8.2,
p. 330, et Example 8.3, p. 338 et 339.

VALIDATION (test/Reference/test_vb145_nodule_storage.py), calculé / publié
    Desmons 2009, § 11.6 à 11.8, p. 357 à 362 (climatisation, 2 200 kWh par jour, nodules AC.00) : groupe 120,2 / 121 kW en direct
        et 80,6 / 81 kW en charge ; énergie stockée 1 208 / 1 215 kWh ; densité 56,93 / 56,9 kWh/m3 ; volume 21,2 / 21,4 m3 ;
        échange 100,1 / 100 kW en charge et 283 / 286 kW en décharge. La source arrondit le temps de production directe à
        8,2 h et reporte cet arrondi (0,6 à 1,0 %).
    Demirel 2016, Example 8.3, p. 338 et 339 : 60 kg d'octadécane de 20 à 30 °C : 15 708 / 15 708 kJ.

LIMITES
    * Puissances d'échange prises constantes (k_v moyens du fabricant) : elles baissent en fin de charge et de décharge. Pas de
      pertes de cuve, pas de surfusion. Régimes de température constants.
    * Le comportement heure par heure d'une cuve donnée n'est pas simulé.
"""
import math

from scipy.optimize import brentq

from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

#: Desmons 2009, tableau 11.1, p. 346 : (T_st °C, latent kWh/m3, solide, liquide kWh/m3/K, k_v charge, k_v décharge kW/m3/K)
NODULES = {
    'SN.33': (-33.0, 44.6, 0.70, 1.08, 1.60, 2.20), 'SN.29': (-28.9, 39.3, 0.80, 1.15, 1.60, 2.20),
    'SN.26': (-26.2, 47.6, 0.85, 1.20, 1.60, 2.20), 'SN.21': (-21.3, 39.4, 0.70, 1.09, 1.60, 2.20),
    'SN.18': (-18.3, 47.5, 0.90, 1.24, 1.60, 2.20), 'AN.15': (-15.4, 46.4, 0.70, 1.12, 1.15, 1.85),
    'AN.12': (-11.7, 47.7, 0.75, 1.09, 1.15, 1.85), 'AN.10': (-10.4, 49.9, 0.70, 1.07, 1.15, 1.85),
    'AN.06': (-5.5, 44.6, 0.75, 1.10, 1.15, 1.85), 'AN.03': (-2.6, 48.3, 0.80, 1.20, 1.15, 1.85),
    'AC.00': (0.0, 48.4, 0.70, 1.10, 1.15, 1.85), 'AC.27': (27.0, 44.5, 0.86, 1.04, 1.15, 1.85)}


class StorageDesignError(ValueError):
    """Donnée impossible ou installation infaisable."""


def check_positive(**values):
    for name, v in values.items():
        if v is None or not v > 0:
            raise StorageDesignError('%s : valeur > 0 exigée (reçu %r)' % (name, v))


def latent_storage_energy(T_cold, T_hot, T_melt, latent, c_solid, c_liquid):
    """Énergie stockée entre deux températures qui encadrent la fusion (par kg ou par m3, unités des données)."""
    if not T_cold <= T_melt <= T_hot:
        raise StorageDesignError('il faut T_cold <= T_melt <= T_hot (reçu %g, %g, %g °C)' % (T_cold, T_melt, T_hot))
    return c_solid * (T_melt - T_cold) + latent + c_liquid * (T_hot - T_melt)


def lmtd(d1, d2):
    return d1 if abs(d1 - d2) < 1e-9 else (d1 - d2) / math.log(d1 / d2)


class Object:
    INTERFACE = {
        'titre': 'Stockage par nodules (dimensionnement)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'load', 'l': 'Puissances appelées, 24 valeurs horaires', 'u': 'kW', 'defaut': []},
            {'k': 'h_charge_start', 'l': 'Début de charge', 'u': 'h', 'defaut': 17},
            {'k': 'h_charge_end', 'l': 'Fin de charge', 'u': 'h', 'defaut': 8},
            {'k': 'T_direct', 'l': 'Départ du groupe en production directe', 'u': '°C', 'defaut': None},
            {'k': 'T_return', 'l': 'Retour des utilisations', 'u': '°C', 'defaut': None},
            {'k': 'T_charge', 'l': 'Départ du groupe en charge', 'u': '°C', 'defaut': None},
            {'k': 'derate', 'l': "Baisse de puissance par degré d'évaporation", 'u': '1/K', 'defaut': 0.03},
            {'k': 'T_st', 'l': 'Température de changement de phase (autre)', 'u': '°C', 'defaut': None},
            {'k': 'q_latent', 'l': 'Chaleur latente (autre)', 'u': 'kWh/m3', 'defaut': None},
            {'k': 'c_solid', 'l': 'Capacité solide (autre)', 'u': 'kWh/m3/K', 'defaut': None},
            {'k': 'c_liquid', 'l': 'Capacité liquide (autre)', 'u': 'kWh/m3/K', 'defaut': None},
            {'k': 'kv_charge', 'l': "Coefficient d'échange en charge (autre)", 'u': 'kW/m3/K', 'defaut': None},
            {'k': 'kv_discharge', 'l': "Coefficient d'échange en décharge (autre)", 'u': 'kW/m3/K', 'defaut': None}],
        'choix': [{'k': 'nodule', 'l': 'Nodules',
                   'options': ['SN.33', 'SN.29', 'SN.26', 'SN.21', 'SN.18', 'AN.15', 'AN.12', 'AN.10', 'AN.06', 'AN.03', 'AC.00',
                               'AC.27', 'autre'], 'defaut': 'AC.00'}],
        'resultats': [
            {'k': 'V', 'l': 'Volume de cuve', 'u': 'm3'},
            {'k': 'volume_from', 'l': 'Condition qui fixe le volume', 'u': ''},
            {'k': 'P_unit', 'l': 'Puissance du groupe en production directe', 'u': 'W'},
            {'k': 'P_unit_charge', 'l': 'Puissance du groupe en charge', 'u': 'W'},
            {'k': 'E_day', 'l': 'Énergie appelée par jour', 'u': 'kWh'},
            {'k': 'E_stored', 'l': 'Énergie stockée', 'u': 'kWh'},
            {'k': 'density', 'l': 'Densité de stockage', 'u': 'kWh/m3'},
            {'k': 'P_ex_charge', 'l': "Puissance d'échange en charge", 'u': 'W'},
            {'k': 'P_ex_discharge', 'l': "Puissance d'échange en décharge", 'u': 'W'},
            {'k': 'P_peak', 'l': 'Puissance de pointe appelée', 'u': 'W'},
            {'k': 'derating', 'l': 'Rapport des puissances charge sur direct', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        self.load = []
        clear_results(self)

    def _nodule(self):
        if self.nodule in NODULES:
            return NODULES[self.nodule]
        if self.nodule != 'autre':
            raise StorageDesignError('nodule %r : %s ou autre' % (self.nodule, ', '.join(NODULES)))
        check_positive(q_latent=self.q_latent, c_solid=self.c_solid, c_liquid=self.c_liquid, kv_charge=self.kv_charge,
                       kv_discharge=self.kv_discharge)
        if self.T_st is None:
            raise StorageDesignError('T_st : température de changement de phase à renseigner')
        return self.T_st, self.q_latent, self.c_solid, self.c_liquid, self.kv_charge, self.kv_discharge

    def _charge_hours(self):
        """Indices 0 à 23 des heures de charge ; la période peut passer minuit."""
        a, b = self.h_charge_start, self.h_charge_end
        if a != int(a) or b != int(b) or not (0 <= a <= 24 and 0 <= b <= 24) or a % 24 == b % 24:
            raise StorageDesignError('heures de charge : deux heures entières différentes de 0 à 24 (reçu %r et %r)' % (a, b))
        n = int(b - a) % 24
        return {(int(a) + i) % 24 for i in range(n)}

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.load is None or len(self.load) != 24 or any(not p >= 0 for p in self.load) or not sum(self.load) > 0:
            raise StorageDesignError('load : 24 puissances >= 0 exigées, dont une non nulle')
        T_st, latent, c_s, c_l, k_ch, k_dis = self._nodule()
        if not self.T_charge < T_st < self.T_direct < self.T_return:
            raise StorageDesignError('il faut T_charge < T_st < T_direct < T_return (reçu %g, %g, %g, %g °C)'
                                     % (self.T_charge, T_st, self.T_direct, self.T_return))
        f = 1 - self.derate * (self.T_direct - self.T_charge)
        if not 0 < f <= 1:
            raise StorageDesignError('derate = %r : rapport de puissance %.3g hors de 0 à 1' % (self.derate, f))
        charging = self._charge_hours()
        direct = [p for i, p in enumerate(self.load) if i not in charging]
        night = [self.load[i] for i in charging]
        E_day = float(sum(self.load))

        def balance(P):                                           # énergie produite moins énergie appelée, kWh
            return P * f * len(charging) + sum(min(P, p) for p in direct) - E_day
        P_r = brentq(balance, 0.0, E_day / (f * len(charging)), xtol=1e-9 * E_day)
        P_c = f * P_r
        if max(night) > P_c:
            raise StorageDesignError('appel de %.4g kW pendant la charge, plus que le groupe (%.4g kW) : déplacer la charge'
                                     % (max(night), P_c))
        E_st = P_c * len(charging) - sum(night)
        # même débit de glycol : l'écart de température suit la puissance
        T_charge_in = self.T_charge + (self.T_return - self.T_direct) * f
        if not T_charge_in < T_st:
            raise StorageDesignError('retour de la cuve à %.1f °C en charge, au-dessus du changement de phase à %.1f °C : '
                                     'abaisser T_charge' % (T_charge_in, T_st))
        density = latent_storage_energy(0.5 * (self.T_charge + T_charge_in), self.T_direct, T_st, latent, c_s, c_l)
        dt_ch = lmtd(T_st - self.T_charge, T_st - T_charge_in)
        dt_dis = lmtd(self.T_return - T_st, self.T_direct - T_st)
        volumes = {'énergie': E_st / density, 'échange en charge': (P_c - min(night)) / (k_ch * dt_ch),
                   'échange en décharge': max(0.0, max(direct) - P_r) / (k_dis * dt_dis)}
        self.volume_from = max(volumes, key=volumes.get)
        self.V = V = volumes[self.volume_from]
        self.P_unit, self.P_unit_charge, self.P_peak = 1e3 * P_r, 1e3 * P_c, 1e3 * max(self.load)
        self.E_day, self.E_stored, self.density, self.derating = E_day, E_st, density, f
        self.P_ex_charge, self.P_ex_discharge = 1e3 * V * k_ch * dt_ch, 1e3 * V * k_dis * dt_dis
        self.df = build_df(self, {
            'Volume de cuve (m3)': V, 'Volume fixé par': self.volume_from, 'Groupe en direct (kW)': P_r, 'Groupe en charge (kW)': P_c,
            'Énergie du jour (kWh)': E_day, 'Énergie stockée (kWh)': E_st, 'Densité (kWh/m3)': density,
            'Échange en charge (kW)': self.P_ex_charge / 1e3, 'Échange en décharge (kW)': self.P_ex_discharge / 1e3})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('desmons_2009', section='11.6 à 11.8', table='11.1', page='346 et 357 à 362',
                 note='exemple de climatisation 7/12 °C'),
            cite('demirel_2016', chapter='8', page='330, 338 et 339', note='éq. 8.2, Example 8.3')]
