# -*- coding: utf-8 -*-
"""Organe déprimogène (diaphragme, tuyère, Venturi) : comportement, matériel donné.

    m = C eps / sqrt(1 - beta^4) * (pi d^2 / 4) * sqrt(2 DP rho1)

``mode='debit'`` : DP mesurée -> débit (écrit dans ``Outlet.F``). ``mode='dp'`` : débit de
``Inlet.F`` -> DP produite. C, eps, la résolution et la perte permanente viennent de
``fluids.flow_meter`` (ISO 5167) : aucune corrélation n'est recodée ici. ``C_impose`` remplace la
corrélation par un C d'étalonnage. Le choix du diamètre est dans
``DifferentialPressureMeterDesign``.

SOURCES (``references()``) : Webster 1999, chap. 28, éq. 28.6 (équation de débit) ; Çengel et
Cimbala 2013, corrigé, problèmes 8-113, 8-116, 8-121 et 8-122.

VALIDATION (test/Reference/test_vb104_metering.py)
    Corrigé Çengel et Cimbala 2013 (eau) :
        8-113, p. 8-86, diaphragme 60/30 cm, C = 0,61 imposé : DP 40 244 / 40 250 Pa ; Re 8,459e5 /
            8,46e5 ; C de la corrélation ISO 0,6033 / 0,603 (relation simplifiée du corrigé) ;
        8-116, p. 8-88, tuyère 3/1,5 cm, 3 kPa : 0,42801 / 0,42853 L/s ; C 0,95735 / 0,95835 ;
            Re 13 913 / 13 911 (constante 0,9965 d'ISO 5167 contre 0,9975 dans le corrigé) ;
        8-121 et 8-122, p. 8-92 et 8-93, Venturi 5/3 cm, C = 0,98 imposé, 1 à 10 kPa : dix débits
            à moins de 0,005 L/s des valeurs publiées. Sans C imposé, ISO donne C = 0,995.
    Crane TP-410 2009, Example 7-12, p. 7-7 : perte permanente K 5,838 / 5,84 (beta 0,67).

LIMITES
    * eps (gaz, vapeur) est délégué à ``fluids`` SANS exemple publié rejoué ici : écart inconnu.
    * Les plages ISO 5167 (D, beta, Re, longueurs droites) ne sont PAS contrôlées : la norme
      n'est pas dans les sources lues. ``beta`` et ``Re_D`` sont publiés pour le faire à la main.
    * Perte permanente : diaphragme et Venturi par ``fluids`` ; pour la tuyère elle est à donner
      (``dP_permanent_impose``), sinon ``PermanentLossUnknownError``.
    * Un écoulement diphasique est refusé (``TwoPhaseMeterError``).
"""
import math

from fluids import flow_meter as _fm

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

#: type -> (meter_type de fluids, prises)
TYPES = {
    'diaphragme': ('ISO 5167 orifice', 'D'),
    'tuyere_long_rayon': ('long radius nozzle', None),
    'tuyere_isa_1932': ('ISA 1932 nozzle', None),
    'venturi_usine': ('machined convergent venturi tube', None),
    'venturi_brut': ('as cast convergent venturi tube', None),
}


class DifferentialPressureMeterError(ValueError):
    """Donnée impossible pour un organe déprimogène."""


class TwoPhaseMeterError(DifferentialPressureMeterError):
    """Fluide diphasique à l'entrée : C et eps ISO 5167 ne s'appliquent pas."""


class PermanentLossUnknownError(DifferentialPressureMeterError):
    """Perte permanente sans corrélation disponible : à donner par l'utilisateur."""


def fluid_state(port):
    """(rho, mu, k, liquide) au port, monophasique exigé. k = exposant isentropique."""
    P, h, fl = port.P, port.h, port.fluid
    if P is None or h is None:
        raise DifferentialPressureMeterError("P et h d'entrée exigés")
    if 'INCOMP::' in str(fl).upper():       # liquide sans titre ni point critique (VB128), k sans objet
        return (*(ThermoPropsSI(p, 'P', P, 'H', h, fl) for p in ('D', 'V')), 1.0, True)
    x = ThermoPropsSI('Q', 'P', P, 'H', h, fl)
    if 0.0 < x < 1.0:
        raise TwoPhaseMeterError('titre %.3f : écoulement diphasique non traité' % x)
    rho, mu = (ThermoPropsSI(p, 'P', P, 'H', h, fl) for p in ('D', 'V'))
    a = ThermoPropsSI('A', 'P', P, 'H', h, fl)
    k = rho * a * a / P                     # définition : k = -(v/P)(dP/dv)_s
    liquid = rho > ThermoPropsSI('RHOCRIT', None, None, None, None, fl)
    return rho, mu, k, liquid


def solve(meter, rho, mu, k, D, P1, incompressible, C=None, **known):
    """Appel unique à ``fluids`` : donner deux inconnues sur trois parmi D2, P2, m."""
    kind, taps = TYPES[meter]
    return _fm.differential_pressure_meter_solver(
        D=D, rho=rho, mu=mu, k=k, P1=P1, meter_type=kind, taps=taps, C_specified=C,
        epsilon_specified=1.0 if incompressible else None, **known)


class Object:
    INTERFACE = {'titre': 'Débitmètre à organe déprimogène', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'D', 'l': 'Diamètre intérieur de conduite', 'u': 'm', 'defaut': None}, {'k': 'd', 'l': 'Diamètre du col ou de l\'orifice', 'u': 'm', 'defaut': None}, {'k': 'dP', 'l': 'Pression différentielle mesurée (mode debit)', 'u': 'Pa', 'defaut': None}, {'k': 'C_impose', 'l': 'Coefficient de décharge étalonné', 'u': '', 'defaut': None}, {'k': 'dP_permanent_impose', 'l': 'Perte permanente imposée', 'u': 'Pa', 'defaut': None}], 'choix': [{'k': 'meter', 'l': 'Organe', 'options': ['diaphragme', 'tuyere_long_rayon', 'tuyere_isa_1932', 'venturi_usine', 'venturi_brut'], 'defaut': 'diaphragme'}, {'k': 'mode', 'l': 'Calcul', 'options': ['debit', 'dp'], 'defaut': 'dp'}], 'resultats': [{'k': 'm_dot', 'l': 'Débit-masse', 'u': 'kg/s'}, {'k': 'V_dot', 'l': 'Débit-volume amont', 'u': 'm3/s'}, {'k': 'dP_meter', 'l': 'Pression différentielle', 'u': 'Pa'}, {'k': 'C', 'l': 'Coefficient de décharge', 'u': ''}, {'k': 'epsilon', 'l': 'Coefficient de détente', 'u': ''}, {'k': 'beta', 'l': 'Rapport des diamètres', 'u': ''}, {'k': 'Re_D', 'l': 'Reynolds de conduite', 'u': ''}, {'k': 'dP_permanent', 'l': 'Perte de charge permanente', 'u': 'Pa'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.D = self.d = self.dP = None
        self.meter, self.mode = 'diaphragme', 'dp'
        self.C_impose = self.dP_permanent_impose = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        if self.meter not in TYPES:
            raise DifferentialPressureMeterError('organe %r inconnu : %s' % (self.meter, ', '.join(TYPES)))
        if self.D is None or self.d is None or not 0 < self.d < self.D:
            raise DifferentialPressureMeterError('0 < d < D exigé')
        P1 = self.Inlet.P
        rho, mu, k, liquid = fluid_state(self.Inlet)
        args = (self.meter, rho, mu, k, self.D, P1, liquid, self.C_impose)
        if self.mode == 'debit':
            if self.dP is None or not 0 < self.dP < P1:
                raise DifferentialPressureMeterError('0 < dP < P amont exigé')
            P2 = P1 - self.dP
            m = solve(*args, D2=self.d, P2=P2)
        elif self.mode == 'dp':
            m = self.Inlet.F
            if m is None or not m > 0:
                raise DifferentialPressureMeterError("débit d'entrée > 0 exigé")
            # Borne sans solveur : à C = 1 et eps = 1 l'organe produit déjà sa DP minimale
            A = math.pi * self.d ** 2 / 4
            if (m / A) ** 2 * (1 - (self.d / self.D) ** 4) / (2 * rho) >= P1:
                raise DifferentialPressureMeterError('débit impossible : la DP dépasserait la pression amont')
            P2 = solve(*args, D2=self.d, m=m)
        else:
            raise DifferentialPressureMeterError("mode : 'debit' ou 'dp'")
        kind, taps = TYPES[self.meter]
        self.C, self.epsilon = _fm.differential_pressure_meter_C_epsilon(
            D=self.D, D2=self.d, m=m, P1=P1, P2=P2, rho=rho, mu=mu, k=k, meter_type=kind, taps=taps,
            C_specified=self.C_impose, epsilon_specified=1.0 if liquid else None)
        self.m_dot, self.V_dot, self.dP_meter = m, m / rho, P1 - P2
        self.beta = self.d / self.D
        self.Re_D = 4 * m / (math.pi * self.D * mu)
        if self.dP_permanent_impose is not None:
            self.dP_permanent = self.dP_permanent_impose
        elif self.meter == 'diaphragme':
            self.dP_permanent = _fm.dP_orifice(self.D, self.d, P1, P2, self.C)
        elif self.meter.startswith('venturi'):
            self.dP_permanent = _fm.dP_venturi_tube(self.D, self.d, P1, P2)
        else:
            raise PermanentLossUnknownError('tuyère : donner dP_permanent_impose')
        self.Outlet.fluid, self.Outlet.F = self.Inlet.fluid, m
        self.Outlet.h = self.Inlet.h
        self.Outlet.P = P1 - self.dP_permanent
        self.df = build_df(self, {
            'Organe': self.meter, 'Débit-masse (kg/s)': m, 'Débit-volume (m3/s)': self.V_dot,
            'DP mesurée (Pa)': self.dP_meter, 'C (-)': self.C, 'epsilon (-)': self.epsilon,
            'beta (-)': self.beta, 'Re_D (-)': self.Re_D, 'Perte permanente (Pa)': self.dP_permanent})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('webster_1999', chapter=28, note='éq. 28.6'),
            cite('cengel_cimbala_2013_solutions', chapter=8, page='8-86, 8-88, 8-92, 8-93'),
            cite('crane_tp410', section='Example 7-12', page='7-7', note='perte permanente')]
