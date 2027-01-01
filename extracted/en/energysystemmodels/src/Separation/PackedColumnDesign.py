# -*- coding: utf-8 -*-
"""Diamètre d'une colonne à garnissage (DIMENSIONNEMENT).

    'stichlmair'  diamètre tel que u = ``flood_fraction`` x u(engorgement) ; si ``dP_max`` est donnée, le diamètre
                  est agrandi jusqu'à la respecter (``limited_by`` dit laquelle des deux conditions commande)
    'intalox'     garnissage métallique Intalox (IMTP) de Norton :
                      B = (L/G) sqrt(rho_G/rho_L) ;  C0 = A - 0,06 log10(B)            (éq. 2.9)
                      Cs = C0 (sigma/20)^0,16 (mu_L/0,2)^-0,11                          (éq. 2.11, mN/m et cP)
                      u = ``flood_fraction`` x ``system_factor`` x Cs sqrt((rho_L - rho_G)/rho_G)

``flood_fraction`` n'a pas de défaut : 0,75 à 0,80 est l'usage (Trambouze, p. 67).

SOURCES (``references()``) : Stichlmair, Bravo et Fair 1989 ; Trambouze 1999, § 2.2.2 p. 60 et 61, § 2.5.2 p. 79.

VALIDATION (test/Reference/test_vb146_packed_column.py), calculé / publié
    Trambouze, § 2.5.2 p. 79 (IMTP 25 mm, 84 111 kg/h de liquide, 58 564 kg/h de gaz, 75 % de l'engorgement, facteur
        de système 0,9) : B 0,5236 / 0,5236 ; u 0,0609 / 0,061 m/s ; section 4,61 / 4,6 m2 ; diamètre 2,423 / 2,42 m.
    Stichlmair, annexe A, p. 27, pris à l'envers (62,5 % de l'engorgement) : u 0,3998 / 0,4 m/s.
  Contrôle croisé, pas une validation : Cussler, Example 10.2-1, p. 313 (abaque généralisé, anneaux de Raschig 1,5 in,
        0,25 inH2O/ft) : 6,4 ft (1,95 m) publiés ; 1,50 m ici avec l'anneau de 35 mm de la table 1.

LIMITES
    * Diamètre calculé, à arrondir à la dimension commerciale supérieure ; débits de la section la plus chargée.
    * 'intalox' : B de 0,01 à 0,7 (figure 2.9), sinon refus ; la perte de charge, lue sur abaque dans la source,
      n'est pas calculée.
    * 'stichlmair' : limites de ``PackedColumn``.
"""
import math

from scipy.optimize import brentq

from Separation._packing import (
    PackedColumnError, check_viscosity, copy_outlets, flood_velocity, packing_data, positive,
    pressure_drop, read_streams)
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

#: Trambouze 1999, p. 60 : taille (mm) -> A de l'éq. 2.9 (m/s), garnissage Intalox métal
INTALOX_A = {15: 0.0174, 25: 0.0285, 40: 0.0390, 50: 0.0482, 70: 0.0649}


class Object:
    INTERFACE = {
        'titre': 'Colonne à garnissage, diamètre', 'entrees': ['Gas_Inlet', 'Liquid_Inlet'],
        'sorties': ['Gas_Outlet', 'Liquid_Outlet'],
        'parametres': [
            {'k': 'flood_fraction', 'l': "Part de l'engorgement visée", 'u': '', 'defaut': None},
            {'k': 'dP_max', 'l': 'Perte de charge maximale (stichlmair)', 'u': 'Pa/m', 'defaut': None},
            {'k': 'm_gas', 'l': 'Débit de gaz (si entrée non reliée)', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_gas', 'l': 'Masse volumique du gaz', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_gas', 'l': 'Viscosité du gaz (stichlmair)', 'u': 'Pa.s', 'defaut': None},
            {'k': 'm_liquid', 'l': 'Débit de liquide (si entrée non reliée)', 'u': 'kg/s', 'defaut': None},
            {'k': 'rho_liquid', 'l': 'Masse volumique du liquide', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_liquid', 'l': 'Viscosité du liquide', 'u': 'Pa.s', 'defaut': None},
            {'k': 'sigma', 'l': 'Tension superficielle (intalox)', 'u': 'N/m', 'defaut': None},
            {'k': 'system_factor', 'l': 'Facteur de système (intalox)', 'u': '', 'defaut': 1.0},
            {'k': 'a_packing', 'l': 'Surface spécifique (personnalise)', 'u': 'm2/m3', 'defaut': None},
            {'k': 'voidage', 'l': 'Porosité (personnalise)', 'u': '', 'defaut': None},
            {'k': 'C1', 'l': 'Constante C1 (personnalise)', 'u': '', 'defaut': None},
            {'k': 'C2', 'l': 'Constante C2 (personnalise)', 'u': '', 'defaut': None},
            {'k': 'C3', 'l': 'Constante C3 (personnalise)', 'u': '', 'defaut': None}],
        'choix': [
            {'k': 'method', 'l': 'Méthode', 'options': ['stichlmair', 'intalox'], 'defaut': 'stichlmair'},
            {'k': 'packing', 'l': 'Garnissage (stichlmair)', 'options': [
                'Montz B1-300', 'Montz B1-200', 'Montz B1-100', 'Gempak 2A', 'Gempak 3A',
                'Mellapak 250Y plastique', 'Mellapak 250Y metal', 'Sulzer BX',
                'Raschig ceramique 10 mm (472 m2/m3)', 'Raschig ceramique 10 mm (327 m2/m3)',
                'Raschig ceramique 15 mm (314 m2/m3)', 'Raschig ceramique 15 mm (264 m2/m3)',
                'Raschig ceramique 30 mm', 'Raschig ceramique 35 mm', 'Pall ceramique 25 mm (192 m2/m3)',
                'Pall ceramique 25 mm (219 m2/m3)', 'Pall ceramique 35 mm (139 m2/m3)',
                'Pall ceramique 35 mm (165 m2/m3)', 'Reflux Rings ceramique 50 mm',
                'Hiflow ceramique 20 mm', 'Selle de Berl 15 mm', 'Selle de Berl 25 mm',
                'Selle de Berl 35 mm', 'Selle Intalox ceramique 20 mm', 'Selle Intalox ceramique 25 mm',
                'Selle Intalox ceramique 35 mm', 'Selle torique 25 mm', 'Selle torique 50 mm',
                'Raschig metal 12 mm', 'Raschig metal 15 mm', 'Pall metal 25 mm', 'Pall metal 35 mm',
                'Bialecki metal 25 mm', 'Nutter metal 50 mm', 'Cascade Mini Rings metal 25 mm',
                'Supersaddles metal 25 mm', 'Pall plastique 90 mm', 'NSW plastique 25 mm',
                'Leva plastique 1', 'Leva plastique 2', 'personnalise'],
             'defaut': 'Pall metal 25 mm'},
            {'k': 'intalox_size', 'l': 'Taille du garnissage (intalox, mm)', 'options': [15, 25, 40, 50, 70],
             'defaut': 25}],
        'resultats': [
            {'k': 'D', 'l': 'Diamètre', 'u': 'm'},
            {'k': 'S', 'l': 'Section', 'u': 'm2'},
            {'k': 'u_gas', 'l': 'Vitesse superficielle du gaz', 'u': 'm/s'},
            {'k': 'u_flood', 'l': "Vitesse du gaz à l'engorgement", 'u': 'm/s'},
            {'k': 'flood_actual', 'l': "Part de l'engorgement obtenue", 'u': ''},
            {'k': 'dP_m', 'l': 'Perte de charge arrosée (stichlmair)', 'u': 'Pa/m'},
            {'k': 'flow_parameter', 'l': 'Paramètre des débits B', 'u': ''},
            {'k': 'limited_by', 'l': 'Condition qui fixe le diamètre', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.Gas_Inlet, self.Liquid_Inlet = FluidPort(), FluidPort()
        self.Gas_Outlet, self.Liquid_Outlet = FluidPort(), FluidPort()
        self.method, self.packing, self.intalox_size = 'stichlmair', 'Pall metal 25 mm', 25
        self.flood_fraction = self.dP_max = None
        self.m_gas = self.rho_gas = self.mu_gas = self.m_liquid = self.rho_liquid = self.mu_liquid = None
        self.sigma, self.system_factor = None, 1.0
        self.a_packing = self.voidage = self.C1 = self.C2 = self.C3 = None
        self.df = []

    def _stichlmair(self, m_g, rho_g, mu_g, m_l, rho_l):
        check_viscosity(self.mu_liquid)
        packing = packing_data(self)
        ratio = m_l / rho_l * rho_g / m_g                       # u_liquide / u_gaz, indépendant du diamètre

        def excess(u):
            return u - self.flood_fraction * flood_velocity(u * ratio, rho_g, rho_l, mu_g, packing)

        lo = hi = 0.5
        while excess(lo) > 0:
            lo /= 2
            if lo < 1e-5:
                raise PackedColumnError('aucune vitesse sous 1e-5 m/s ne convient : débit de liquide trop grand')
        while excess(hi) < 0:
            hi *= 1.5
            if hi > 100:
                raise PackedColumnError('vitesse supérieure à 100 m/s : vérifier les données')
        u = brentq(excess, lo, hi, xtol=1e-12)
        dP = pressure_drop(u, u * ratio, rho_g, rho_l, mu_g, packing)[1]
        self.limited_by = 'engorgement'
        if self.dP_max is not None:
            positive(dP_max=self.dP_max)
            if dP > self.dP_max:
                def over(v):
                    return pressure_drop(v, v * ratio, rho_g, rho_l, mu_g, packing)[1] - self.dP_max
                lo = u
                while over(lo) > 0:
                    lo /= 2
                u = brentq(over, lo, u, xtol=1e-12)
                dP = self.dP_max
                self.limited_by = 'perte de charge'
        self.dP_m = dP
        return u, flood_velocity(u * ratio, rho_g, rho_l, mu_g, packing)

    def _intalox(self, rho_g, rho_l):
        positive(sigma=self.sigma, mu_liquid=self.mu_liquid, system_factor=self.system_factor)
        if self.dP_max is not None:
            raise PackedColumnError("la méthode 'intalox' ne calcule pas la perte de charge : vider dP_max")
        if self.intalox_size not in INTALOX_A:
            raise PackedColumnError('taille Intalox : 15, 25, 40, 50 ou 70 mm')
        if self.system_factor > 1:
            raise PackedColumnError('facteur de système de 0 à 1')
        if not 0.01 <= self.flow_parameter <= 0.7:
            raise PackedColumnError('B = %.3g : corrélation tracée de 0,01 à 0,7' % self.flow_parameter)
        C0 = INTALOX_A[self.intalox_size] - 0.06 * math.log10(self.flow_parameter)
        Cs = C0 * (self.sigma * 1000 / 20) ** 0.16 * (self.mu_liquid * 1000 / 0.2) ** -0.11
        u_f = self.system_factor * Cs * math.sqrt((rho_l - rho_g) / rho_g)
        self.limited_by = 'engorgement'
        return self.flood_fraction * u_f, u_f

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(flood_fraction=self.flood_fraction)
        if self.flood_fraction >= 1:
            raise PackedColumnError("part de l'engorgement inférieure à 1 exigée")
        if self.method not in ('stichlmair', 'intalox'):
            raise PackedColumnError("méthode : 'stichlmair' ou 'intalox'")
        if self.method == 'intalox' and self.Gas_Inlet.F is None and self.mu_gas is None:
            m_g, rho_g, m_l, rho_l = self.m_gas, self.rho_gas, self.m_liquid, self.rho_liquid
            positive(m_gas=m_g, rho_gas=rho_g, m_liquid=m_l, rho_liquid=rho_l)
            if rho_l <= rho_g:
                raise PackedColumnError('liquide plus léger que le gaz')
            mu_g = None
        else:
            m_g, rho_g, mu_g, m_l, rho_l = read_streams(self)
        self.flow_parameter = m_l / m_g * math.sqrt(rho_g / rho_l)
        u, u_f = (self._stichlmair(m_g, rho_g, mu_g, m_l, rho_l) if self.method == 'stichlmair'
                  else self._intalox(rho_g, rho_l))
        self.u_gas, self.u_flood, self.flood_actual = u, u_f, u / u_f
        self.S = m_g / rho_g / u
        self.D = math.sqrt(4 * self.S / math.pi)
        copy_outlets(self, 0.0)
        self.df = build_df(self, {
            'Méthode': self.method, 'Diamètre (m)': self.D, 'Section (m2)': self.S, 'Vitesse du gaz (m/s)': u,
            "Part de l'engorgement": self.flood_actual, 'Perte de charge (Pa/m)': self.dP_m,
            'Condition': self.limited_by})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('stichlmair_1989', table='1', page='22 et 27-28'),
            cite('trambouze_1999_t4', section='2.2.2 et 2.5.2', page='60, 61, 67 et 79', note='éq. 2.9 et 2.11')]
