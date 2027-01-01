# -*- coding: utf-8 -*-
"""Palier lisse hydrodynamique : puissance perdue, débit et échauffement de l'huile (COMPORTEMENT, géométrie donnée).

    S = mu N L D/W (R/C)^2  -> excentricité, frottement, fuite, pression (table 8.6)                       éq. 8.38
    Ep = f W 2 pi R N                                                                                      éq. 8.43
    Q  = fuite hydrodynamique QL + débit Qp dû à la pression d'alimentation, combinés selon l'arrivée d'huile
                                                                                                table 8.8 (Martin 1998)
    équilibre thermique : mu prise à Te = T entrée + Ep/(rho cp Q)                                         exemple 8.4

La table est interpolée en log(S) sur l'excentricité et en log(L/D) ; exacte sur ses points. La source avance à la main par
pas d'excentricité de 0,05 ; ici l'équation d'équilibre est résolue (``residual_T``, mesuré).

ARRIVÉE D'HUILE (``feed``) : trou ou rainure axiale à l'opposé de la charge ; rainure axiale au film maximal ; deux rainures
à +/- 90°. PORTS : ``Inlet`` (huile, sa pression est celle d'alimentation), ``Outlet`` (huile sortant à ``P_drain``) ; le
débit d'huile est un résultat. Viscosité : celle du fluide (``Oil_ISO_VG32``...), ou ``mu_inlet`` et ``beta`` si connus :
mu = mu_inlet exp(-beta (T - T entrée)).

REFUS : charge hors de la table (excentricité au-dessus de 0,95 : contact ; sous 0,05 : palier non chargé, instable) ; L/D
hors de 1/8 à 2 ; huile sans surpression ; dimensions de trou ou de rainure hors du domaine de la table 8.8.

SOURCE (``references()``) : Khonsari et Booser 2008, *Applied Tribology*, 2e éd., ch. 8 p. 225 à 242.

VALIDATION (test/Reference/test_vb127_mechanical_drive.py)
    Exemple 8.2 p. 225 à 230, viscosité imposée (S = 0,39) : calculé / publié : excentricité 0,299 / 0,30, fuite 0,717 / 0,718 in3/s,
        f 0,0082 / 0,0082, puissance 4 953 / 4 939 in lbf/s, pression maximale 197 / 197 psi.
    Exemple 8.4 p. 237 à 242, palier essayé par Dowson et al. (1966) : diamètre 102 mm, 11 000 N, 1 500 tr/min, huile à
        36,8 °C et 0,276 MPa. Calculé / publié / MESURÉ : puissance 544 / 538 W ; débit 24,2 / 24,2 / 26,2 cm3/s ; huile en
        sortie 50,2 / 50 / 47 °C ; force de frottement 67,8 / 67,4 / 64,4 N ; couple 3,46 / 3,42 / 3,39 N m ; pression
        maximale 3,77 / 3,60 / 3,5 MPa ; excentricité 0,574 / 0,58. Pression : la source arrondit la pression réduite à 13.
        La masse thermique de Oil_ISO_VG32 (1,684 MJ/m3 K) est 2 % sous celle de l'exemple (1,72).

LIMITES : charge et vitesse constantes, régime laminaire, arbre et coussinet alignés ; toute la chaleur part avec l'huile
(aucune perte par le corps du palier) ; pas de critère de stabilité (fouettement) ni de coussinet à lobes ou à patins.
"""
import math

import numpy as np
from scipy.optimize import brentq

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.FluidPort.oil_properties import OilPropertyError
from ThermodynamicCycles.MechanicalDrive._journal_table import ECCENTRICITY, TABLE_8_6
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

FEEDS = ('rainure opposée à la charge', 'trou opposé à la charge', 'rainure au film maximal', 'deux rainures à 90°')
#: Échauffement maximal exploré (K)
DT_MAX = 200.0


class BearingError(ValueError):
    """Palier hors du domaine de la source."""


class OverloadedBearingError(BearingError):
    """Excentricité au-dessus de 0,95."""


class UnloadedBearingError(BearingError):
    """Excentricité sous 0,05."""


def _row(ratio, column, log):
    """Colonne de la table 8.6 pour un L/D quelconque (interpolation en log L/D)."""
    keys = sorted(TABLE_8_6)
    values = np.array([[r[column] for r in TABLE_8_6[k]] for k in keys], dtype=float)
    if log:
        values = np.log(values)
    x = np.log(keys)
    return np.array([np.interp(math.log(ratio), x, values[:, j]) for j in range(values.shape[1])])


def performance(S, ratio):
    """Table 8.6 : (excentricité, QL réduit, (R/C) f, Pmax réduite, phi en degrés) pour S et L/D."""
    if not 0.125 - 1e-12 <= ratio <= 2 + 1e-12:
        raise BearingError("L/D = %.3g : la table 8.6 couvre 0,125 à 2" % ratio)
    log_S = _row(ratio, 0, True)
    if math.log(S) < log_S[-1]:
        raise OverloadedBearingError("palier surchargé : S = %.3g sous %.3g, excentricité au-dessus de 0,95"
                                     % (S, math.exp(log_S[-1])))
    if math.log(S) > log_S[0]:
        raise UnloadedBearingError("palier trop peu chargé : S = %.3g au-dessus de %.3g, excentricité sous 0,05"
                                   % (S, math.exp(log_S[0])))
    eps = float(np.interp(math.log(S), log_S[::-1], ECCENTRICITY[::-1]))

    def at(column, log):
        v = float(np.interp(eps, ECCENTRICITY, _row(ratio, column, log)))
        return math.exp(v) if log else v
    return eps, at(1, False), at(2, True), at(3, True), at(5, False)


class Object:
    INTERFACE = {
        'titre': 'Palier lisse hydrodynamique',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'load', 'l': 'Charge radiale', 'u': 'N', 'defaut': None},
            {'k': 'speed_rpm', 'l': 'Vitesse de rotation', 'u': 'tr/min', 'defaut': None},
            {'k': 'D', 'l': "Diamètre de l'arbre", 'u': 'm', 'defaut': None},
            {'k': 'L', 'l': 'Longueur du palier', 'u': 'm', 'defaut': None},
            {'k': 'C', 'l': 'Jeu radial', 'u': 'm', 'defaut': None},
            {'k': 'groove_length', 'l': 'Longueur de la rainure (ou diamètre du trou)', 'u': 'm', 'defaut': None},
            {'k': 'groove_width', 'l': 'Largeur de la rainure', 'u': 'm', 'defaut': None},
            {'k': 'P_drain', 'l': "Pression à la sortie de l'huile", 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'mu_inlet', 'l': "Viscosité à l'entrée (vide = celle du fluide)", 'u': 'Pa.s', 'defaut': None},
            {'k': 'beta', 'l': 'Coefficient température-viscosité', 'u': '1/K', 'defaut': None}],
        'choix': [{'k': 'feed', 'l': "Arrivée d'huile", 'defaut': 'rainure opposée à la charge',
                   'options': ['rainure opposée à la charge', 'trou opposé à la charge', 'rainure au film maximal',
                               'deux rainures à 90°']}],
        'resultats': [
            {'k': 'power_loss', 'l': 'Puissance perdue', 'u': 'W'},
            {'k': 'oil_volume_flow', 'l': "Débit d'huile", 'u': 'm3/s'},
            {'k': 'oil_mass_flow', 'l': "Débit d'huile", 'u': 'kg/s'},
            {'k': 'dT_oil', 'l': "Échauffement de l'huile", 'u': 'K'},
            {'k': 'T_oil_out', 'l': "Huile en sortie (et température effective)", 'u': 'K'},
            {'k': 'eccentricity', 'l': 'Excentricité relative', 'u': ''},
            {'k': 'h_min', 'l': "Épaisseur minimale du film", 'u': 'm'},
            {'k': 'P_max', 'l': 'Pression maximale du film (relative)', 'u': 'Pa'},
            {'k': 'attitude_angle', 'l': 'Angle de calage', 'u': 'deg'},
            {'k': 'friction_force', 'l': 'Force de frottement', 'u': 'N'},
            {'k': 'torque', 'l': 'Couple de frottement', 'u': 'N.m'},
            {'k': 'sommerfeld', 'l': 'Nombre de Sommerfeld', 'u': ''},
            {'k': 'mu_effective', 'l': 'Viscosité effective', 'u': 'Pa.s'},
            {'k': 'residual_T', 'l': "Résidu de l'équilibre thermique", 'u': 'K'}],
        'exemple_entrees': [{'fluide': 'Oil_ISO_VG32', 'debit_kg_s': 0.02, 't_c': 36.8, 'p_bar': 3.773}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.load = self.speed_rpm = self.D = self.L = self.C = None
        self.groove_length = self.groove_width = self.mu_inlet = self.beta = None
        self.P_drain = 101325.0
        self.feed = FEEDS[0]
        clear_results(self)

    def _check(self):
        for name in ('load', 'speed_rpm', 'D', 'L', 'C', 'P_drain', 'groove_length'):
            v = getattr(self, name)
            if v is None or not v > 0:
                raise BearingError("%s : valeur > 0 exigée (reçu %r)" % (name, v))
        if self.feed not in FEEDS:
            raise BearingError("feed = %r : %s" % (self.feed, ' ; '.join(FEEDS)))
        if (self.mu_inlet is None) != (self.beta is None):
            raise BearingError("mu_inlet et beta vont ensemble : donner les deux, ou aucun")
        for name in ('mu_inlet', 'beta'):
            v = getattr(self, name)
            if v is not None and not v > 0:
                raise BearingError("%s : valeur > 0 exigée, ou vide (reçu %r)" % (name, v))
        if self.C >= 0.05 * self.D:
            raise BearingError("jeu radial de %g m pour un arbre de %g m : ce n'est plus un palier lisse" % (self.C, self.D))
        r = self.groove_length / self.L
        low, high = {FEEDS[0]: (0.0, 0.95), FEEDS[1]: (0.1, 0.25)}.get(self.feed, (0.3, 0.8))
        if not low <= r <= high:
            raise BearingError("rainure ou trou de %.2f fois la longueur du palier : %.2f à %.2f admis pour « %s »"
                               % (r, low, high, self.feed))
        if self.feed != FEEDS[1] and (self.groove_width is None or not 0 < self.groove_width < self.D):
            raise BearingError("groove_width : valeur entre 0 et D exigée (reçu %r)" % (self.groove_width,))
        if self.Inlet.P is None or self.Inlet.h is None:
            raise BearingError("Inlet : huile non définie (fluide, pression, température)")
        if self.Inlet.P <= self.P_drain:
            raise BearingError("huile à %.3g bar, sans surpression sur la sortie (%.3g bar) : palier non alimenté"
                               % (self.Inlet.P / 1e5, self.P_drain / 1e5))

    def _oil_flow(self, eps, leak, phi, N, mu_in):
        """Débit total (m3/s), table 8.8 ; ``leak`` : QL réduit de la table 8.6."""
        ratio, r, P_s = self.L / self.D, self.groove_length / self.L, self.Inlet.P - self.P_drain
        cos, sin = math.cos(math.radians(phi)), math.sin(math.radians(phi))
        Q_L = 0.5 * math.pi * N * self.D * self.L * self.C * leak
        if self.feed == FEEDS[1]:
            f_g = 0.675 * (r + 0.4) ** 1.75
        else:
            w = self.groove_width / self.D
            f_g = (1.25 - 0.25 * r) / (3 * (1 / r - 1) ** (1.0 / 3.0)) + w / (3 * ratio * (1 - r))
        if self.feed == FEEDS[2]:
            Q_L *= 0.965
            film = (1 + eps) ** 3
        elif self.feed == FEEDS[3]:
            f_2 = 0.25 + 0.73 * ratio ** -0.035 * (1 - eps) ** (0.73 * ratio ** 0.66)
            Q_L *= f_2 / 10 ** (0.444 * ratio ** 0.35 * w ** 1.2 * (1 + 1.11 * eps))
            film = (1 + eps * cos) ** 3 + (1 - eps * sin) ** 3
        else:
            film = (1 + eps * cos) ** 3
        Q_p = f_g * film * P_s * self.C ** 3 / mu_in
        Q_m = Q_L + Q_p - 0.3 * math.sqrt(Q_L * Q_p)
        if self.feed in FEEDS[:2]:
            s = 0.6 if self.feed == FEEDS[1] else 0.75 * r ** 0.7 + 0.4     # 0,75 : table 8.8 et exemple 8.4
            return Q_m ** s * Q_p ** (1 - s)
        return Q_m * r ** (0.27 * (Q_L / Q_p) ** 0.27)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self._check()
        p, N, R = self.Inlet, self.speed_rpm / 60.0, 0.5 * self.D
        T_in = ThermoPropsSI('T', 'P', p.P, 'H', p.h, p.fluid)
        rho = ThermoPropsSI('D', 'P', p.P, 'T', T_in, p.fluid)

        def viscosity(T):
            if self.mu_inlet is not None:
                return self.mu_inlet * math.exp(-self.beta * (T - T_in))
            return ThermoPropsSI('V', 'P', p.P, 'T', T, p.fluid)

        def state(T):
            mu = viscosity(T)
            S = mu * N * self.L * self.D / self.load * (R / self.C) ** 2
            eps, leak, friction, P_red, phi = performance(S, self.L / self.D)
            force = friction * self.C / R * self.load
            loss = force * 2 * math.pi * R * N
            Q = self._oil_flow(eps, leak, phi, N, viscosity(T_in))
            h2 = p.h + loss / (rho * Q)
            return dict(mu=mu, S=S, eps=eps, phi=phi, force=force, loss=loss, Q=Q, h2=h2,
                        P_max=mu * N * (R / self.C) ** 2 * P_red + p.P - self.P_drain,
                        T_out=ThermoPropsSI('T', 'P', self.P_drain, 'H', h2, p.fluid))

        # On monte depuis T entrée jusqu'à encadrer l'équilibre. La viscosité baisse en montant : trop peu chargé, on
        # monte encore ; surchargé, on réduit le pas, et le refus n'est rendu que si l'équilibre n'est pas avant.
        low, T_try, step, light = None, T_in, 5.0, None
        while True:
            if T_try > T_in + DT_MAX:
                raise light or BearingError("pas d'équilibre thermique sous %.0f K d'échauffement" % DT_MAX)
            try:
                g = state(T_try)['T_out'] - T_try
            except UnloadedBearingError as e:
                light = e
            except OilPropertyError:
                # huile hors de son domaine avant l'équilibre : la cause est la charge trop faible, si c'est elle
                # qui a fait monter la recherche ; sinon le refus de l'huile est le bon.
                if low is None and light is not None:
                    raise light
                raise
            except OverloadedBearingError:
                step *= 0.5
                if low is None or step < 1e-3:
                    raise
                T_try = low + step
                continue
            else:
                if g <= 0:
                    break
                low = T_try
            T_try += step
        if low is None:                 # échauffement trop faible pour ramener le palier dans la table
            raise light
        T = brentq(lambda t: state(t)['T_out'] - t, low, T_try, xtol=1e-7)
        s = state(T)
        self.residual_T = s['T_out'] - T
        self.power_loss, self.oil_volume_flow, self.oil_mass_flow = s['loss'], s['Q'], rho * s['Q']
        self.T_oil_out, self.dT_oil = s['T_out'], s['T_out'] - T_in
        self.eccentricity, self.h_min = s['eps'], self.C * (1 - s['eps'])
        self.P_max, self.attitude_angle = s['P_max'], s['phi']
        self.friction_force, self.torque = s['force'], s['force'] * R
        self.sommerfeld, self.mu_effective = s['S'], s['mu']
        self.Outlet.fluid = p.fluid
        self.Outlet.h, self.Outlet.F, self.Outlet.P = s['h2'], self.oil_mass_flow, self.P_drain
        self.df = build_df(self, {
            'Puissance perdue (W)': self.power_loss, "Débit d'huile (L/min)": 6e4 * self.oil_volume_flow,
            "Échauffement de l'huile (K)": self.dT_oil, 'Huile en sortie (°C)': self.T_oil_out - 273.15,
            'Excentricité relative': self.eccentricity, 'Film minimal (µm)': 1e6 * self.h_min,
            'Pression maximale (MPa)': 1e-6 * self.P_max, 'Couple de frottement (N.m)': self.torque})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('khonsari_booser_2008', chapter='8', page='225 à 242', note='tables 8.6 et 8.8, exemples 8.2 et 8.4')]
