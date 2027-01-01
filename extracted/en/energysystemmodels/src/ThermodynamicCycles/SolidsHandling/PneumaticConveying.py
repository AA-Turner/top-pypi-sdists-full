# -*- coding: utf-8 -*-
"""Transport pneumatique en phase diluée : ligne donnée -> perte de charge et puissance (COMPORTEMENT).

    air        wc = 3,5 R T1 [(P2/P1)^0,2857 - 1] ma                                  (éq. 5.15)
               w1 = u^2/2 [1 + 2 nc + 4 nf + (0,015/D)(L + somme Li)] ma              (éq. 5.16)
    solide     w2 = u^2/2 ms ; w3 = g dz ms ; w4 = fs g L ms ; w5 = fs u^2 pi/2 ms par coude (5.18 à 5.21)
    ligne      dP = wf rho_m/(ma + ms), wf = w1 + ... + w5 ;  P = (wc + wf)/eta       (5.22 à 5.24)

Coude long : rayon 12 D, longueur équivalente 1,6 fois l'arc (éq. 5.17). u : vitesse à l'entrée de
la ligne, solide et air confondus. ``V_free`` est la vitesse de l'air ramené à la pression P1.

La vitesse de saltation de Rizk (``fluids.saltation.Rizk``) est donnée si ``d_particle`` est connu ;
une vitesse d'entrée inférieure est REFUSÉE (``SaltationError``) : la phase n'est plus diluée.

SOURCE (``references()``) : Couper et al. 2010, § 5.2, éq. 5.15 à 5.25, p. 68, et Example 5.2, p. 69.

VALIDATION (test/Reference/test_vb113_solids.py), Example 5.2 (10 tonnes courtes/h, 300 ft, 50 ft de
levée, 2 coudes, cyclone à deux étages, 27 psia), calculé / publié pour 3, 4, 5 et 6 in :
    dP          10,18 / 10,2 ; 6,13 / 6,1 ; 4,05 / 4,1 ; 2,91 / 2,9 psi
    puissance   3,58 / 3,58 ; 5,28 / 5,29 ; 7,60 / 7,60 ; 10,42 / 10,44 HP par tonne courte/h
    wf, wc      à 0,12 % près ; mélange (kg/m3) à 0,3 % près ; débit d'air à 0,05 % près.

LIMITES
    * Masse volumique de l'air : ``rho_free`` (0,075 lb/ft3) x P2/P1, comme la source, sans la
      température (38 °C dans l'exemple : environ -5,6 %).
    * La source ADDITIONNE la compression et les frottements dans la puissance ; c'est majorant, la
      compression fournissant déjà la pression perdue en ligne. Convention gardée, wc et wf publiés.
    * Accélération et glissement négligés ; au-delà de 15 kg/kg (p. 66) ``phase`` vaut
      'dense' et le calcul sort de son domaine ; l'Example 5.2 le fait pourtant à 3 in (17,3 kg/kg).
    * La saltation (Rizk) n'est comparée à aucun exemple lu en source : calcul de ``fluids`` tel quel. Elle
      vaut 13,7 à 15,8 m/s dans l'Example 5.2 (grains de 0,01 à 0,1 mm) pour 13,8 m/s en ligne :
      avec ``d_particle``, ses lignes de 3 à 5 in seraient refusées. Le livre ne fait pas ce contrôle.
"""
import math

from fluids.saltation import Rizk

from ThermodynamicCycles.SolidsHandling._units import (
    FT, G, LB, SolidsHandlingError, clear_results, not_negative, positive)
from ThermodynamicCycles.results_frame import build_df, vider_si_refus

#: Constante de l'air de l'éq. 5.15 : 53,3 ft.lbf/(lb.°R)
R_AIR = 53.3 * FT * G * 1.8
F_AIR = 0.015                       # coefficient de frottement de l'air, p. 68
DENSE_PHASE = 15.0                  # kg de solide par kg d'air, p. 66
RHO_FREE = 0.075 * LB / FT ** 3     # Example 5.2


class SaltationError(SolidsHandlingError):
    """Vitesse d'air inférieure à la vitesse de saltation."""


class PressureShortageError(SolidsHandlingError):
    """La ligne perd plus que la surpression disponible."""


class Object:
    INTERFACE = {
        'titre': 'Transport pneumatique (phase diluée)', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'm_solid', 'l': 'Débit de solide', 'u': 'kg/s', 'defaut': None},
            {'k': 'D', 'l': 'Diamètre intérieur', 'u': 'm', 'defaut': None},
            {'k': 'L', 'l': 'Longueur de ligne', 'u': 'm', 'defaut': None},
            {'k': 'dz', 'l': 'Hauteur de levée', 'u': 'm', 'defaut': 0.0},
            {'k': 'n_elbows', 'l': 'Nombre de coudes longs à 90°', 'u': '', 'defaut': 0},
            {'k': 'n_cyclones', 'l': "Nombre d'étages de cyclone", 'u': '', 'defaut': 1},
            {'k': 'n_filters', 'l': 'Nombre de filtres', 'u': '', 'defaut': 0},
            {'k': 'V_free', 'l': "Vitesse de l'air ramené à la pression d'aspiration", 'u': 'm/s', 'defaut': None},
            {'k': 'P1', 'l': "Pression d'aspiration", 'u': 'Pa', 'defaut': 101325.0},
            {'k': 'P2', 'l': "Pression à l'entrée de la ligne", 'u': 'Pa', 'defaut': None},
            {'k': 'T1', 'l': "Température d'aspiration", 'u': '°C', 'defaut': 20.0},
            {'k': 'rho_free', 'l': "Masse volumique de l'air aspiré", 'u': 'kg/m3', 'defaut': 1.2014},
            {'k': 'rho_solid', 'l': 'Masse volumique du grain', 'u': 'kg/m3', 'defaut': None},
            {'k': 'f_solid', 'l': 'Coefficient de frottement du solide (tangente du talus)', 'u': '', 'defaut': 1.0},
            {'k': 'efficiency', 'l': 'Rendement du surpresseur', 'u': '', 'defaut': None},
            {'k': 'd_particle', 'l': 'Diamètre des grains (contrôle de saltation)', 'u': 'm', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'dP', 'l': 'Perte de charge de la ligne', 'u': 'Pa'},
            {'k': 'W_dot', 'l': 'Puissance du surpresseur', 'u': 'W'},
            {'k': 'm_air', 'l': "Débit d'air", 'u': 'kg/s'},
            {'k': 'u', 'l': "Vitesse à l'entrée de la ligne", 'u': 'm/s'},
            {'k': 'loading', 'l': 'Charge en solide', 'u': 'kg/kg'},
            {'k': 'phase', 'l': 'Régime (dense : hors du domaine de la méthode)', 'u': ''},
            {'k': 'E_kWh_t', 'l': 'Énergie par tonne transportée', 'u': 'kWh/t'},
            {'k': 'V_saltation', 'l': 'Vitesse de saltation (Rizk)', 'u': 'm/s'}]}

    def __init__(self):
        self.Timestamp = None
        self.m_solid = self.D = self.L = self.V_free = self.P2 = self.rho_solid = None
        self.dz, self.n_elbows, self.n_cyclones, self.n_filters = 0.0, 0, 1, 0
        self.P1, self.T1, self.rho_free, self.f_solid = 101325.0, 20.0, RHO_FREE, 1.0
        self.efficiency = self.d_particle = None
        self.df = []

    @vider_si_refus
    def calculate(self):
        clear_results(self, Object.INTERFACE)       # le DESIGN en hérite : son résultat D est ici une donnée
        positive(m_solid=self.m_solid, D=self.D, L=self.L, V_free=self.V_free, P1=self.P1, P2=self.P2,
                 rho_free=self.rho_free, rho_solid=self.rho_solid, f_solid=self.f_solid, efficiency=self.efficiency)
        not_negative(dz=self.dz, n_elbows=self.n_elbows, n_cyclones=self.n_cyclones, n_filters=self.n_filters)
        if self.efficiency > 1:
            raise SolidsHandlingError('rendement > 1')
        if self.P2 <= self.P1:
            raise SolidsHandlingError("P2 > P1 exigé : la source traite la ligne en pression, pas l'aspiration")
        ms, D, r = self.m_solid, self.D, self.P2 / self.P1
        self.m_air = ma = self.V_free * math.pi * D * D / 4 * self.rho_free
        self.loading = ms / ma
        self.phase = 'dense' if self.loading > DENSE_PHASE else 'diluee'
        self.u = u = self.V_free / r
        rho_a = self.rho_free * r
        self.V_saltation = None
        if self.d_particle is not None:
            positive(d_particle=self.d_particle)
            self.V_saltation = Rizk(mp=ms, dp=self.d_particle, rhog=rho_a, D=D)
            if u < self.V_saltation:
                raise SaltationError('%.1f m/s en entrée de ligne, saltation à %.1f m/s' % (u, self.V_saltation))
        Li = 1.6 * math.pi / 2 * 12 * D
        k = u * u / 2
        w1 = k * (1 + 2 * self.n_cyclones + 4 * self.n_filters + F_AIR / D * (self.L + self.n_elbows * Li)) * ma
        w5 = self.f_solid * u * u * math.pi / 2 * self.n_elbows
        self.w_friction = w1 + ms * (k + G * self.dz + self.f_solid * G * self.L + w5)
        self.w_compression = 3.5 * R_AIR * (self.T1 + 273.15) * (r ** 0.2857 - 1) * ma
        self.rho_mixture = (ma + ms) / (ma / rho_a + ms / self.rho_solid)
        self.dP = self.w_friction * self.rho_mixture / (ma + ms)
        if self.dP >= self.P2 - self.P1:
            raise PressureShortageError('perte de charge %.0f Pa supérieure à la surpression disponible (%.0f Pa)'
                                        % (self.dP, self.P2 - self.P1))
        self.W_dot = (self.w_compression + self.w_friction) / self.efficiency
        self.E_kWh_t = self.W_dot / ms / 3600.0
        self.df = build_df(self, {
            "Débit d'air (kg/s)": ma, 'Charge (kg/kg)': self.loading, 'Régime': self.phase, 'Vitesse entrée (m/s)': u,
            'Saltation (m/s)': self.V_saltation, 'Perte de charge (Pa)': self.dP,
            'Puissance (kW)': self.W_dot / 1000, 'Énergie (kWh/t)': self.E_kWh_t})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('couper_2010', section='5.2', page='66 à 69', note='éq. 5.15 à 5.25, Example 5.2')]
