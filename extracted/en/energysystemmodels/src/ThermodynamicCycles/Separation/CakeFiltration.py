# -*- coding: utf-8 -*-
"""Filtre à gâteau de surface donnée : filtrat, gâteau et perte de charge (COMPORTEMENT).

Classe à interface au-dessus des fonctions de ``Separation.cake_filtration`` (Leclerc 1999), dont elle ne
change aucune valeur :

    mode 'pression_constante'   ``dP`` et ``t`` -> volume de filtrat (éq. 34) et débit final
    mode 'debit_constant'       ``Q`` et ``t``  -> V = Q t et pression en fin de filtration (éq. 27)

``alpha`` : résistance spécifique mesurée ; vide, elle vient de Kozeny-Carman (éq. 20) avec ``d_particle``,
``porosity`` et ``rho_solid``. ``moisture`` : 'calculee' tient compte du liquide retenu par le gâteau (éq. 10 et
13, porosité et masse volumique du solide exigées), 'negligee' prend W = rho s (éq. 14, suspension diluée).
L'épaisseur n'est donnée que si ``porosity`` et ``rho_solid`` le sont ; au-delà de ``thickness_max`` (demi-cadre
d'un filtre-presse), le calcul est refusé.

SOURCE (``references()``) : Leclerc 1999, Techniques de l'Ingénieur J 3 501, p. 3 à 6, 13 et 14.

VALIDATION (test/Reference/test_vb112_separators.py), calculé / publié
    § 4.1, p. 13 (0,5 m2, 0,8 bar, 5 min) : 2,47 / 2,4 m3 (+3 %, la source arrondit 0,1431 à 0,14) ; gâteau
        4,64 / 4,5 cm (même cause).
    § 4.2, p. 14 (filtre-presse de 7,68 m2, 0,7 bar) : 5,2 à 27,4 m3 en 5 à 120 min, à 1,5 % près.

LIMITES : celles de ``Separation.cake_filtration`` : gâteau incompressible (sinon saisir ``alpha`` mesurée à la
pression de service), filtrat newtonien, ni lavage ni essorage.
"""
from ThermodynamicCycles.Separation import cake_filtration as cf
from ThermodynamicCycles.Separation._common import SeparationError, clear_results, one_of, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


def cake_properties(m):
    """(alpha, W) du modèle : résistance spécifique (m/kg) et gâteau sec par m3 de filtrat (kg/m3)."""
    one_of('humidité du gâteau', m.moisture, ('calculee', 'negligee'))
    alpha = m.alpha
    if alpha is None:
        positive(d_particle=m.d_particle, porosity=m.porosity, rho_solid=m.rho_solid)
        alpha = cf.specific_resistance(m.d_particle, m.porosity, m.rho_solid)
    positive(alpha=alpha, solid_fraction=m.solid_fraction, rho_filtrate=m.rho_filtrate)
    ratio = None
    if m.moisture == 'calculee':
        positive(porosity=m.porosity, rho_solid=m.rho_solid)
        ratio = cf.moisture_ratio(m.porosity, m.rho_filtrate, m.rho_solid)
    return alpha, cf.dry_cake_per_filtrate(m.solid_fraction, m.rho_filtrate, ratio)


class Object:
    INTERFACE = {
        'titre': 'Filtre à gâteau', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'area', 'l': 'Surface filtrante', 'u': 'm2', 'defaut': None},
            {'k': 't', 'l': 'Durée de filtration', 'u': 's', 'defaut': None},
            {'k': 'dP', 'l': 'Pression de filtration (pression constante)', 'u': 'Pa', 'defaut': None},
            {'k': 'Q', 'l': 'Débit de filtrat (débit constant)', 'u': 'm3/s', 'defaut': None},
            {'k': 'solid_fraction', 'l': 'Fraction massique de solide', 'u': '', 'defaut': None},
            {'k': 'rho_filtrate', 'l': 'Masse volumique du filtrat', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu', 'l': 'Viscosité du filtrat', 'u': 'Pa.s', 'defaut': None},
            {'k': 'alpha', 'l': 'Résistance spécifique du gâteau (vide = Kozeny)', 'u': 'm/kg', 'defaut': None},
            {'k': 'R_medium', 'l': 'Résistance du support', 'u': '1/m', 'defaut': 0.0},
            {'k': 'd_particle', 'l': 'Diamètre des particules (Kozeny)', 'u': 'm', 'defaut': None},
            {'k': 'porosity', 'l': 'Porosité du gâteau', 'u': '', 'defaut': None},
            {'k': 'rho_solid', 'l': 'Masse volumique du solide', 'u': 'kg/m3', 'defaut': None},
            {'k': 'thickness_max', 'l': 'Épaisseur maximale du gâteau', 'u': 'm', 'defaut': None}],
        'choix': [
            {'k': 'mode', 'l': 'Conduite', 'options': ['pression_constante', 'debit_constant'],
             'defaut': 'pression_constante'},
            {'k': 'moisture', 'l': 'Liquide retenu par le gâteau', 'options': ['calculee', 'negligee'],
             'defaut': 'calculee'}],
        'resultats': [
            {'k': 'V', 'l': 'Volume de filtrat', 'u': 'm3'},
            {'k': 'Q_end', 'l': 'Débit de filtrat final', 'u': 'm3/s'},
            {'k': 'dP_end', 'l': 'Perte de charge finale', 'u': 'Pa'},
            {'k': 'dP_cake', 'l': 'Part du gâteau', 'u': 'Pa'},
            {'k': 'm_cake', 'l': 'Masse de gâteau sec', 'u': 'kg'},
            {'k': 'thickness', 'l': 'Épaisseur du gâteau', 'u': 'm'},
            {'k': 'alpha_used', 'l': 'Résistance spécifique retenue', 'u': 'm/kg'},
            {'k': 'W', 'l': 'Gâteau sec par m3 de filtrat', 'u': 'kg/m3'}]}

    def __init__(self):
        self.Timestamp = None
        self.area = self.t = self.dP = self.Q = self.solid_fraction = self.rho_filtrate = self.mu = None
        self.alpha = self.d_particle = self.porosity = self.rho_solid = self.thickness_max = None
        self.R_medium, self.mode, self.moisture = 0.0, 'pression_constante', 'calculee'
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        one_of('conduite', self.mode, ('pression_constante', 'debit_constant'))
        positive(area=self.area, t=self.t, mu=self.mu)
        alpha, W = cake_properties(self)
        k = dict(area=self.area, viscosity=self.mu, alpha_W=alpha * W, R_medium=self.R_medium)
        if self.mode == 'pression_constante':
            positive(dP=self.dP)
            V = cf.filtrate_volume(self.t, self.dP, **k)
            Q = self.dP / cf.pressure_drop(V, 1.0, **k)['delta_P_Pa']      # éq. 27, linéaire en débit
        else:
            positive(Q=self.Q)
            V, Q = self.Q * self.t, self.Q
        p = cf.pressure_drop(V, Q, **k)
        thickness = None
        if self.porosity is not None and self.rho_solid is not None:
            thickness = cf.cake_thickness(V, W, self.area, self.porosity, self.rho_solid)
        if self.thickness_max is not None:
            positive(thickness_max=self.thickness_max)
            if thickness is None:
                raise SeparationError('thickness_max : porosity et rho_solid exigées pour contrôler l\'épaisseur')
            if thickness > self.thickness_max * (1 + 1e-9):
                raise SeparationError('filtre plein : gâteau de %.1f mm pour %.1f mm admis, réduire la durée'
                                      % (1000 * thickness, 1000 * self.thickness_max))
        self.V, self.Q_end, self.dP_end, self.dP_cake = V, Q, p['delta_P_Pa'], p['delta_P_cake_Pa']
        self.m_cake, self.thickness, self.alpha_used, self.W = W * V, thickness, alpha, W
        self.df = build_df(self, {
            'Filtrat (m3)': V, 'Débit final (m3/h)': 3600 * Q, 'Perte de charge finale (bar)': self.dP_end / 1e5,
            'Gâteau sec (kg)': self.m_cake, 'Épaisseur (mm)': None if thickness is None else 1000 * thickness})


def references():
    return [cf.citation()]
