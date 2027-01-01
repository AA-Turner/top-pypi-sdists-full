# -*- coding: utf-8 -*-
"""Equation d'etat CoolProp (PR / SRK / HEOS) au format attendu par le flash.

``FlashTank.MulticomponentFlash`` accepte une ``eos`` exposant
``K_values(T, P, x, y)`` ; cet adaptateur la fournit a partir de CoolProp
(``AbstractState``), sans recoder d'equation d'etat (regle du depot). Il
ajoute deux services que le flash utilise SEULEMENT s'ils existent (l'EOS
Peng-Robinson historique de ``Distillation`` n'en a pas : son comportement
est inchange) :

* ``initial_K(T, P)`` : amorce K_i = (Pc_i/P) exp(5,42 (1 - Tc_i/T)),
  Michelsen 1982 (I), eq. 28 p. 9 -- sans elle, une alimentation dont la
  cubique n'a qu'une racine donne K = 1 et le flash tombe sur la solution
  triviale ;
* ``stability(T, P, z)`` : test de stabilite de Michelsen
  (:mod:`FlashTank.stability`), pour refuser un flash sur une phase stable.

K_i = phi_i^L(x) / phi_i^V(y) (Seader 2011, eq. 2-26 p. 46), phi a la racine
liquide pour x et vapeur pour y (``specify_phase`` de CoolProp).

VALIDATION (test/ThermodynamicCycles/FlashTank/test_flash_coolprop.py, 2026-12-01)
---------------------------------------------------------------------------------
* le flash de ``MulticomponentFlash`` + cet adaptateur retombe sur le flash
  PT de CoolProp lui-meme (meme EOS) : taux de vaporisation et compositions
  a 1e-6 (CH4/C3H8, PR, 250 K, 30 bar) ;
* sous la rosee (3 bar) : le garde-fou de stabilite refuse le flash et nomme
  la phase VAPEUR, la ou CoolProp 8.0 PR etiquette la phase « liquid » ;
* Michelsen 1982 (`michelsen_1982_stabilite`, `michelsen_1982_partage`) :
  methode (amorces eq. 28, substitution successive de la partie II) ; ses
  exemples SRK (H2S, C4-C6) ne sont pas rejoues.
"""
from __future__ import annotations

import math

from ThermodynamicCycles.FlashTank.stability import _Melange, stability_test
from ThermodynamicCycles.References import cite

CITATION_AMORCE = cite('michelsen_1982_stabilite', page='9', note='eq. 28')


class CoolPropEOS:
    """``CoolPropEOS(['Methane', 'n-Propane'], backend='PR', kij=None)``.

    Les listes x, y passees a ``K_values`` suivent l'ordre de ``species``
    (celui des cles de la composition du port d'entree du flash)."""

    def __init__(self, species, backend='PR', kij=None):
        self.species = list(species)
        self.backend = backend
        self.kij = kij
        self._m = _Melange(self.species, backend, kij)

    def K_values(self, T, P, x, y):
        ln_l = self._m.ln_phi_phase(P, T, x, 'liquid')
        ln_v = self._m.ln_phi_phase(P, T, y, 'vapor')
        return [math.exp(a - b) for a, b in zip(ln_l, ln_v)]

    def initial_K(self, T, P):
        return [pc / P * math.exp(5.42 * (1.0 - tc / T))
                for tc, pc in zip(self._m.Tc, self._m.Pc)]

    def stability(self, T, P, z):
        return stability_test(P, T, dict(zip(self.species, z)),
                              backend=self.backend, kij=self.kij)
