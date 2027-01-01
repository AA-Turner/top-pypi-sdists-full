# -*- coding: utf-8 -*-
"""Surface d'un filtre à gâteau à pression constante pour un volume de filtrat par cycle (DESIGN).

Surface qui donne ``V`` de filtrat par cycle, mêmes lois que ``CakeFiltration`` :

    cycle 'duree'     filtration pendant ``t_filtration`` (éq. 34)
    cycle 'optimal'   débit moyen V/(t_mort + t) maximal : V^2 = a t_mort (p. 6) ; la durée est un résultat,
                      égale au temps mort si la résistance du support est négligeable

Si ``thickness_max`` est donnée (demi-cadre), la surface est au moins celle qui y loge le gâteau (éq. 29) ; la
durée est alors plus courte et ``governing`` vaut 'epaisseur'. ``area_per_element`` (deux faces d'un
cadre) arrondit au nombre entier d'éléments. ``filter`` est le ``CakeFiltration`` obtenu.

SOURCE (``references()``) : Leclerc 1999, Techniques de l'Ingénieur J 3 501, p. 5, 6, 13 et 14.

VALIDATION (test/Reference/test_vb112_separators.py), § 4.2, p. 14, exemple pris à l'envers, calculé / publié :
    27,4 m3 en 2 h : 7,66 / 7,68 m2, soit 6 cadres de 1,28 m2 ; 33,7 m3 sous 25 mm de gâteau :
    7,69 / 7,68 m2, en 3,0 / « 3 h environ ». Cycle optimal sans support : durée = temps mort (p. 6).

LIMITES : celles de ``CakeFiltration`` ; optimum de production et non de coût (p. 6) ; le temps mort
(débâtissage, lavage des toiles) est une donnée.
"""
import math

from ThermodynamicCycles.Separation import CakeFiltration, cake_filtration as cf
from ThermodynamicCycles.Separation._common import clear_results, one_of, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


class Object:
    INTERFACE = {
        'titre': "Dimensionnement d'un filtre à gâteau", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'V', 'l': 'Volume de filtrat par cycle', 'u': 'm3', 'defaut': None},
            {'k': 'dP', 'l': 'Pression de filtration', 'u': 'Pa', 'defaut': None},
            {'k': 't_filtration', 'l': 'Durée de filtration (cycle duree)', 'u': 's', 'defaut': None},
            {'k': 't_dead', 'l': 'Temps mort par cycle', 'u': 's', 'defaut': None},
            {'k': 'solid_fraction', 'l': 'Fraction massique de solide', 'u': '', 'defaut': None},
            {'k': 'rho_filtrate', 'l': 'Masse volumique du filtrat', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu', 'l': 'Viscosité du filtrat', 'u': 'Pa.s', 'defaut': None},
            {'k': 'alpha', 'l': 'Résistance spécifique du gâteau (vide = Kozeny)', 'u': 'm/kg', 'defaut': None},
            {'k': 'R_medium', 'l': 'Résistance du support', 'u': '1/m', 'defaut': 0.0},
            {'k': 'd_particle', 'l': 'Diamètre des particules (Kozeny)', 'u': 'm', 'defaut': None},
            {'k': 'porosity', 'l': 'Porosité du gâteau', 'u': '', 'defaut': None},
            {'k': 'rho_solid', 'l': 'Masse volumique du solide', 'u': 'kg/m3', 'defaut': None},
            {'k': 'thickness_max', 'l': 'Épaisseur maximale du gâteau', 'u': 'm', 'defaut': None},
            {'k': 'area_per_element', 'l': 'Surface filtrante par élément (cadre)', 'u': 'm2', 'defaut': None}],
        'choix': [
            {'k': 'cycle', 'l': 'Cycle', 'options': ['duree', 'optimal'], 'defaut': 'duree'},
            {'k': 'moisture', 'l': 'Liquide retenu par le gâteau', 'options': ['calculee', 'negligee'],
             'defaut': 'calculee'}],
        'resultats': [
            {'k': 'area_min', 'l': 'Surface filtrante nécessaire', 'u': 'm2'},
            {'k': 'n_elements', 'l': "Nombre d'éléments", 'u': ''},
            {'k': 'area', 'l': 'Surface filtrante retenue', 'u': 'm2'},
            {'k': 't', 'l': 'Durée de filtration', 'u': 's'},
            {'k': 'thickness', 'l': 'Épaisseur du gâteau', 'u': 'm'},
            {'k': 'm_cake', 'l': 'Masse de gâteau sec par cycle', 'u': 'kg'},
            {'k': 'Q_mean', 'l': 'Débit moyen de filtrat, temps mort compris', 'u': 'm3/s'},
            {'k': 'governing', 'l': 'Critère dimensionnant', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.V = self.dP = self.t_filtration = self.t_dead = self.solid_fraction = self.rho_filtrate = None
        self.mu = self.alpha = self.d_particle = self.porosity = self.rho_solid = None
        self.thickness_max = self.area_per_element = None
        self.R_medium, self.cycle, self.moisture = 0.0, 'duree', 'calculee'
        self.filter = None
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.filter = None
        one_of('cycle', self.cycle, ('duree', 'optimal'))
        positive(V=self.V, dP=self.dP, mu=self.mu)
        if self.cycle == 'optimal' or self.t_dead is not None:
            positive(t_dead=self.t_dead)
        alpha, W = CakeFiltration.cake_properties(self)
        # le volume est proportionnel à la surface (éq. 34) : calcul pour 1 m2
        if self.cycle == 'duree':
            positive(t_filtration=self.t_filtration)
            per_m2 = cf.filtrate_volume(self.t_filtration, self.dP, 1.0, self.mu, alpha * W, self.R_medium)
        else:
            per_m2 = cf.optimal_cycle_volume(self.t_dead, self.dP, 1.0, self.mu, alpha * W)
        area_min, governing = self.V / per_m2, 'debit'
        if self.thickness_max is not None:
            positive(thickness_max=self.thickness_max, porosity=self.porosity, rho_solid=self.rho_solid)
            area_cake = self.V / cf.filtrate_volume_for_thickness(self.thickness_max, W, 1.0, self.porosity,
                                                                  self.rho_solid)
            if area_cake > area_min:
                area_min, governing = area_cake, 'epaisseur'
        area, n = area_min, None
        if self.area_per_element is not None:
            positive(area_per_element=self.area_per_element)
            n = math.ceil(area_min / self.area_per_element * (1 - 1e-9))
            area = n * self.area_per_element
        t = cf.filtration_time(self.V, self.dP, area, self.mu, alpha * W, self.R_medium)
        f = CakeFiltration.Object()
        for k in ('dP', 'solid_fraction', 'rho_filtrate', 'mu', 'alpha', 'R_medium', 'd_particle', 'porosity',
                  'rho_solid', 'thickness_max', 'moisture'):
            setattr(f, k, getattr(self, k))
        f.area, f.t = area, t
        f.calculate()
        self.filter, self.area_min, self.n_elements, self.area = f, area_min, n, area
        self.t, self.thickness, self.m_cake, self.governing = t, f.thickness, f.m_cake, governing
        if self.t_dead is not None:
            self.Q_mean = self.V / (self.t_dead + t)
        self.df = build_df(self, {
            'Surface nécessaire (m2)': area_min, 'Éléments': n, 'Surface retenue (m2)': area,
            'Durée de filtration (min)': t / 60, 'Épaisseur (mm)': None if f.thickness is None else 1000 * f.thickness,
            'Critère dimensionnant': governing})


def references():
    return [cf.citation()]
