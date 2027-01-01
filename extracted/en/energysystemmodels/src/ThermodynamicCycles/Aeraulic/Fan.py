# -*- coding: utf-8 -*-
"""Ventilateur à courbe caractéristique : surpression, rendement et puissance
au point de fonctionnement, à toute vitesse (similitude de Rateau).

    Inlet (air aspiré) --> |VENTILATEUR| --> Outlet (air refoulé)

Le débit-masse vient du port amont ; le débit-volume q_v = F / ρ_aspiration
lit sur la courbe constructeur (q_v, Δp_t, η) donnée à la vitesse N_ref et
pour la masse volumique ρ_ref, transposée à la vitesse N et à ρ par les lois
de similitude : q_v ∝ N, Δp ∝ ρ N², P ∝ ρ N³, η invariant
(``Pump.pump_hydraulics.transpose_speed`` RÉUTILISÉ, et
``transpose_power_for_density`` pour ρ ; Mérigoux BM 4 500 § 2).
Puissance à l'arbre P = q_v Δp_t / η ; puissance moteur = P / (1 − pertes de
transmission) (§ 3.4).

HYPOTHÈSES DÉCLARÉES : interpolation LINÉAIRE de la courbe entre ses points,
aucun point hors de la courbe (refus explicite) ; la surpression totale est
portée sur la pression du port (pression dynamique non séparée) ; toute la
puissance à l'arbre passe à l'air (h_s = h_e + P/F, machine adiabatique).
Complément de ``Aeraulic.FanPower`` (bilan de puissance sans courbe).

VALIDATION (test/ThermodynamicCycles/test_ventilateur_courbe.py, 2026-12-02)
--------------------------------------------------------------------------
Mérigoux, *Ventilateurs. Compresseurs*, TI BM 4 500 (1999), § 3.4 p. 28-29
(`merigoux_1999_bm4500`), ventilation d'un banc d'essai : q_m = 2,986 kg/s et
ρ(40 °C) = 1,128 kg/m3 retrouvés (CoolProp 1,1272, −0,07 %) ; au point
q_v 2,78 m3/s, Δp_t 800 Pa, η 0,73 : P = 3 047 W pour « 3 kW » LU sur la
Fig. 39 (+1,6 %), moteur 3 199 W pour 3,15 kW (le livre ajoute 5 % de la
valeur lue, 3 kW). Similitude : q_v ×2, Δp ×4, P ×8 à vitesse double.

VALIDATION (test/Reference/test_vb178_ventilation_jayamaha.py, 25/12/2026, VB178)
---------------------------------------------------------------------------------
L. Jayamaha, *Energy-Efficient Building Systems*, McGraw-Hill, 2007, Example 6.1 p. 158
(`jayamaha_2007`) : 5 m3/s et 20 kW à 1 400 tr/min ; à 1 200 tr/min, sur un réseau quadratique
(``operating_point`` puis ``calculate``), 4,286 m3/s pour 4,3 et 12,595 kW pour 12,6 (−37 %).
Le livre ne donne ni pression ni rendement : résultat identique pour quatre courbes passant par le
point de l'énoncé. Tolérances : 0,02 m3/s et 1e-3.

POINT DE FONCTIONNEMENT (``operating_point``, 2026-12-02) : intersection de la
courbe transposée et de la courbe du réseau Δp = Δp_statique + k q_v²
(résolue par ``brentq`` sur l'étendue de la courbe, refus si elles ne se
coupent pas). Contrôles : le réseau de l'exemple § 3.4 (k = 800 / 2,78²)
redonne le point M (2,78 m3/s, 800 Pa) ; sur un réseau purement quadratique,
le point glisse sur la parabole quand la vitesse change : q_v ∝ N, Δp ∝ N²
(conséquence directe de la similitude, BM 4 500 § 2), vérifié à 1e-9.
"""
from __future__ import annotations

import numpy as np

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Pump import pump_hydraulics
from ThermodynamicCycles.References import cite

CITATION = cite('merigoux_1999_bm4500', page='28-29', note='§ 3.4 exemple général ; § 2 similitude')


class FanCurveError(ValueError):
    """Courbe incomplète, point hors de la courbe ou donnée invalide."""


class Object:
    INTERFACE = {'exemple_entrees': [{'fluide': 'air', 'debit_kg_s': 3.3, 't_c': 20, 'p_bar': 1.01325}], 'titre': 'Ventilateur', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'qv_curve', 'l': 'Courbe : débits', 'u': 'm3/s', 'defaut': [1.5, 2.78, 3.5]}, {'k': 'dp_curve', 'l': 'Courbe : surpressions totales', 'u': 'Pa', 'defaut': [1100.0, 800.0, 550.0]}, {'k': 'eta_curve', 'l': 'Courbe : rendements', 'u': '', 'defaut': [0.8, 0.73, 0.62]}, {'k': 'N_ref', 'l': 'Vitesse de la courbe', 'u': 'tr/min', 'defaut': 2450.0}, {'k': 'rho_ref', 'l': 'Masse volumique de la courbe', 'u': 'kg/m3', 'defaut': 1.128}, {'k': 'N', 'l': 'Vitesse de fonctionnement', 'u': 'tr/min', 'defaut': 2450.0}, {'k': 'transmission_losses', 'l': 'Pertes de transmission', 'u': '', 'defaut': 0.05}], 'choix': [], 'resultats': [{'k': 'qv', 'l': 'Débit', 'u': 'm3/s'}, {'k': 'dp', 'l': 'Surpression totale', 'u': 'Pa'}, {'k': 'eta', 'l': 'Rendement', 'u': ''}, {'k': 'P_shaft', 'l': 'Puissance à l’arbre', 'u': 'W'}, {'k': 'P_motor', 'l': 'Puissance moteur', 'u': 'W'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        self.qv_curve = None       # m3/s, à N_ref
        self.dp_curve = None       # Pa (surpression totale), à N_ref et rho_ref
        self.eta_curve = None      # -, rendement interne (invariant)
        self.N_ref = None          # tr/min de la courbe
        self.rho_ref = None        # kg/m3 de la courbe
        self.N = None              # tr/min de fonctionnement (None = N_ref)
        self.transmission_losses = 0.0   # fraction, donnée (0 = transmission directe, déclaré)
        # résultats
        self.qv = self.dp = self.eta = self.P_shaft = self.P_motor = None
        self.rho_in = None

    def calculate(self):
        if None in (self.qv_curve, self.dp_curve, self.eta_curve, self.N_ref, self.rho_ref):
            raise FanCurveError("ventilateur : courbe (q_v, Δp, η), N_ref et ρ_ref requis")
        q = np.asarray(self.qv_curve, float)
        dp = np.asarray(self.dp_curve, float)
        eta = np.asarray(self.eta_curve, float)
        if not (len(q) == len(dp) == len(eta) >= 2) or np.any(np.diff(q) <= 0):
            raise FanCurveError("courbe : au moins 2 points, débits strictement croissants")
        if np.any(eta <= 0) or np.any(eta > 1):
            raise FanCurveError("rendement hors de ]0 ; 1]")
        if not 0.0 <= self.transmission_losses < 1.0:
            raise FanCurveError("pertes de transmission hors de [0 ; 1[")
        f, P, h, F = self.Inlet.fluid, self.Inlet.P, self.Inlet.h, self.Inlet.F
        if None in (f, P, h, F) or F <= 0:
            raise FanCurveError("état et débit d'aspiration requis")
        self.rho_in = ThermoPropsSI('D', 'P', P, 'H', h, f)
        N = self.N_ref if self.N is None else self.N
        t = pump_hydraulics.transpose_speed(self.N_ref, N, flows=list(q), heads=list(dp))
        q_N = np.asarray(t['flows'])
        dp_N = np.asarray([pump_hydraulics.transpose_power_for_density(x, self.rho_ref, self.rho_in)
                           for x in t['heads']])          # Δp ∝ ρ à similitude donnée
        self.qv = F / self.rho_in
        if not q_N[0] <= self.qv <= q_N[-1]:
            raise FanCurveError("q_v = %.4g m3/s hors de la courbe [%.4g ; %.4g] à %g tr/min"
                                % (self.qv, q_N[0], q_N[-1], N))
        self.dp = float(np.interp(self.qv, q_N, dp_N))
        self.eta = float(np.interp(self.qv, q_N, eta))
        self.P_shaft = self.qv * self.dp / self.eta
        self.P_motor = self.P_shaft / (1.0 - self.transmission_losses)
        self.Outlet.fluid, self.Outlet.F = f, F
        self.Outlet.P = P + self.dp
        self.Outlet.h = h + self.P_shaft / F
        return self


    def _curve_at(self, N, rho):
        q = np.asarray(self.qv_curve, float)
        t = pump_hydraulics.transpose_speed(self.N_ref, N, flows=list(q), heads=list(self.dp_curve))
        dp = [pump_hydraulics.transpose_power_for_density(x, self.rho_ref, rho) for x in t['heads']]
        return np.asarray(t['flows']), np.asarray(dp)

    def operating_point(self, k_system, dp_static=0.0, N=None, rho=None):
        """(q_v m3/s, Δp Pa) à l'intersection de la courbe (vitesse N, masse
        volumique rho ; défauts : N de l'objet, rho_ref) et du réseau
        Δp = dp_static + k_system q_v²."""
        from scipy.optimize import brentq
        if k_system <= 0:
            raise FanCurveError("k du réseau > 0 requis")
        N = (self.N_ref if self.N is None else self.N) if N is None else N
        rho = self.rho_ref if rho is None else rho
        q, dp = self._curve_at(N, rho)
        g = lambda x: float(np.interp(x, q, dp)) - (dp_static + k_system * x * x)
        if g(q[0]) * g(q[-1]) > 0:
            raise FanCurveError("la courbe du ventilateur et celle du réseau ne se coupent pas "
                                "sur [%.4g ; %.4g] m3/s" % (q[0], q[-1]))
        x = brentq(g, q[0], q[-1], xtol=1e-12)
        return x, dp_static + k_system * x * x
