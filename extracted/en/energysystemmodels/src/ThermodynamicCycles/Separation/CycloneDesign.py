# -*- coding: utf-8 -*-
"""Dimensionnement d'une batterie de cyclones : nombre et diamètre pour un débit donné (DESIGN).

Démarche de la p. 770 et 771 : diamètre pour la vitesse d'entrée visée (15 m/s), rendement à ce diamètre,
puis diamètre plus petit (davantage de cyclones en parallèle) tant que le rendement ``efficiency_min`` ou le
diamètre maximal ``D_max`` n'est pas tenu. ``n_parallel`` impose le nombre. À vitesse d'entrée donnée, la perte
de charge ne dépend pas du nombre : au-delà de ``dP_max``, réduire la vitesse. ``cyclone`` est le
``CycloneSeparator`` obtenu ; les calculs sont ceux de ``Separation.cyclone``.

SOURCE (``references()``) : Towler & Sinnott 2022, § 18.5.3, p. 767 à 773.

VALIDATION (test/Reference/test_vb112_separators.py), Example 18.2, p. 772, calculé / publié : un cyclone
    0,861 / 0,84 m ; quatre cyclones 0,430 / 0,42 m (+2,5 %, le livre arrondit l'aire d'entrée à 0,07 m2) ;
    rendement 90,0 / 88,7 %, pour 80 % exigés.

ÉCART DOCUMENTÉ, NON CORRIGÉ : avec les courbes tracées, un seul cyclone de 0,86 m atteint déjà 86,7 %
pour 80 % exigés. Le livre l'écarte sans calcul, comme trop loin du diamètre d'essai (0,203 m) : cette règle n'est pas
chiffrée dans la source, elle se saisit par ``D_max``.

LIMITES : celles de ``CycloneSeparator`` ; ni coût ni optimisation (étape 8 de la source).
"""
from ThermodynamicCycles.Separation import CycloneSeparator, cyclone
from ThermodynamicCycles.Separation._common import SeparationError, clear_results, fraction, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


class Object:
    INTERFACE = {
        'titre': "Dimensionnement d'une batterie de cyclones", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'Q', 'l': 'Débit total de gaz', 'u': 'm3/s', 'defaut': None},
            {'k': 'rho_gas', 'l': 'Masse volumique du gaz', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_gas', 'l': 'Viscosité du gaz', 'u': 'Pa.s', 'defaut': None},
            {'k': 'rho_solid', 'l': 'Masse volumique du solide', 'u': 'kg/m3', 'defaut': None},
            {'k': 'sizes_um', 'l': 'Tailles des tranches', 'u': 'µm', 'defaut': None},
            {'k': 'mass_fractions', 'l': 'Fractions massiques des tranches', 'u': '', 'defaut': None},
            {'k': 'inlet_velocity', 'l': "Vitesse d'entrée visée", 'u': 'm/s', 'defaut': 15.0},
            {'k': 'n_parallel', 'l': 'Nombre de cyclones imposé (vide = calculé)', 'u': '', 'defaut': None},
            {'k': 'n_max', 'l': 'Nombre maximal de cyclones', 'u': '', 'defaut': 50},
            {'k': 'efficiency_min', 'l': 'Rendement exigé', 'u': '', 'defaut': None},
            {'k': 'D_max', 'l': "Diamètre maximal d'un cyclone", 'u': 'm', 'defaut': None},
            {'k': 'dP_max', 'l': 'Perte de charge admise', 'u': 'Pa', 'defaut': None},
            {'k': 'tangent_radius_ratio', 'l': "Rayon tangent à l'axe de l'entrée / diamètre (vide = source)",
             'u': '', 'defaut': None}],
        'choix': [
            {'k': 'geometry', 'l': 'Géométrie normalisée', 'options': ['high_efficiency', 'high_throughput'],
             'defaut': 'high_efficiency'}],
        'resultats': [
            {'k': 'n', 'l': 'Nombre de cyclones', 'u': ''},
            {'k': 'D', 'l': "Diamètre d'un cyclone", 'u': 'm'},
            {'k': 'inlet_height', 'l': "Hauteur de l'entrée", 'u': 'm'},
            {'k': 'inlet_width', 'l': "Largeur de l'entrée", 'u': 'm'},
            {'k': 'exit_diameter', 'l': 'Diamètre de la sortie de gaz', 'u': 'm'},
            {'k': 'total_height', 'l': 'Hauteur totale', 'u': 'm'},
            {'k': 'efficiency', 'l': 'Rendement de captage', 'u': ''},
            {'k': 'dP', 'l': 'Perte de charge', 'u': 'Pa'}]}

    def __init__(self):
        self.Timestamp = None
        self.Q = self.rho_gas = self.mu_gas = self.rho_solid = self.sizes_um = self.mass_fractions = None
        self.n_parallel = self.efficiency_min = self.D_max = self.dP_max = self.tangent_radius_ratio = None
        self.inlet_velocity, self.n_max, self.geometry = 15.0, 50, 'high_efficiency'
        self.cyclone = None
        clear_results(self)

    def _battery(self, n):
        c = CycloneSeparator.Object()
        for k in ('Q', 'rho_gas', 'mu_gas', 'rho_solid', 'sizes_um', 'mass_fractions', 'geometry'):
            setattr(c, k, getattr(self, k))
        c.n_parallel = n
        c.D = cyclone.design_diameter(self.Q, self.geometry, self.inlet_velocity, n)
        if self.tangent_radius_ratio is not None:
            c.tangent_radius = self.tangent_radius_ratio * c.D
        c.calculate()
        return c

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        self.cyclone = None
        positive(Q=self.Q)
        for k in ('D_max', 'dP_max', 'tangent_radius_ratio'):
            if getattr(self, k) is not None:
                positive(**{k: getattr(self, k)})
        if self.efficiency_min is not None:
            fraction(efficiency_min=self.efficiency_min)
        if self.n_parallel is None:
            numbers = range(1, CycloneSeparator.check_count(self.n_max) + 1)
        else:
            numbers = (CycloneSeparator.check_count(self.n_parallel),)
        for n in numbers:
            c = self._battery(n)
            if self.dP_max is not None and c.dP > self.dP_max:
                raise SeparationError("perte de charge %.0f Pa pour %.0f Pa admis : réduire la vitesse d'entrée "
                                      '(%g m/s)' % (c.dP, self.dP_max, self.inlet_velocity))
            if ((self.D_max is None or c.D <= self.D_max)
                    and (self.efficiency_min is None or c.efficiency >= self.efficiency_min)):
                break
        else:
            raise SeparationError('%d cyclone(s) de %.3f m : rendement %.1f %%, exigences non tenues (rendement %s, '
                                  'diamètre maximal %s)' % (n, c.D, 100 * c.efficiency, self.efficiency_min, self.D_max))
        g = cyclone.GEOMETRY[self.geometry]
        self.cyclone, self.n, self.D = c, n, c.D
        self.inlet_height, self.inlet_width = g['inlet_height'] * c.D, g['inlet_width'] * c.D
        self.exit_diameter, self.total_height = g['exit_diameter'] * c.D, g['total_height'] * c.D
        self.efficiency, self.dP = c.efficiency, c.dP
        self.df = build_df(self, {
            'Nombre de cyclones': n, 'Diamètre (m)': c.D, 'Hauteur totale (m)': self.total_height,
            'Rendement (%)': 100 * c.efficiency, 'Perte de charge (Pa)': c.dP})


def references():
    return [cyclone.CITATION_CYCLONE]
