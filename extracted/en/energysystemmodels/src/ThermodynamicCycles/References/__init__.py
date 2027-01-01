"""Tracabilite bibliographique des valeurs de la bibliotheque.

Regle du depot : toute correlation ou coefficient repris d'un ouvrage porte sa
source dans le code — en docstring du modele, en attribut `citation` de l'objet,
et dans la ligne correspondante du `df` pandas.

    from ThermodynamicCycles.References import cite
    citation = cite('ashrae_fundamentals_2021', chapter=21, section='3.1 Friction Losses', page=609)
"""

from .registry import (
    Citation,
    Source,
    UnknownSourceError,
    cite,
    get_source,
    list_sources,
)

__all__ = [
    'Citation',
    'Source',
    'UnknownSourceError',
    'cite',
    'get_source',
    'list_sources',
]
