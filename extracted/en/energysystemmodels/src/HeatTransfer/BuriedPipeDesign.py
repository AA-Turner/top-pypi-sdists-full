# -*- coding: utf-8 -*-
"""Épaisseur d'isolant d'une conduite enterrée pour une perte ou une température visée (DESIGN).

La couche numéro ``layer`` de ``layers`` est dimensionnée : son épaisseur saisie est ignorée. Les épaisseurs
0, pas, 2 pas... jusqu'à ``thickness_max`` sont essayées avec ``BuriedPipe.Object`` ; la première qui tient la cible
est retenue. Cibles (``target``) :

    'perte'               |q| <= ``q_max``
    'couche_protegee'     température la plus chaude (face intérieure) de la couche ``protected_layer`` <= ``T_max``
    'temperature_surface' température de la surface extérieure de la conduite <= ``T_max``

``protected_layer`` est l'isolant qui craint la chaleur : mousse posée autour d'une laine minérale. La dernière cible
protège la gaine.

SOURCE (``references()``) : ASHRAE Handbook HVAC Systems and Equipment 2024 (SI), ch. 12, Examples 6 et 7, p. 12.20 à
12.22 (« adjusted in 12.7 mm increments to find the minimum mineral wool insulation thickness »).

VALIDATION (test/Reference/test_vb141_buried_pipe.py), calculé / publié
    Table 11, mousse <= 250 °F, pas de 0,5 in (données I-P de l'édition 2016, p. 12.20) : 4,0 / 4,0 in ; 2,0 / 2,0 ;
        3,5 / 3,5 ; 2,0 / 2,0 in.
    Example 6, mousse <= 120 °C : 120 mm au pas de 5 mm (116 au pas de 1 mm) / « about 125 mm ».
    Example 13, p. 12.26, sens inverse : 80 mm pour 48,6 W/m publiés à 80 mm.

LIMITES
    * Celles de ``BuriedPipe``. Aucun coût : voir EconomicInsulationThickness pour l'épaisseur économique.
    * Cible de température : conduite plus chaude que le sol seulement.
    * Une couche de k selon T dont la moyenne sort de sa table pendant la recherche est refusée, sauf si une épaisseur
      suivante convient : l'épaisseur refusée est alors comptée dans ``skipped``.
"""
import math

from HeatTransfer import BuriedPipe
from HeatTransfer.BuriedPipe import BuriedPipeError, _positive, _temperature, parse_layers
from ThermodynamicCycles.results_frame import build_df, clear_results, vider_si_refus

TARGETS = ('perte', 'couche_protegee', 'temperature_surface')


class Object:
    INTERFACE = {
        'titre': "Épaisseur d'isolant d'une conduite enterrée", 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'T_fluid', 'l': 'Température du fluide', 'u': '°C', 'defaut': None},
            {'k': 'D', 'l': 'Diamètre de la surface à la température du fluide', 'u': 'm', 'defaut': None},
            {'k': 'layers', 'l': 'Couches vers le sol : épaisseur_mm|k ; ...', 'u': '', 'defaut': ''},
            {'k': 'layer', 'l': 'Numéro de la couche à dimensionner', 'u': '', 'defaut': 1},
            {'k': 'protected_layer', 'l': 'Numéro de la couche à protéger (cible « couche_protegee »)', 'u': '',
             'defaut': 2},
            {'k': 'depth', 'l': "Profondeur de l'axe", 'u': 'm', 'defaut': None},
            {'k': 'k_soil', 'l': 'Conductivité du sol', 'u': 'W/(m.K)', 'defaut': None},
            {'k': 'T_soil', 'l': 'Température du sol non perturbé', 'u': '°C', 'defaut': None},
            {'k': 'h_surface', 'l': "Coefficient d'échange en surface du sol (vide : négligé)", 'u': 'W/(m2.K)',
             'defaut': None},
            {'k': 'q_max', 'l': 'Perte linéique visée (cible « perte »)', 'u': 'W/m', 'defaut': None},
            {'k': 'T_max', 'l': 'Température visée (cibles de température)', 'u': '°C', 'defaut': None},
            {'k': 'step', 'l': "Pas d'épaisseur", 'u': 'm', 'defaut': 0.005},
            {'k': 'thickness_max', 'l': 'Épaisseur maximale essayée', 'u': 'm', 'defaut': 0.3}],
        'choix': [{'k': 'target', 'l': 'Cible', 'options': ['perte', 'couche_protegee', 'temperature_surface'],
                   'defaut': 'perte'}],
        'resultats': [
            {'k': 'thickness', 'l': 'Épaisseur retenue', 'u': 'm'},
            {'k': 'q', 'l': 'Perte linéique', 'u': 'W/m'},
            {'k': 'q_bare', 'l': 'Perte linéique sans cette couche', 'u': 'W/m'},
            {'k': 'T_layer', 'l': 'Température de la face extérieure de la couche', 'u': '°C'},
            {'k': 'T_protected', 'l': 'Température la plus chaude de la couche à protéger', 'u': '°C'},
            {'k': 'T_surface', 'l': 'Température de la surface extérieure', 'u': '°C'},
            {'k': 'D_out', 'l': 'Diamètre extérieur de la conduite calorifugée', 'u': 'm'},
            {'k': 'skipped', 'l': 'Épaisseurs écartées (k hors de sa table)', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.T_fluid = self.D = self.depth = self.k_soil = self.T_soil = self.h_surface = None
        self.layers, self.layer, self.protected_layer, self.target = '', 1, 2, 'perte'
        self.q_max = self.T_max = None
        self.step, self.thickness_max = 0.005, 0.3
        clear_results(self)
        self.df = []

    def _pipe(self, layers, thickness):
        pipe = BuriedPipe.Object()
        for k in ('T_fluid', 'D', 'depth', 'k_soil', 'T_soil', 'h_surface'):
            setattr(pipe, k, getattr(self, k))
        i = int(self.layer) - 1
        pipe.layers = layers[:i] + [(thickness, layers[i][1])] + layers[i + 1:]
        pipe.calculate()
        return pipe

    def _met(self, pipe):
        if self.target == 'perte':
            return abs(pipe.q) <= self.q_max
        T = pipe.T_faces[int(self.protected_layer) - 1] if self.target == 'couche_protegee' else pipe.T_surface
        return T <= self.T_max

    @vider_si_refus
    def calculate(self):
        clear_results(self)
        _temperature(T_fluid=self.T_fluid, T_soil=self.T_soil)
        _positive(D=self.D, depth=self.depth, k_soil=self.k_soil, step=self.step, thickness_max=self.thickness_max)
        layers = parse_layers(self.layers)
        if self.target not in TARGETS:
            raise BuriedPipeError('target : %s' % ', '.join(TARGETS))
        if self.layer is None or self.layer not in range(1, len(layers) + 1):
            raise BuriedPipeError('layer : numéro de 1 à %d exigé (reçu %r)' % (len(layers), self.layer))
        k = layers[int(self.layer) - 1][1]
        if k is None or k == 'air':
            raise BuriedPipeError('la couche à dimensionner doit avoir une conductivité')
        if self.target == 'perte':
            _positive(q_max=self.q_max)
        else:
            _temperature(T_max=self.T_max)
            if self.T_fluid <= self.T_soil:
                raise BuriedPipeError('cible de température : conduite plus chaude que le sol exigée')
        protected = self.protected_layer in range(1, len(layers) + 1)
        if self.target == 'couche_protegee' and not (protected and self.protected_layer > self.layer):
            raise BuriedPipeError('protected_layer : numéro de couche, plus à l\'extérieur que layer, exigé (reçu %r)'
                                  % (self.protected_layer,))
        fixed = sum(e for i, (e, _) in enumerate(layers) if i != int(self.layer) - 1)
        room = self.depth - self.D / 2 - fixed              # la conduite doit rester enterrée
        if room <= 0:
            raise BuriedPipeError("depth = %.3f m : profondeur de l'axe <= rayon extérieur" % self.depth)
        n_max = math.floor(min(self.thickness_max / self.step, 1e4) * (1 + 1e-12))
        if n_max >= 1e4 or n_max < 1:
            raise BuriedPipeError('step = %g m : de 1 à 10 000 pas exigés jusqu\'à thickness_max' % self.step)
        skipped, last, bare, pipe = 0, None, None, None
        for t in (n * self.step for n in range(n_max + 1) if n * self.step < room):
            try:
                pipe = self._pipe(layers, t)
            except BuriedPipeError as e:
                if 'hors de la table' not in str(e):
                    raise
                skipped, last = skipped + 1, e
                continue
            if t == 0:
                bare = pipe.q
            if self._met(pipe):
                break
            pipe = None
        if pipe is None:
            raise BuriedPipeError('cible non tenue avec une épaisseur de %.3f m au plus%s'
                                  % (min(self.thickness_max, room), ' ; %s' % last if last else ''))
        self.thickness, self.q, self.q_bare, self.skipped = t, pipe.q, bare, skipped
        self.T_layer, self.T_surface = pipe.T_faces[int(self.layer)], pipe.T_surface
        self.T_protected = pipe.T_faces[int(self.protected_layer) - 1] if protected else None
        self.D_out = self.D + 2 * (fixed + t)
        self.df = build_df(self, {'Épaisseur retenue (mm)': 1000 * t, 'Perte linéique (W/m)': self.q,
                                  'Perte sans cette couche (W/m)': bare,
                                  'Face extérieure de la couche (°C)': self.T_layer,
                                  'Surface extérieure (°C)': self.T_surface, 'Diamètre extérieur (m)': self.D_out,
                                  'Épaisseurs écartées': skipped})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('ashrae_hvac_systems_equipment_2024', chapter=12, page='12.20 à 12.22', note='Examples 6 et 7')]
