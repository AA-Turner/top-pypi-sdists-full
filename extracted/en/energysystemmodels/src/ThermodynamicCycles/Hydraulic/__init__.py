"""Module Hydraulique - Modèles de pertes de charge et vannes.

Modèles disponibles :
- StraightPipe : Tuyau droit (Darcy-Weisbach)
- CurvedBend : Coude arrondi
- Coil : Serpentin lisse R0/D0 >= 3 (Idel'chik 6.2, lambda_el) [2026-09]
- EdgedBend : Coude vif
- DivergingTee : Té divergent (1 entrée → 2 sorties)
- ConvergingTee : Té convergent (2 entrées → 1 sortie)
- SuddenContraction : Rétrécissement brusque
- SuddenExpansion : Élargissement brusque
- TA_Valve : Vanne d'équilibrage IMI TA (120+ références)
- HooperMethod2K : Singularité avec méthode 2K (Hooper, 1981)
- DarbyMethod3K : Singularité avec méthode 3K (Darby, 1999)
- Orifice : Orifice mince/épais
- GeneralValve : Vanne générique avec Kv
- CheckValve : Clapet anti-retour (3 types)
- GlobeValve : Vanne d'arrêt/régulation (droite ou coudée)
- GateValve : Vanne d'isolement (standard ou passage intégral)
- BallValve : Vanne à boule (standard ou passage intégral)
- ButterflyValve : Vanne papillon (centée ou excentrée)
- GradualExpansion : Diffuseur conique (Idel'chik 5.1/5.2, Hooper 1988) [2026-09]
- GradualContraction : Confuseur conique (Idel'chik 5.23, Hooper 1988) [2026-09]
- network : Solveur de réseau maillé noeuds/branches (Newton nodal) [2026-09]
- DpRegulator : Régulateur de pression différentielle STAP/STAM (consigne) [2026-09]
"""

from . import StraightPipe
from . import CurvedBend
from . import Coil
from . import EdgedBend
from . import DivergingTee
from . import ConvergingTee
from . import SuddenContraction
from . import SuddenExpansion
from . import TA_Valve
from . import HooperMethod2K
from . import DarbyMethod3K
from . import Orifice
from . import GeneralValve
from . import CheckValve
from . import GlobeValve
from . import GateValve
from . import BallValve
from . import ButterflyValve
from . import HandbookCorrections
from . import ScreenGrid
from . import EntranceShaft
from . import MovableFlap
from . import ErgunPackedBed
from . import FreeDischarge
from . import RectangularButterflyValve
from . import ThickGridPlate
from . import GradualExpansion
from . import GradualContraction
from . import network
from . import DpRegulator

__all__ = [
    'StraightPipe',
    'CurvedBend',
    'Coil',
    'EdgedBend',
    'DivergingTee',
    'ConvergingTee',
    'SuddenContraction',
    'SuddenExpansion',
    'TA_Valve',
    'HooperMethod2K',
    'DarbyMethod3K',
    'Orifice',
    'GeneralValve',
    'CheckValve',
    'GlobeValve',
    'GateValve',
    'BallValve',
    'ButterflyValve',
    'HandbookCorrections',
    'ScreenGrid',
    'EntranceShaft',
    'MovableFlap',
    'ErgunPackedBed',
    'FreeDischarge',
    'RectangularButterflyValve',
    'ThickGridPlate',
    'GradualExpansion',
    'GradualContraction',
    'network',
    'DpRegulator',
]
