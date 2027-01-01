# -*- coding: utf-8 -*-
"""Cyclone gaz-solide donné : rendement de captage et perte de charge (COMPORTEMENT).

Classe à interface au-dessus des fonctions de ``Separation.cyclone`` (méthode de Stairmand), dont elle ne
change aucune valeur : ``collection_efficiency`` (éq. 18.23, Fig. 18.33) et ``pressure_drop`` (éq. 18.24).
``Q`` est le débit total, partagé également entre ``n_parallel`` cyclones identiques de diamètre ``D``.
``sizes_um`` et ``mass_fractions`` : granulométrie à l'entrée, une taille représentative par tranche.
``c_out`` n'est donnée que si la teneur d'entrée ``c_in`` l'est.

SOURCE (``references()``) : Towler & Sinnott 2022, § 18.5.3, p. 767 à 773.

VALIDATION (test/Reference/test_vb112_separators.py), Example 18.2, p. 771 à 773 (quatre cyclones de 0,42 m,
4000 m3/h d'azote à 150 °C), calculé / publié : facteur d'échelle 1,42 / 1,42 ; rendement 90,3 / 88,7 % ;
    perte de charge 580 / 640 Pa avec le rayon de l'exemple (0,19 m), 497 / 640 Pa sans lui.

ÉCARTS DOCUMENTÉS, NON CORRIGÉS : rendement +1,6 point et perte de charge -9 % (-22 % avec le rayon par
défaut) ; causes détaillées dans ``Separation.cyclone``.

LIMITES : celles de ``Separation.cyclone`` (gaz sans solides pour la perte de charge, pas de réentraînement) ;
répartition supposée égale entre cyclones. La vitesse d'entrée hors de 9 à 27 m/s est signalée par
``velocity_ok``, pas refusée. En 'high_throughput' le rayon ``tangent_radius`` est à fournir.
"""
from ThermodynamicCycles.Separation import cyclone
from ThermodynamicCycles.Separation._common import SeparationError, clear_results, positive
from ThermodynamicCycles.results_frame import build_df, vider_si_refus


def check_count(n):
    """Nombre entier >= 1 de cyclones en parallèle."""
    if n is None or n < 1 or n != int(n):
        raise SeparationError('n_parallel : entier >= 1 exigé (reçu %r)' % (n,))
    return int(n)


class Object:
    INTERFACE = {
        'titre': 'Cyclone gaz-solide', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'Q', 'l': 'Débit total de gaz', 'u': 'm3/s', 'defaut': None},
            {'k': 'rho_gas', 'l': 'Masse volumique du gaz', 'u': 'kg/m3', 'defaut': None},
            {'k': 'mu_gas', 'l': 'Viscosité du gaz', 'u': 'Pa.s', 'defaut': None},
            {'k': 'rho_solid', 'l': 'Masse volumique du solide', 'u': 'kg/m3', 'defaut': None},
            {'k': 'sizes_um', 'l': 'Tailles des tranches', 'u': 'µm', 'defaut': None},
            {'k': 'mass_fractions', 'l': 'Fractions massiques des tranches', 'u': '', 'defaut': None},
            {'k': 'D', 'l': "Diamètre d'un cyclone", 'u': 'm', 'defaut': None},
            {'k': 'n_parallel', 'l': 'Cyclones en parallèle', 'u': '', 'defaut': 1},
            {'k': 'c_in', 'l': 'Teneur en solides à l\'entrée', 'u': 'kg/m3', 'defaut': None},
            {'k': 'tangent_radius', 'l': "Rayon tangent à l'axe de l'entrée (vide = source)", 'u': 'm',
             'defaut': None}],
        'choix': [
            {'k': 'geometry', 'l': 'Géométrie normalisée', 'options': ['high_efficiency', 'high_throughput'],
             'defaut': 'high_efficiency'}],
        'resultats': [
            {'k': 'efficiency', 'l': 'Rendement de captage', 'u': ''},
            {'k': 'dP', 'l': 'Perte de charge', 'u': 'Pa'},
            {'k': 'u_inlet', 'l': "Vitesse d'entrée", 'u': 'm/s'},
            {'k': 'velocity_ok', 'l': "Vitesse d'entrée entre 9 et 27 m/s", 'u': ''},
            {'k': 'scaling_factor', 'l': "Facteur d'échelle", 'u': ''},
            {'k': 'grade_efficiencies', 'l': 'Rendement par tranche', 'u': ''},
            {'k': 'exit_fractions', 'l': 'Granulométrie en sortie', 'u': ''},
            {'k': 'c_out', 'l': 'Teneur en solides à la sortie', 'u': 'kg/m3'}]}

    def __init__(self):
        self.Timestamp = None
        self.Q = self.rho_gas = self.mu_gas = self.rho_solid = self.D = None
        self.sizes_um = self.mass_fractions = self.c_in = self.tangent_radius = None
        self.n_parallel, self.geometry = 1, 'high_efficiency'
        clear_results(self)

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        positive(Q=self.Q, rho_gas=self.rho_gas, mu_gas=self.mu_gas, rho_solid=self.rho_solid, D=self.D)
        if self.c_in is not None:
            positive(c_in=self.c_in)
        if self.sizes_um is None or self.mass_fractions is None:
            raise SeparationError('granulométrie exigée : sizes_um et mass_fractions')
        if self.rho_solid <= self.rho_gas:
            raise SeparationError('le solide doit être plus dense que le gaz')
        q = self.Q / check_count(self.n_parallel)
        r = cyclone.collection_efficiency(self.sizes_um, self.mass_fractions, self.D, q,
                                          self.rho_solid - self.rho_gas, self.mu_gas, self.geometry)
        p = cyclone.pressure_drop(self.D, q, self.rho_gas, self.geometry, self.tangent_radius)
        self.efficiency, self.scaling_factor = r['overall_efficiency'], r['scaling_factor']
        self.grade_efficiencies, self.exit_fractions = r['grade_efficiencies'], r['exit_fractions']
        self.dP, self.u_inlet = p['delta_P_Pa'], p['u_inlet_m_s']
        self.velocity_ok = p['inlet_velocity_in_range']
        if self.c_in is not None:
            self.c_out = self.c_in * (1 - self.efficiency)
        self.df = build_df(self, {
            'Rendement (%)': 100 * self.efficiency, 'Perte de charge (Pa)': self.dP,
            "Vitesse d'entrée (m/s)": self.u_inlet, "Facteur d'échelle": self.scaling_factor,
            'Teneur en sortie (g/m3)': None if self.c_out is None else 1000 * self.c_out})


def references():
    return [cyclone.CITATION_CYCLONE]
