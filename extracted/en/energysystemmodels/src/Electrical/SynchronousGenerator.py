# -*- coding: utf-8 -*-
"""Alternateur (machine synchrone) : pertes et rendement selon la charge et le cos phi, chaleur aux réfrigérants.

    pertes = paliers + autres pertes constantes + stator (S/Sn)^2 + excitation (If/Ifn)^2                § 1.6.1
    (If/If0)^2 = (1 + x u sin phi)^2 + (x u cos phi)^2 ,  u = S/Sn                       diagramme de Potier non saturé
    x (réactance équivalente) se déduit des DEUX courants d'excitation publiés : If0 (à vide) et Ifn (nominal)
    rendement = P/(P + pertes) ; puissance à l'arbre = P + pertes                                         éq. 24
    réfrigérants = pertes - paliers (évacués par l'huile) - excitatrice si elle est séparée                § 1.6.2

Même forme que ``TransformerEnergyBalance`` et ``InductionMotor.MotorPartLoad`` (pertes fixes + pertes en carré du courant) ;
le courant d'excitation y ajoute l'effet du cos phi. La source ne donne l'éq. 24 qu'à cos phi CONSTANT, avec une excitation
« constante + carré de la puissance » ; le diagramme de Potier la remplace et couvre tout cos phi (écart à l'éq. 24 au
cos phi nominal : 0,12 point au plus à 25 % de charge, 0,08 point à 50 %).

EAU DE RÉFRIGÉRATION : ``Inlet`` / ``Outlet``. Si ``Inlet.F`` est donné, l'échauffement est calculé ; sinon le débit est
calculé pour ``dT_water`` (6 K, usage de la source).

REFUS : puissance apparente au-dessus de Sn ; courant d'excitation au-dessus du nominal (cos phi trop bas à cette charge) ;
réactif absorbé au-delà de la limite de stabilité (angle interne de 90°) ; données de pertes absentes ou négatives.

SOURCES (``references()``) : Bernot et Heuillard, *Alternateurs synchrones de grande puissance*, Techniques de l'Ingénieur,
D 3 552 (2003) § 1.6, tableau 1 p. 2, figure 4 p. 8 ; D 3 551 (2003) tableau 5 p. 20 ; D 3 550 (2002) tableau 1 p. 2.

VALIDATION (test/Reference/test_vb126_synchronous_generator.py), calculé / publié
    Tableau 1 de D 3 552, pleine charge, sept machines de 40 à 1 008 MW : rendement à 0,01 point (98,77 ; 98,79 ; 98,94 ;
        96,77 ; 97,55 ; 98,28 ; 98,53 %).
    Figure 4 (courbes lues, lecture à 0,05 point), rendement à 50 % puis 100 % de charge :
        turboalternateur 900 MW, cos phi 1 : 99,05 et 99,03 / 99,02 et 99,01 ; cos phi 0,9 : 98,89 et 98,79 / 98,83 et 98,76 ;
        alternateur hydraulique 49,5 MW, cos phi 1 : 97,53 et 97,91 / 97,53 et 97,82 ; 0,9 : 97,31 et 97,55 / 97,28 et 97,49 ;
        alternateur bulbe 39,9 MW, cos phi 1 : 96,71 et 97,11 / 96,81 et 97,09 ; 0,95 : 96,46 et 96,77 / 96,44 et 96,73.
    Réactance équivalente du turboalternateur : 2,71 pour xd = 2,55 publié (D 3 550 p. 4 ; +6 %, saturation du rotor).
    Chaleur aux réfrigérants, machines refroidies à l'hydrogène et à l'eau : 3 294 / 3 286, 10 060 / 9 969 et 9 967 / 9 827 kW
        (+0,3, +0,9 et +1,4 %) ; débit d'eau 1 442 / 1 431 t/h pour 6 K.
    ÉCART DÉCLARÉ, machines à pôles saillants (refroidissement par air) : le tableau 1 publie une chaleur à évacuer par le gaz
        SUPÉRIEURE aux pertes totales (1 421 kW pour 1 330 de pertes ; 2 068 pour 1 579) sans l'expliquer ; non reproduit.

LIMITES : tension nominale, saturation et saillance (xq) négligées, pertes dissipées par les parois négligées ; machines de la
source de plus de 10 MW, la forme restant valable en dessous si les pertes viennent d'un essai.
"""
import math

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus


class GeneratorError(ValueError):
    """Donnée de plaque impossible ou point de marche hors du domaine de la machine."""


class Object:
    INTERFACE = {
        'titre': 'Alternateur : rendement, pertes et réfrigérants',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'P_el_kW', 'l': 'Puissance électrique fournie', 'u': 'kW', 'defaut': None},
            {'k': 'cos_phi', 'l': 'Facteur de puissance', 'u': '', 'defaut': None},
            {'k': 'S_nominal_kVA', 'l': 'Puissance apparente nominale', 'u': 'kVA', 'defaut': None},
            {'k': 'cos_phi_nominal', 'l': 'Facteur de puissance nominal', 'u': '', 'defaut': None},
            {'k': 'P_bearings_kW', 'l': 'Pertes des paliers', 'u': 'kW', 'defaut': None},
            {'k': 'P_constant_kW', 'l': 'Autres pertes constantes (ventilation, fer, diverses)', 'u': 'kW', 'defaut': None},
            {'k': 'P_stator_n_kW', 'l': 'Pertes Joule du stator et supplémentaires, au nominal', 'u': 'kW', 'defaut': None},
            {'k': 'P_rotor_n_kW', 'l': 'Pertes Joule du rotor, au nominal', 'u': 'kW', 'defaut': None},
            {'k': 'P_exciter_n_kW', 'l': "Pertes du système d'excitation, au nominal", 'u': 'kW', 'defaut': 0.0},
            {'k': 'I_exc_0', 'l': "Courant d'excitation à vide, tension nominale", 'u': 'A', 'defaut': None},
            {'k': 'I_exc_n', 'l': "Courant d'excitation nominal", 'u': 'A', 'defaut': None},
            {'k': 'dT_water', 'l': "Échauffement de l'eau si son débit n'est pas donné", 'u': 'K', 'defaut': 6.0}],
        'choix': [
            {'k': 'reactive', 'l': 'Puissance réactive', 'options': ['fournie', 'absorbee'], 'defaut': 'fournie'},
            {'k': 'exciter', 'l': 'Excitatrice', 'options': ['separee', 'dans le circuit de refroidissement'],
             'defaut': 'separee'}],
        'resultats': [
            {'k': 'eta', 'l': 'Rendement', 'u': ''},
            {'k': 'P_shaft_kW', 'l': "Puissance à l'arbre", 'u': 'kW'},
            {'k': 'losses_kW', 'l': 'Pertes totales', 'u': 'kW'},
            {'k': 'stator_losses_kW', 'l': 'Pertes du stator', 'u': 'kW'},
            {'k': 'excitation_losses_kW', 'l': "Pertes d'excitation (rotor et excitatrice)", 'u': 'kW'},
            {'k': 'Q_coolers_kW', 'l': 'Chaleur aux réfrigérants', 'u': 'kW'},
            {'k': 'Q_oil_kW', 'l': "Chaleur à l'huile des paliers", 'u': 'kW'},
            {'k': 'load', 'l': 'Taux de charge S/Sn', 'u': ''},
            {'k': 'Q_kvar', 'l': 'Puissance réactive', 'u': 'kvar'},
            {'k': 'I_exc', 'l': "Courant d'excitation", 'u': 'A'},
            {'k': 'x_equivalent', 'l': 'Réactance équivalente (réduite)', 'u': ''},
            {'k': 'P_best_kW', 'l': 'Puissance du rendement maximal à ce cos phi', 'u': 'kW'},
            {'k': 'water_flow', 'l': "Débit d'eau de réfrigération", 'u': 'kg/s'},
            {'k': 'T_water_out', 'l': "Température de l'eau en sortie", 'u': 'K'}],
        'exemple_entrees': [{'fluide': 'Water', 'debit_kg_s': 400.0, 't_c': 25.0, 'p_bar': 4.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.P_el_kW = self.cos_phi = self.S_nominal_kVA = self.cos_phi_nominal = None
        self.P_bearings_kW = self.P_constant_kW = self.P_stator_n_kW = self.P_rotor_n_kW = None
        self.P_exciter_n_kW = 0.0
        self.I_exc_0 = self.I_exc_n = None
        self.dT_water = 6.0
        self.reactive, self.exciter = 'fournie', 'separee'
        clear_results(self)

    def _check(self):
        for name in ('S_nominal_kVA', 'cos_phi_nominal', 'cos_phi', 'I_exc_0', 'I_exc_n', 'dT_water'):
            v = getattr(self, name)
            if v is None or not v > 0:
                raise GeneratorError("%s : valeur > 0 exigée (reçu %r)" % (name, v))
        for name in ('P_el_kW', 'P_bearings_kW', 'P_constant_kW', 'P_stator_n_kW', 'P_rotor_n_kW', 'P_exciter_n_kW'):
            v = getattr(self, name)
            if v is None or not v >= 0:
                raise GeneratorError("%s : valeur >= 0 exigée (reçu %r)" % (name, v))
        for name in ('cos_phi', 'cos_phi_nominal'):
            if getattr(self, name) > 1:
                raise GeneratorError("%s = %g : au-dessus de 1" % (name, getattr(self, name)))
        if self.I_exc_n <= self.I_exc_0:
            raise GeneratorError("courant d'excitation nominal (%g A) <= courant à vide (%g A)" % (self.I_exc_n, self.I_exc_0))
        for name, options in (('reactive', ('fournie', 'absorbee')),
                              ('exciter', ('separee', 'dans le circuit de refroidissement'))):
            if getattr(self, name) not in options:
                raise GeneratorError("%s = %r : %s" % (name, getattr(self, name), ' ou '.join(options)))

    def _excitation(self, u, cos_phi, sin_phi):
        """(If/If0)^2 du diagramme de Potier non saturé."""
        return (1 + self.x_equivalent * u * sin_phi) ** 2 + (self.x_equivalent * u * cos_phi) ** 2

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self._check()
        sin_n = math.sqrt(1 - self.cos_phi_nominal ** 2)
        ratio = self.I_exc_n / self.I_exc_0
        self.x_equivalent = math.sqrt(sin_n ** 2 + ratio ** 2 - 1) - sin_n
        S = self.P_el_kW / self.cos_phi
        u = S / self.S_nominal_kVA
        if u > 1 + 1e-9:
            raise GeneratorError("puissance apparente de %.0f kVA au-dessus du nominal (%.0f kVA)" % (S, self.S_nominal_kVA))
        sin_phi = math.sqrt(1 - self.cos_phi ** 2) * (1 if self.reactive == 'fournie' else -1)
        if 1 + self.x_equivalent * u * sin_phi <= 0:
            raise GeneratorError("réactif absorbé de %.0f kvar : au-delà de la limite de stabilité (angle interne de 90°)"
                                 % abs(S * sin_phi))
        i2 = self._excitation(u, self.cos_phi, sin_phi)
        if i2 > ratio ** 2 * (1 + 1e-9):
            raise GeneratorError("courant d'excitation de %.0f A au-dessus du nominal (%.0f A) : cos phi %.3g trop bas à "
                                 "cette charge" % (self.I_exc_0 * math.sqrt(i2), self.I_exc_n, self.cos_phi))
        share = i2 / ratio ** 2
        self.load, self.Q_kvar, self.I_exc = u, S * sin_phi, self.I_exc_0 * math.sqrt(i2)
        fixed = self.P_bearings_kW + self.P_constant_kW
        excitation_n = self.P_rotor_n_kW + self.P_exciter_n_kW
        self.stator_losses_kW = self.P_stator_n_kW * u ** 2
        self.excitation_losses_kW = excitation_n * share
        self.losses_kW = fixed + self.stator_losses_kW + self.excitation_losses_kW
        self.P_shaft_kW = self.P_el_kW + self.losses_kW
        self.eta = self.P_el_kW / self.P_shaft_kW if self.P_shaft_kW > 0 else None
        # pertes = a + b u + c u^2 : pertes/puissance minimales pour u = (a/c)^0,5, comme le x = (A/B)^0,5 de la source
        a = fixed + excitation_n / ratio ** 2
        c = self.P_stator_n_kW + excitation_n * (self.x_equivalent / ratio) ** 2
        self.P_best_kW = math.sqrt(a / c) * self.S_nominal_kVA * self.cos_phi if c > 0 else None
        self.Q_oil_kW = self.P_bearings_kW
        self.Q_coolers_kW = self.losses_kW - self.P_bearings_kW
        if self.exciter == 'separee':
            self.Q_coolers_kW -= self.P_exciter_n_kW * share
        self._cooling_water()
        self.df = build_df(self, {
            'Puissance électrique (kW)': self.P_el_kW, 'Taux de charge S/Sn': u, 'Rendement': self.eta,
            "Puissance à l'arbre (kW)": self.P_shaft_kW, 'Pertes totales (kW)': self.losses_kW,
            'Pertes du stator (kW)': self.stator_losses_kW, "Pertes d'excitation (kW)": self.excitation_losses_kW,
            'Chaleur aux réfrigérants (kW)': self.Q_coolers_kW, "Chaleur à l'huile (kW)": self.Q_oil_kW,
            "Débit d'eau de réfrigération (t/h)": None if self.water_flow is None else 3.6 * self.water_flow})

    def _cooling_water(self):
        """Eau des réfrigérants ; sans état d'entrée, seule la chaleur à évacuer est rendue."""
        p = self.Inlet
        if p.P is None or p.h is None:
            return
        T1 = ThermoPropsSI('T', 'P', p.P, 'H', p.h, p.fluid)
        Q = 1e3 * self.Q_coolers_kW
        self.water_flow = p.F if p.F else Q / (ThermoPropsSI('H', 'P', p.P, 'T', T1 + self.dT_water, p.fluid) - p.h)
        h2 = p.h + Q / self.water_flow if Q > 0 else p.h
        self.Outlet.fluid = p.fluid
        self.Outlet.h, self.Outlet.F, self.Outlet.P = h2, self.water_flow, p.P
        self.T_water_out = ThermoPropsSI('T', 'P', p.P, 'H', h2, p.fluid)


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ti_d3552', section='1.6', page='2 et 8', note='tableau 1, éq. 24, figure 4'),
            cite('ti_d3551', section='4.4', page='20', note='tableau 5'),
            cite('ti_d3550', page='2 et 4', note='tableau 1, xd de la machine 2')]
