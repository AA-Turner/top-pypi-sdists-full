# -*- coding: utf-8 -*-
"""Lit fixe d'oxyde de zinc existant : soufre retenu, durée avant saturation, perte de charge (COMPORTEMENT).

La masse à prévoir pour une durée donnée se calcule avec ``ZincOxideBedDesign`` (mêmes équations).

    ZnO + H2S -> ZnS + H2O
    soufre retenu (kg/s) = F/M_gaz (y_entrée - y_sortie) M_S        durée = capacité x masse de ZnO / soufre retenu
    perte de charge : équation d'Ergun par ``ErgunPackedBed`` (A = 300, B' = 3,5)

SOURCES (``references()``) : Higman et van der Burgt 2003, ch. 8 p. 312 : capacité d'environ 20 % en masse entre 350 et 400 °C,
sortie sous 0,1 ppmv, lit non régénérable ; Towler et Sinnott 2022, éq. 15.28 (Ergun).

VALIDATION (test/Reference/test_vb130_zinc_oxide_bed.py), calculé / publié
    Higman et van der Burgt 2003, p. 312 et table 7-5 p. 253 : gaz naturel, 397 kmol/h, 100 ppmv de soufre : 10,2 / « about 10 »
        t/an de soufre et 50,9 / « about 50 » t/an de ZnO pour 8 000 h/an. La source ne donne pas les heures : à 8 760 h/an
        le calcul rend 11,2 et 55,8 t/an.
    Perte de charge : ``ErgunPackedBed``, Towler et Sinnott 2022, ex. 15.4 (+0,1 %).

LIMITES
    * Bilan à saturation complète : le front de réaction, la vitesse spatiale et la cinétique ne sont pas calculés ; un lit réel
      perce avant la saturation (``utilization`` < 1 pour en tenir compte, valeur à fournir).
    * Soufre sous forme de H2S. COS et mercaptans demandent une hydrogénation en amont (p. 312).
    * Capacité par défaut valable de 350 à 400 °C ; en dehors, elle doit être saisie, sinon refus.
    * Les traces retirées ne modifient ni le débit ni la composition du gaz ; réaction prise sans effet thermique.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.Hydraulic import ErgunPackedBed
from ThermodynamicCycles.Hydraulic.fluid_regime import detect_regime
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

#: Higman et van der Burgt 2003, p. 312 : « a pick-up capacity of around 20% by weight », de 350 à 400 °C
CAPACITY = 0.20
T_RANGE = (350.0 + 273.15, 400.0 + 273.15)


class ZincOxideBedError(ValueError):
    """Donnée impossible ou hors du domaine de la source."""


def molar_masses():
    """(M du soufre, M de ZnO) en kg/mol, bibliothèque ``chemicals``."""
    from chemicals.elements import molecular_weight
    return molecular_weight({'S': 1}) / 1e3, molecular_weight({'Zn': 1, 'O': 1}) / 1e3


def check_positive(**values):
    for name, v in values.items():
        if v is None or not v > 0:
            raise ZincOxideBedError("%s : valeur > 0 exigée (reçu %r)" % (name, v))


def sulfur_uptake(m):
    """Contrôle du gaz et des teneurs ; rend (soufre retenu kg/s, capacité kg de S par kg de ZnO, T entrée K)."""
    p = m.Inlet
    if p.fluid is None or p.P is None or p.h is None:
        raise ZincOxideBedError("Inlet : fluide, pression et enthalpie exigés")
    check_positive(**{'Inlet.F': p.F, 'S_in_ppmv': m.S_in_ppmv, 'utilization': m.utilization})
    if m.S_out_ppmv is None or not 0 <= m.S_out_ppmv < m.S_in_ppmv < 1e6:
        raise ZincOxideBedError("teneurs en soufre : 0 <= sortie < entrée < 1e6 ppmv exigé")
    if m.utilization > 1:
        raise ZincOxideBedError("utilization : au plus 1")
    if detect_regime(p.fluid, p.P, p.h).regime not in ('gas', 'undetermined'):
        raise ZincOxideBedError("le lit traite un gaz : état d'entrée liquide ou diphasique")
    T = ThermoPropsSI('T', 'P', p.P, 'H', p.h, p.fluid)
    capacity = m.capacity
    if capacity is None:
        if not T_RANGE[0] - 0.5 <= T <= T_RANGE[1] + 0.5:
            raise ZincOxideBedError("gaz à %.0f °C : la capacité de 20 %% n'est publiée que de 350 à 400 °C ; saisir capacity"
                                    % (T - 273.15))
        capacity = CAPACITY
    check_positive(capacity=capacity)
    M_S, M_ZnO = molar_masses()
    if capacity > M_S / M_ZnO:
        raise ZincOxideBedError("capacity = %.3f : au-delà de la stoechiométrie ZnO -> ZnS (%.3f)" % (capacity, M_S / M_ZnO))
    if m.M_gas is not None:
        check_positive(M_gas=m.M_gas)
    M = m.M_gas / 1e3 if m.M_gas is not None else ThermoPropsSI('M', 'P', p.P, 'T', T, p.fluid)
    return p.F / M * (m.S_in_ppmv - m.S_out_ppmv) * 1e-6 * M_S, capacity, T


def bed_pressure_drop(m, L):
    """Perte de charge du lit (Pa) et vitesse superficielle (m/s) ; (None, None) si aucune donnée de garnissage."""
    data = {'D_bed': m.D_bed, 'd_particle': m.d_particle, 'void_fraction': m.void_fraction}
    if m.d_particle is None and m.void_fraction is None:
        return None, None
    check_positive(L_bed=L, **data)
    b = ErgunPackedBed.Object()
    b.d_hyd, b.l0, b.dgr, b.epsilon_prime, b.A_lam, b.Bprime = m.D_bed, L, m.d_particle, m.void_fraction, 300.0, 3.5
    b.Inlet.fluid, b.Inlet.P, b.Inlet.h, b.Inlet.F = m.Inlet.fluid, m.Inlet.P, m.Inlet.h, m.Inlet.F
    b.calculate()
    if b.delta_P > 0.1 * m.Inlet.P:
        raise ZincOxideBedError("perte de charge de %.0f kPa, plus de 10 %% de la pression : masse volumique constante non "
                                "valable" % (b.delta_P / 1e3))
    return b.delta_P, b.w1


def set_outlet(m, dP):
    m.Outlet.fluid, m.Outlet.h, m.Outlet.F = m.Inlet.fluid, m.Inlet.h, m.Inlet.F
    m.Outlet.P = m.Inlet.P - (dP or 0.0)


class Object:
    INTERFACE = {
        'titre': "Lit d'oxyde de zinc (existant)", 'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'm_ZnO', 'l': "Masse d'oxyde de zinc", 'u': 'kg', 'defaut': None},
            {'k': 'S_in_ppmv', 'l': "Teneur en soufre à l'entrée", 'u': 'ppmv', 'defaut': None},
            {'k': 'S_out_ppmv', 'l': 'Teneur en soufre à la sortie', 'u': 'ppmv', 'defaut': 0.0},
            {'k': 'capacity', 'l': 'Capacité en soufre (vide = 0,20 de 350 à 400 °C)', 'u': 'kg/kg', 'defaut': None},
            {'k': 'utilization', 'l': 'Part de la capacité utilisée avant percée', 'u': '', 'defaut': 1.0},
            {'k': 'M_gas', 'l': 'Masse molaire du gaz (vide = CoolProp)', 'u': 'g/mol', 'defaut': None},
            {'k': 'hours_run', 'l': 'Heures déjà faites', 'u': 'h', 'defaut': 0.0},
            {'k': 'hours_per_year', 'l': 'Heures de marche par an', 'u': 'h/an', 'defaut': 8760.0},
            {'k': 'D_bed', 'l': 'Diamètre du lit (perte de charge)', 'u': 'm', 'defaut': None},
            {'k': 'L_bed', 'l': 'Hauteur du lit (perte de charge)', 'u': 'm', 'defaut': None},
            {'k': 'd_particle', 'l': 'Diamètre des grains (perte de charge)', 'u': 'm', 'defaut': None},
            {'k': 'void_fraction', 'l': 'Porosité du lit (perte de charge)', 'u': '', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'm_dot_S', 'l': 'Soufre retenu', 'u': 'kg/s'},
            {'k': 'S_per_year', 'l': 'Soufre retenu par an', 'u': 't/an'},
            {'k': 'ZnO_per_year', 'l': 'Oxyde de zinc consommé par an', 'u': 't/an'},
            {'k': 'life_h', 'l': 'Durée du lit neuf', 'u': 'h'},
            {'k': 'saturation', 'l': 'Part de la capacité déjà consommée', 'u': ''},
            {'k': 'remaining_h', 'l': 'Durée restante', 'u': 'h'},
            {'k': 'dP', 'l': 'Perte de charge (vide = non calculée)', 'u': 'Pa'},
            {'k': 'w', 'l': 'Vitesse superficielle', 'u': 'm/s'}],
        'exemple_entrees': [{'fluide': 'Methane', 'debit_kg_s': 1.7691, 't_c': 375.0, 'p_bar': 36.0}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet, self.Outlet = FluidPort(), FluidPort()
        self.m_ZnO = self.S_in_ppmv = self.capacity = self.M_gas = None
        self.D_bed = self.L_bed = self.d_particle = self.void_fraction = None
        self.S_out_ppmv, self.utilization, self.hours_run, self.hours_per_year = 0.0, 1.0, 0.0, 8760.0
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        check_positive(m_ZnO=self.m_ZnO, hours_per_year=self.hours_per_year)
        if self.hours_run is None or not self.hours_run >= 0:
            raise ZincOxideBedError("hours_run : valeur >= 0 exigée (reçu %r)" % (self.hours_run,))
        if self.hours_per_year > 8784:
            raise ZincOxideBedError("hours_per_year : au plus 8 784 h")
        self.m_dot_S, capacity, _ = sulfur_uptake(self)
        used = capacity * self.utilization
        self.life_h = used * self.m_ZnO / self.m_dot_S / 3600.0
        if self.hours_run > self.life_h:
            raise ZincOxideBedError("lit saturé depuis %.0f h (durée %.0f h) : la teneur de sortie n'est plus tenue"
                                    % (self.hours_run - self.life_h, self.life_h))
        self.saturation, self.remaining_h = self.hours_run / self.life_h, self.life_h - self.hours_run
        self.S_per_year = self.m_dot_S * 3.6 * self.hours_per_year
        self.ZnO_per_year = self.S_per_year / used
        self.dP, self.w = bed_pressure_drop(self, self.L_bed)
        set_outlet(self, self.dP)
        self.df = build_df(self, {
            'Soufre retenu (kg/h)': 3600 * self.m_dot_S, 'Soufre retenu (t/an)': self.S_per_year,
            'ZnO consommé (t/an)': self.ZnO_per_year, 'Durée du lit neuf (h)': self.life_h,
            'Part consommée': self.saturation, 'Durée restante (h)': self.remaining_h, 'Perte de charge (Pa)': self.dP})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('higman_2003', chapter='7 et 8', page='253 et 312', note='capacité 20 % en masse, table 7-5'),
            cite('towler_sinnott_2022', page='552', note='éq. 15.28, Ergun')]
