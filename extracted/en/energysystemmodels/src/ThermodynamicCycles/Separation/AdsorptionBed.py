# -*- coding: utf-8 -*-
"""Lit fixe d'adsorption EXISTANT : courbe de percée, durée avant percée et part du lit utilisée (COMPORTEMENT).

Un polluant ou une humidité en faible teneur, isotherme linéaire, vitesse de transfert dq/dt = k (q* - q) :

    xi  = k rho_b q_e L/(c_0 u_s)              nombre d'unités de transfert du lit
    tau = k (t - eps L/u_s)                    temps réduit, compté après le passage du gaz
    t_stoechio = eps L/u_s + rho_b q_e L/(c_0 u_s)      durée d'un lit idéal, front raide

``method`` :
    exacte        c/c_0 = J(xi, tau) d'Anzelius, calculée par la loi du khi-deux décentré (scipy) ;
    klinkenberg   c/c_0 = ½[1 + erf(√tau - √xi + 1/(8√tau) + 1/(8√xi))], approximation usuelle (moins de 0,6 % pour xi > 2) ;
    wheeler       t = q_e/(Q c_0) [W - (rho_b Q/K_v) ln(c_0/c - 1)] : masse W, constante de vitesse globale K_v.

``q_e`` est la charge d'équilibre à la teneur d'ENTRÉE. Dimensionnement : ``AdsorptionBedDesign``.

SOURCES (``references()``) : Seader, Henley et Roper 2011, § 15.3, équations de Klinkenberg, p. 602 à 604 ; Couper 2010, Example
15.2, p. 532 ; Tan 2014, § 5.1, p. 126 à 131.

VALIDATION (test/Reference/test_vb145_adsorption_bed.py), calculé / publié
    Seader 2011, Example 15.13, p. 603 et 604 (benzène dans l'air sur gel de silice, 6 ft) : NTU 32,1 / 32,2 ; durée idéale 156,0 /
        155 min ; percée à 5 % 96,4 / 97,1 min (-0,8 %, la source arrondit tau à 20) ; charge moyenne 61,4 / 61,6 %. Lit de
        30 ft : 641,0 / 641 min. Table de c/c_0 et de q/q_e à tau = 20 : 16 valeurs retrouvées à 1e-5 (klinkenberg) ; la
        solution exacte s'en écarte de 2e-4 au plus.
    Couper 2010, Example 15.2, p. 532 (hexane, 3,58 ft) : NTU 64,82 / 64,82 ; dix points de la courbe de percée, de 1 à 99 % :
        +0,9 à +4,3 % sur la durée ; la source lit c/c_0 sur un abaque. Part utilisée à 1 % : 62,8 / 62,1 %.
    Tan 2014, Example 5.3, p. 130 et 131 (wheeler) : voir ``AdsorptionBedDesign``.
    Conservation : la masse adsorbée égale l'intégrale de Q (c_0 - c) dt, moins le gaz des vides, à 1e-4 près.

LIMITES
    * Isotherme linéaire entre 0 et c_0. Isotherme favorable (Langmuir, Freundlich) : le front réel est plus raide, la percée
      calculée ici arrive plus tôt (côté sûr) ; défavorable : l'inverse.
    * Isotherme et adiabatique non distingués : teneur assez faible pour négliger l'échauffement ; pas de dispersion axiale ;
      un seul adsorbat ; lit neuf ou entièrement régénéré.
"""
import math

import numpy as np
from scipy.optimize import brentq
from scipy.special import erf
from scipy.stats import ncx2

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Hydraulic import ErgunPackedBed
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

METHODS = ('exacte', 'klinkenberg', 'wheeler')
XI_MAX = 5000.0


class AdsorptionBedError(ValueError):
    """Donnée impossible ou hors du domaine du modèle."""


def check_positive(**values):
    for name, v in values.items():
        if v is None or not v > 0:
            raise AdsorptionBedError('%s : valeur > 0 exigée (reçu %r)' % (name, v))


def gas_ratio(xi, tau, method='exacte'):
    """c/c_0 à la profondeur réduite xi et au temps réduit tau."""
    if tau <= 0:
        return math.exp(-xi) if tau == 0 and method == 'exacte' else 0.0
    if xi <= 0:
        return 1.0
    if method == 'klinkenberg':                                   # sous 1/8, le terme 1/(8√x) remonterait
        a, b = math.sqrt(max(tau, 0.125)), math.sqrt(max(xi, 0.125))
        return 0.5 * (1 + float(erf(a - b + 1 / (8 * a) + 1 / (8 * b))))
    return float(ncx2.sf(2 * xi, 2, 2 * tau))


def solid_ratio(xi, tau, method='exacte'):
    """q/q_e à la profondeur réduite xi et au temps réduit tau (xi : nombre ou tableau)."""
    xi = np.asarray(xi, dtype=float)
    if tau <= 0:
        return 0.0 * xi
    if method == 'klinkenberg':
        a, b = math.sqrt(tau), np.sqrt(np.maximum(xi, 1e-12))
        return 0.5 * (1 + erf(a - b - 1 / (8 * a) - 1 / (8 * b)))
    return ncx2.cdf(2 * tau, 2, 2 * np.maximum(xi, 1e-12))


def mean_loading(xi, tau, method='exacte'):
    """Charge moyenne du lit, rapportée à q_e (quadrature de Gauss)."""
    x, w = np.polynomial.legendre.leggauss(64)
    edges = np.linspace(0.0, xi, 9)
    total = sum(0.5 * (b - a) * np.sum(w * solid_ratio(0.5 * (b - a) * x + 0.5 * (a + b), tau, method))
                for a, b in zip(edges, edges[1:]))
    return float(total / xi)


def reduced_breakthrough(xi, ratio, method='exacte'):
    """Temps réduit tau auquel c/c_0 atteint ``ratio`` en sortie du lit."""
    if xi > XI_MAX:
        raise AdsorptionBedError('%.3g unités de transfert : plus de %g, prendre le lit idéal (t_stoich)' % (xi, XI_MAX))
    if gas_ratio(xi, 1e-9, method) >= ratio:
        return 0.0
    hi = xi + 10 * math.sqrt(xi) + 20
    return brentq(lambda tau: gas_ratio(xi, tau, method) - ratio, 1e-9, hi, xtol=1e-10 * hi)


class BedModel:
    """Grandeurs communes au lit donné et au dimensionnement, pour une longueur ``L``."""

    def __init__(self, m, Q, area, L):
        self.u, self.L, self.ratio, self.method = Q / area, L, m.c_ratio, m.method
        self.W = m.rho_b * area * L
        self.t_gas = m.void_fraction * L / self.u
        self.t_stoich = self.t_gas + self.W * m.q_e / (Q * m.c_in)
        self.xi = self.k = self.slope = None
        if m.method == 'wheeler':
            check_positive(K_v=m.K_v)
            self.slope = m.rho_b * Q / m.K_v                      # kg par unité de ln(c0/c - 1)
            self.rate = Q * m.c_in / m.q_e                        # kg d'adsorbant saturés par seconde
            self.xi = self.W / self.slope
        else:
            check_positive(k_ads=m.k_ads)
            self.k = m.k_ads
            self.xi = self.k * (self.t_stoich - self.t_gas)

    def breakthrough(self):
        """Durée (s) avant que c/c_0 atteigne la valeur admise."""
        if self.method == 'wheeler':
            return max(0.0, (self.W - self.slope * math.log(1 / self.ratio - 1)) / self.rate)
        tau = reduced_breakthrough(self.xi, self.ratio, self.method)
        return self.t_gas + tau / self.k if tau > 0 else 0.0

    def state(self, t):
        """(c/c_0 en sortie, charge moyenne/q_e) après la durée t."""
        if self.method == 'wheeler':
            x = (self.W - self.rate * t) / self.slope
            # polluant retenu : intégrale de 1 - c/c0 dans le temps
            held = self.rate * t - self.slope * (np.logaddexp(0, -x) - np.logaddexp(0, -self.W / self.slope))
            return 1 / (1 + math.exp(min(x, 700))), float(held / self.W)
        tau = self.k * (t - self.t_gas)
        return gas_ratio(self.xi, tau, self.method), mean_loading(self.xi, tau, self.method) if tau > 0 else 0.0


def check_common(m):
    if m.method not in METHODS:
        raise AdsorptionBedError('method = %r : %s' % (m.method, ', '.join(METHODS)))
    check_positive(rho_b=m.rho_b, void_fraction=m.void_fraction, c_in=m.c_in, q_e=m.q_e, c_ratio=m.c_ratio)
    if not m.void_fraction < 1 or not m.c_ratio < 1:
        raise AdsorptionBedError('void_fraction et c_ratio : entre 0 et 1 (reçu %g et %g)' % (m.void_fraction, m.c_ratio))


def volume_flow(m):
    """Débit volumique (m3/s) : courant relié, sinon ``Q_vol``."""
    p = m.Inlet
    if p.fluid is not None and p.h is not None and p.P is not None and p.F is not None:
        return p.F / ThermoPropsSI('D', 'P', p.P, 'H', p.h, p.fluid)
    check_positive(Q_vol=m.Q_vol)
    return m.Q_vol


def pressure_drop_and_outlet(m, D, L):
    """Perte de charge d'Ergun (Pa) si un courant et ``d_particle`` sont donnés, puis courant de sortie."""
    a, b = m.Inlet, m.Outlet
    if a.fluid is None or a.F is None:
        return None
    dP = None
    if m.d_particle is not None:
        check_positive(d_particle=m.d_particle)
        e = ErgunPackedBed.Object()
        e.d_hyd, e.l0, e.dgr, e.epsilon_prime, e.A_lam, e.Bprime = D, L, m.d_particle, m.void_fraction, 300.0, 3.5
        e.Inlet.fluid, e.Inlet.P, e.Inlet.h, e.Inlet.F = a.fluid, a.P, a.h, a.F
        e.calculate()
        dP = e.delta_P
        if dP > 0.1 * a.P:
            raise AdsorptionBedError('perte de charge de %.1f kPa, plus de 10 %% de la pression : masse volumique constante non '
                                     'valable' % (dP / 1e3))
    b.fluid, b.h, b.F, b.P = a.fluid, a.h, a.F, a.P - (dP or 0.0)
    return dP


class Object:
    INTERFACE = {
        'titre': "Lit d'adsorption (existant)", 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'D_bed', 'l': 'Diamètre du lit', 'u': 'm', 'defaut': None},
            {'k': 'L_bed', 'l': 'Longueur du lit', 'u': 'm', 'defaut': None},
            {'k': 'void_fraction', 'l': 'Porosité du lit', 'u': '', 'defaut': 0.4},
            {'k': 'rho_b', 'l': "Masse d'adsorbant par volume de lit", 'u': 'kg/m3', 'defaut': None},
            {'k': 'Q_vol', 'l': 'Débit de gaz (sans effet si relié)', 'u': 'm3/s', 'defaut': None},
            {'k': 'c_in', 'l': "Teneur du gaz à l'entrée", 'u': 'kg/m3', 'defaut': None},
            {'k': 'c_ratio', 'l': 'Teneur admise en sortie sur entrée', 'u': '', 'defaut': 0.05},
            {'k': 'q_e', 'l': "Charge d'équilibre à la teneur d'entrée", 'u': 'kg/kg', 'defaut': None},
            {'k': 'k_ads', 'l': 'Coefficient de transfert k (exacte, klinkenberg)', 'u': '1/s', 'defaut': None},
            {'k': 'K_v', 'l': 'Constante de vitesse globale (wheeler)', 'u': '1/s', 'defaut': None},
            {'k': 't_run', 'l': 'Durée déjà faite (vide = à la percée)', 'u': 's', 'defaut': None},
            {'k': 'd_particle', 'l': 'Diamètre des grains (perte de charge)', 'u': 'm', 'defaut': None}],
        'choix': [{'k': 'method', 'l': 'Modèle', 'options': ['exacte', 'klinkenberg', 'wheeler'], 'defaut': 'exacte'}],
        'resultats': [
            {'k': 't_break', 'l': 'Durée avant percée', 'u': 's'},
            {'k': 't_stoich', 'l': "Durée d'un lit idéal", 'u': 's'},
            {'k': 'utilization', 'l': 'Durée avant percée sur durée idéale', 'u': ''},
            {'k': 'L_unused', 'l': 'Longueur de lit inutilisée', 'u': 'm'},
            {'k': 'NTU', 'l': "Nombre d'unités de transfert", 'u': ''},
            {'k': 'c_out_ratio', 'l': 'Teneur en sortie sur entrée à cet instant', 'u': ''},
            {'k': 'loading', 'l': "Charge moyenne sur charge d'équilibre à cet instant", 'u': ''},
            {'k': 'm_adsorbed', 'l': 'Masse adsorbée à cet instant', 'u': 'kg'},
            {'k': 'm_bed', 'l': "Masse d'adsorbant", 'u': 'kg'},
            {'k': 'w', 'l': 'Vitesse superficielle', 'u': 'm/s'},
            {'k': 'dP', 'l': 'Perte de charge', 'u': 'Pa'}],
        'exemple_entrees': [{'fluide': 'Air', 'debit_kg_s': 0.1784, 't_c': 21.1, 'p_bar': 1.01325}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        check_common(self)
        check_positive(D_bed=self.D_bed, L_bed=self.L_bed)
        Q, area = volume_flow(self), math.pi * self.D_bed ** 2 / 4
        bed = BedModel(self, Q, area, self.L_bed)
        t_b = bed.breakthrough()
        if t_b <= 0:
            raise AdsorptionBedError('lit trop court : la teneur admise est dépassée dès le départ (%.2g unités de transfert)'
                                     % bed.xi)
        t = t_b if self.t_run is None else self.t_run
        if not t >= 0:
            raise AdsorptionBedError('t_run : valeur >= 0 exigée (reçu %r)' % (t,))
        self.dP = pressure_drop_and_outlet(self, self.D_bed, self.L_bed)
        self.c_out_ratio, self.loading = bed.state(t)
        self.t_break, self.t_stoich, self.NTU, self.m_bed, self.w = t_b, bed.t_stoich, bed.xi, bed.W, bed.u
        self.utilization = t_b / bed.t_stoich
        self.L_unused = self.L_bed * (1 - self.utilization)
        self.m_adsorbed = self.loading * bed.W * self.q_e
        self.df = build_df(self, {
            'Durée avant percée (h)': t_b / 3600, 'Durée idéale (h)': bed.t_stoich / 3600, 'Part utilisée': self.utilization,
            'Longueur inutilisée (m)': self.L_unused, 'Unités de transfert': bed.xi, 'c/c0 en sortie': self.c_out_ratio,
            'Charge moyenne/équilibre': self.loading, 'Masse adsorbée (kg)': self.m_adsorbed, "Masse d'adsorbant (kg)": bed.W,
            'Vitesse superficielle (m/s)': bed.u, 'Perte de charge (kPa)': None if self.dP is None else self.dP / 1e3})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('seader_2011', section='15.3', page='602 à 604', note='équations de Klinkenberg, Example 15.13'),
            cite('couper_2010', chapter='15', page='532', note='Example 15.2'),
            cite('tan_2014', section='5.1', page='126 à 131', note='Example 5.3')]
