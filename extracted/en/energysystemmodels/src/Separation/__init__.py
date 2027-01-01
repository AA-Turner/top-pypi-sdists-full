# -*- coding: utf-8 -*-
"""Operations unitaires de SEPARATION multi-constituants.

Ce paquet accueille les operations que les simulateurs de procedes exposent et
que le depot n'avait pas : cascades a contre-courant (absorption, stripping,
extraction), separateurs, decanteurs. Les colonnes rigoureuses etage par etage
restent dans `Distillation/` ; ce qui vit ici sont les modeles de GROUPE, qui
relient les courants entrants aux courants sortants sans profil interne.

Source primaire du paquet : J. D. Seader, E. J. Henley, D. K. Roper,
*Separation Process Principles*, 3e ed., Wiley 2011 (cle `seader_2011` du
registre de references). Chaque modele porte sa citation dans `CITATION`.

Etat de couverture, module par module : `docs/COUVERTURE_PROSIMPLUS.md`.
"""

from .ComponentSeparator import (
    ComponentSeparator,
    purete,
    recuperation,
    split_fractions_mesurees,
    split_ratio,
)
from .EvaporativeCrystallizer import (
    CrystallizerSpecificationError,
    EvaporativeCrystallizer,
    ResultatCristallisoir,
)
from .ExtractionCascade import (
    ARRANGEMENTS,
    ExtractionCascade,
    UnsupportedArrangementError,
    facteur_extraction,
    fraction_non_extraite,
)
from .KremserCascade import (
    CascadeSpecificationError,
    KremserCascade,
    ResultatCascade,
    fraction_non_transferee,
)

from . import ThreePhaseFlash
from .ThreePhaseFlash import MissingBinaryParametersError

__all__ = [
    'ARRANGEMENTS',
    'ComponentSeparator',
    'CrystallizerSpecificationError',
    'EvaporativeCrystallizer',
    'ResultatCristallisoir',
    'CascadeSpecificationError',
    'ExtractionCascade',
    'KremserCascade',
    'MissingBinaryParametersError',
    'ThreePhaseFlash',
    'ResultatCascade',
    'UnsupportedArrangementError',
    'facteur_extraction',
    'fraction_non_extraite',
    'fraction_non_transferee',
    'purete',
    'recuperation',
    'split_fractions_mesurees',
    'split_ratio',
]
