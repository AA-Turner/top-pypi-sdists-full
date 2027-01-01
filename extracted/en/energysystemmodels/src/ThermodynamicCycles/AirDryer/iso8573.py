"""Classes de point de rosée sous pression de l'ISO 8573-1:2010 (eau, air comprimé).

La norme n'est pas détenue : la table est lue dans sa reproduction par Atlas Copco,
*Compressed Air Manual*, 8e éd. 2015, fig. 3:10 p. 73 (« Table is taken from ISO 8573-1
(2010) »). Classe 0 : spécifiée par l'utilisateur, plus sévère que la classe 1 ; elle
n'a pas de seuil chiffré et n'est donc jamais rendue par `classe_point_de_rosee`.
"""
from ThermodynamicCycles.References import cite

#: Point de rosée sous pression maximal de chaque classe (°C), ISO 8573-1:2010.
PDP_MAX_PAR_CLASSE = {1: -70.0, 2: -40.0, 3: -20.0, 4: 3.0, 5: 7.0, 6: 10.0}

CITATION = cite('atlas_copco_2015', section='3.2.2', page='73',
                note='fig. 3:10, table reproduite de l ISO 8573-1:2010 (norme non detenue)')


def classe_point_de_rosee(pdp_C):
    """Plus petite classe ISO 8573-1 dont le seuil couvre ``pdp_C`` (°C) ; None au-delà de +10 °C."""
    for classe in sorted(PDP_MAX_PAR_CLASSE):
        if pdp_C <= PDP_MAX_PAR_CLASSE[classe] + 1e-9:
            return classe
    return None


__all__ = ['PDP_MAX_PAR_CLASSE', 'classe_point_de_rosee', 'CITATION']
