# -*- coding: utf-8 -*-
"""Séchage limité par la diffusion interne de l'eau (COMPORTEMENT) : durée, ou teneur en eau après une durée.

    E = (X - X_eq)/(X_0 - X_eq)       deuxième loi de Fick, solution exacte en série (``HeatTransfer.TransientSeries``)
    brique et cylindre fini : produit des solutions simples, une diffusivité par direction (bois, viande : D_1, D_2, D_3)

Dimensions COMPLÈTES (épaisseur, diamètre), échange sur les deux faces. Teneurs X en kg/kg de solide sec. ``h_m`` vide :
surface à l'équilibre dès le départ (résistance de l'air négligeable). ``DryingKinetics`` traite la vitesse constante et la
décroissance linéaire ; cette classe prend le relais quand la vitesse dépend de l'épaisseur au carré.

SOURCES (``references()``) : Seader, Henley et Roper 2011, § 3.3 p. 103 à 106 et § 18.4 p. 758 et 759 ; Dincer et Zamfirescu
2015, p. 205 ; Çengel et Ghajar 2015, table 4-2 p. 251.

VALIDATION (test/Reference/test_vb145_diffusion_drying.py), calculé / publié
    Seader 2011, Example 18.13, p. 758 et 759 (plaque de bois 25,4 mm, 45 à 10 %) : Fo 0,838 / 0,839 ; 41,7 / 41,8 h.
    Seader 2011, Example 3.12, p. 105 et 106 (bois anisotrope 5 x 10 x 20 cm, 20 à 5 %) : 135,3 / 136 h ; teneur au centre 11,8 /
        11,8 %.
    Dincer et Zamfirescu 2015, Example 5.3, p. 205 (cylindre de 10 mm, centre) : 7 695 / 7 363 s (+4,5 %) : la source emploie une
        corrélation de la première racine et de la constante, Biot 0,63 ; la série donne la racine exacte.

LIMITES
    * Diffusivité constante et isotherme, sans retrait ; X_eq donné. La période à vitesse constante doit être finie.
    * h_m rapporté à la teneur du SOLIDE (m/s, Biot = h_m L/D) : un coefficient côté air se convertit par le coefficient de
      partage du produit.
"""
import math

from HeatTransfer import TransientSeries
from ThermodynamicCycles.SolidsHandling._units import SolidsHandlingError as DryerError
from ThermodynamicCycles.SolidsHandling._units import not_negative, positive
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

SHAPES = ('plaque', 'cylindre', 'sphere', 'brique', 'cylindre_fini')


class Object:
    INTERFACE = {
        'titre': 'Séchage par diffusion interne', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'L_1', 'l': 'Épaisseur ou diamètre', 'u': 'm', 'defaut': None},
            {'k': 'L_2', 'l': 'Deuxième dimension, ou hauteur du cylindre fini', 'u': 'm', 'defaut': None},
            {'k': 'L_3', 'l': 'Troisième dimension', 'u': 'm', 'defaut': None},
            {'k': 'D_1', 'l': 'Diffusivité dans la direction 1', 'u': 'm2/s', 'defaut': None},
            {'k': 'D_2', 'l': 'Diffusivité dans la direction 2 (vide = direction 1)', 'u': 'm2/s', 'defaut': None},
            {'k': 'D_3', 'l': 'Diffusivité dans la direction 3 (vide = direction 1)', 'u': 'm2/s', 'defaut': None},
            {'k': 'h_m', 'l': "Coefficient de transfert de masse (vide = surface à l'équilibre)", 'u': 'm/s', 'defaut': None},
            {'k': 'X_0', 'l': 'Teneur en eau initiale', 'u': 'kg/kg sec', 'defaut': None},
            {'k': 'X_eq', 'l': "Teneur en eau d'équilibre", 'u': 'kg/kg sec', 'defaut': None},
            {'k': 'X_target', 'l': 'Teneur visée (solve = duree)', 'u': 'kg/kg sec', 'defaut': None},
            {'k': 't_drying', 'l': 'Durée (solve = etat)', 'u': 's', 'defaut': None},
            {'k': 'm_solid', 'l': 'Masse de solide sec (eau évaporée)', 'u': 'kg', 'defaut': None}],
        'choix': [
            {'k': 'shape', 'l': 'Forme', 'options': ['plaque', 'cylindre', 'sphere', 'brique', 'cylindre_fini'],
             'defaut': 'plaque'},
            {'k': 'solve', 'l': 'Grandeur cherchée', 'options': ['duree', 'etat'], 'defaut': 'duree'},
            {'k': 'where', 'l': 'Teneur visée', 'options': ['moyenne', 'centre'], 'defaut': 'moyenne'}],
        'resultats': [
            {'k': 't', 'l': 'Durée de séchage', 'u': 's'},
            {'k': 'X_mean', 'l': 'Teneur moyenne', 'u': 'kg/kg sec'},
            {'k': 'X_center', 'l': 'Teneur au centre', 'u': 'kg/kg sec'},
            {'k': 'E_mean', 'l': 'Part de l\'eau évaporable restante', 'u': ''},
            {'k': 'Fo', 'l': 'Nombre de Fourier (direction 1)', 'u': ''},
            {'k': 'Bi', 'l': 'Nombre de Biot (direction 1)', 'u': ''},
            {'k': 'm_water', 'l': 'Eau évaporée', 'u': 'kg'}]}

    def __init__(self):
        self.Timestamp = None
        for p in self.INTERFACE['parametres'] + self.INTERFACE['choix']:
            setattr(self, p['k'], p['defaut'])
        clear_results(self)

    def _factors(self):
        def one(shape, L, D, i):
            D = self.D_1 if D is None else D
            positive(**{'L_%d' % i: L, 'D_%d' % i: D})
            if self.h_m is not None:
                positive(h_m=self.h_m)
            return shape, L / 2, math.inf if self.h_m is None else self.h_m * L / 2 / D, D
        if self.shape in ('plaque', 'cylindre', 'sphere'):
            return [one(self.shape, self.L_1, self.D_1, 1)]
        if self.shape == 'brique':
            return [one('plaque', self.L_1, self.D_1, 1), one('plaque', self.L_2, self.D_2, 2),
                    one('plaque', self.L_3, self.D_3, 3)]
        if self.shape == 'cylindre_fini':
            return [one('cylindre', self.L_1, self.D_1, 1), one('plaque', self.L_2, self.D_2, 2)]
        raise DryerError('forme %r : %s' % (self.shape, ', '.join(SHAPES)))

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        if self.where not in ('moyenne', 'centre') or self.solve not in ('duree', 'etat'):
            raise DryerError('where = %r ou solve = %r inconnu' % (self.where, self.solve))
        factors = self._factors()
        not_negative(X_eq=self.X_eq)
        if not self.X_eq < self.X_0:
            raise DryerError('il faut X_eq < X_0 (reçu %g et %g)' % (self.X_eq, self.X_0))
        span = self.X_0 - self.X_eq
        if self.solve == 'duree':
            if self.X_target is None or not self.X_eq < self.X_target < self.X_0:
                raise DryerError('il faut X_eq < X_target < X_0 (reçu %g, %r, %g)' % (self.X_eq, self.X_target, self.X_0))
            t = TransientSeries.time_to_reach(factors, (self.X_target - self.X_eq) / span, self.where)
        else:
            not_negative(t_drying=self.t_drying)
            t = self.t_drying
        _, half, Bi, D = factors[0]
        self.t, self.Fo, self.Bi = t, D * t / half ** 2, Bi
        self.E_mean = TransientSeries.product(factors, t, 'moyenne')
        self.X_mean = self.X_eq + span * self.E_mean
        self.X_center = self.X_eq + span * TransientSeries.product(factors, t, 'centre')
        if self.m_solid is not None:
            positive(m_solid=self.m_solid)
            self.m_water = self.m_solid * (self.X_0 - self.X_mean)
        self.df = build_df(self, {
            'Durée (h)': t / 3600, 'Teneur moyenne (% sec)': 100 * self.X_mean, 'Teneur au centre (% sec)': 100 * self.X_center,
            'Fourier': self.Fo, 'Biot': Bi, 'Eau évaporée (kg)': self.m_water})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('seader_2011', section='3.3 et 18.4', page='103 à 106, 758 et 759', note='Examples 3.12 et 18.13'),
            cite('dincer_zamfirescu_2015', chapter='5', page='205', note='Example 5.3')] + TransientSeries.references()
