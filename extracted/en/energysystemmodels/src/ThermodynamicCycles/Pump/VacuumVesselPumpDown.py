# -*- coding: utf-8 -*-
"""Temps de vidage d'une enceinte par une pompe à vide (COMPORTEMENT, transitoire).

    V dp/dt = -S(p) (p - p_ult) + q_leak   ->   t = V integrale dp / [S (p - p_ult) - q_leak]

À débit constant, sans fuite : t = V/S ln(p1/p2) (éq. 6-1).
``X_P``, ``Y_S`` : débit aspiré au droit de l'enceinte selon la pression. ``curve`` :
    'paliers'   Y_S[i] vaut de X_P[i] à X_P[i+1], et le dernier au-delà (pompes en relais ; un seul point = constant)
    'lineaire'  interpolation entre les points, sans extrapolation
``P_ultimate`` : pression limite de la pompe, à laisser à 0 si la courbe tombe déjà à zéro vers cette pression.

SOURCE (``references()``) : Bannwarth 2005, § 6.2, p. 332 à 335.

VALIDATION (test/Reference/test_vb103_pump_selection.py), calculé / publié
    Example 6.1, p. 333 (0,5 m3 ; 10 puis 150 m3/h ; 760 à 0,01 Torr) : 8,16 + 1,70 = 9,87 / 8,16 + 1,70 = 9,86 min.
    Example 6.2, p. 333-335 (2 m3, 60 m3/h, pression limite 0,03 mbar) : 19,1 / 18,5 min, lu sur un abaque
        annoncé à 15 % près.

LIMITES
    * Enceinte propre et sèche, gaz à température constante, régime visqueux ; dégazage non compté.
    * Aucune marge ajoutée : le livre en prend 35 % sur l'exemple 6.2.
"""
import math

from scipy.integrate import quad

from ThermodynamicCycles.Pump._pump_curve import PumpSelectionError, clear_results, not_negative, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


class Object:
    INTERFACE = {
        'titre': "Vidage d'une enceinte sous vide", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'V', 'l': "Volume de l'enceinte", 'u': 'm3', 'defaut': None},
            {'k': 'P_start', 'l': 'Pression absolue initiale', 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'P_end', 'l': 'Pression absolue visée', 'u': 'Pa', 'defaut': None},
            {'k': 'X_P', 'l': 'Pressions de la courbe', 'u': 'Pa', 'defaut': None},
            {'k': 'Y_S', 'l': 'Débits aspirés', 'u': 'm3/h', 'defaut': None},
            {'k': 'P_ultimate', 'l': 'Pression limite de la pompe', 'u': 'Pa', 'defaut': 0.0},
            {'k': 'q_leak', 'l': 'Fuite', 'u': 'Pa.m3/s', 'defaut': 0.0}],
        'choix': [{'k': 'curve', 'l': 'Lecture de la courbe', 'options': ['paliers', 'lineaire'],
                   'defaut': 'paliers'}],
        'resultats': [
            {'k': 't', 'l': 'Temps de vidage', 'u': 's'},
            {'k': 't_steps', 'l': 'Temps de chaque tronçon, de la haute à la basse pression', 'u': 's'},
            {'k': 'P_floor', 'l': 'Pression que la fuite empêche de franchir', 'u': 'Pa'}]}

    def __init__(self):
        self.Timestamp = None
        self.V = self.P_end = self.X_P = self.Y_S = None
        self.P_start, self.P_ultimate, self.q_leak, self.curve = 101325.0, 0.0, 0.0, 'paliers'
        clear_results(self)

    def _segments(self):
        """Tronçons (p bas, p haut, S bas, S haut) couvrant [P_end ; P_start], pressions croissantes."""
        x, y = self.X_P, self.Y_S
        if not x or not y or len(x) != len(y):
            raise PumpSelectionError('X_P et Y_S : deux listes de même longueur exigées')
        not_negative(X_P=x[0])
        if any(b <= a for a, b in zip(x, x[1:])):
            raise PumpSelectionError('X_P : pressions strictement croissantes exigées')
        for s in y:
            positive(Y_S=s)
        if self.P_end < x[0]:
            raise PumpSelectionError('P_end = %.4g Pa sous la première pression de la courbe' % self.P_end)
        paliers = self.curve == 'paliers'
        if not paliers and self.P_start > x[-1]:
            raise PumpSelectionError('P_start = %.4g Pa au-delà de la courbe : non extrapolée' % self.P_start)
        bornes = list(zip(x, list(x[1:]) + [math.inf])) if paliers else list(zip(x, x[1:]))
        out = []
        for i, (a, b) in enumerate(bornes):
            lo, hi = max(a, self.P_end), min(b, self.P_start)
            if hi <= lo:
                continue
            if paliers:
                out.append((lo, hi, y[i], y[i]))
            else:
                pente = (y[i + 1] - y[i]) / (b - a)
                out.append((lo, hi, y[i] + pente * (lo - a), y[i] + pente * (hi - a)))
        return out

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(V=self.V, P_start=self.P_start, P_end=self.P_end)
        not_negative(P_ultimate=self.P_ultimate, q_leak=self.q_leak)
        if self.P_end >= self.P_start:
            raise PumpSelectionError('P_end doit être inférieure à P_start')
        if self.curve not in ('paliers', 'lineaire'):
            raise PumpSelectionError("curve : 'paliers' ou 'lineaire'")
        temps, plancher = [], 0.0
        for lo, hi, s_lo, s_hi in reversed(self._segments()):
            s_lo, s_hi = s_lo / 3600, s_hi / 3600

            def speed(p):
                return s_lo + (s_hi - s_lo) * (p - lo) / (hi - lo)

            # S(p)(p - p_ult) est un trinôme : ses extrêmes sont aux bornes ou au sommet
            points = [lo, hi]
            a = (s_hi - s_lo) / (hi - lo)
            if a:
                sommet = (self.P_ultimate + lo - s_lo / a) / 2
                if lo < sommet < hi:
                    points.append(sommet)
            for p in points:
                limite = self.P_ultimate + self.q_leak / speed(p)
                if p <= limite * (1 + 1e-12):
                    raise PumpSelectionError('pression %.4g Pa inatteignable : la pompe plafonne à %.4g Pa '
                                             '(pression limite et fuite)' % (self.P_end, limite))
            plancher = self.P_ultimate + self.q_leak / s_lo
            if s_lo == s_hi:
                t = self.V / s_lo * math.log((hi - plancher) / (lo - plancher))
            else:
                t = quad(lambda u: self.V * math.exp(u) / (speed(math.exp(u)) * (math.exp(u) - self.P_ultimate)
                                                          - self.q_leak),
                         math.log(lo), math.log(hi), epsabs=0, epsrel=1e-10, limit=200)[0]
            temps.append(t)
        self.t, self.t_steps, self.P_floor = sum(temps), temps, plancher
        self.df = build_df(self, {
            'Temps de vidage (min)': self.t / 60, 'Tronçons (min)': [t / 60 for t in temps],
            'Pression plancher (Pa)': plancher})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('bannwarth_2005', section='6.2', page='332 à 335', note='Examples 6.1 et 6.2')]
