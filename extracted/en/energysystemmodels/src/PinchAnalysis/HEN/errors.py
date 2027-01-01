"""Exceptions du sous-paquet `PinchAnalysis.HEN` (méthodes Yang 2025 et implantation).

Portées depuis `hen_minlp.errors` (dépôt `Formation---Solveur-MINLP`) : seules les
deux classes utilisées par les modules portés sont reprises.
"""

from __future__ import annotations


class HenMinlpError(Exception):
    """Racine des exceptions des méthodes HEN avancées."""


class MissingOptionalDependencyError(HenMinlpError, ImportError):
    """Une dépendance optionnelle est requise mais absente.

    Ex. : pymoo pour l'algorithme génétique de Yang et al. (2025) ->
    ``pip install pymoo`` (dépendance de ``energysystemmodels`` depuis le 12/12/2026 :
    l'erreur ne se voit plus que dans un environnement installé sans ses dépendances).
    """
