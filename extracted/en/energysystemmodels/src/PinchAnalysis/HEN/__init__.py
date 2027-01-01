"""Méthodes avancées de synthèse de réseaux d'échangeurs (HEN).

S'AJOUTENT aux méthodes historiques de `PinchAnalysis` (méthode graphique de Kemp
2007 et superstructure de Yee & Grossmann 1990), qui restent inchangées :

* `transshipment` — Papoulias & Grossmann (1983) : LP utilités minimales + MILP
  nombre minimal d'unités (scipy/HiGHS) ;
* `network_tac` — chiffrage d'un réseau publié de topologie quelconque (Toffolo 2009) ;
* `solve_yang2025` — Yang et al. (2025), Chem. Eng. Sci. 301:120732 (GA + IPOPT) ;
* `solve_layout_aware` — méthode de l'article (Yang 2025 + coût d'implantation par
  distance de Manhattan : tuyauterie, pompage, déperditions).

Exemple ::

    from PinchAnalysis import HEN
    cas = HEN.load_case("yang2025_ex1")
    ref = HEN.solve_yang2025(cas, n_stages=8, pop_size=20, max_gen=200, seed=7)
    art = HEN.solve_layout_aware(cas, HEN.synthetic_layout(cas, scale=1.0), n_stages=8)
    print(ref.tac, art.tac, art.layout_annual, art.tac_with_layout)

Dépendances : gekko (IPOPT local), scipy >= 1.9 (HiGHS) et pymoo >= 0.6, toutes
requises par ``energysystemmodels`` : ``pip install energysystemmodels`` suffit.
"""

from .api import *  # noqa: F401,F403
from .api import __all__  # noqa: F401
from .plot import (  # noqa: F401
    network_figure_data,
    network_from_dataframe,
    plot_dataframe_network,
    plot_matches,
    plot_network,
)
from .transshipment import (  # noqa: F401
    TransshipmentResult,
    cold_utility,
    hot_utility,
    process_stream,
    transshipment,
    transshipment_cost_milp,
    transshipment_from_object,
)
from .network_eval import (  # noqa: F401
    NETWORK_CASES,
    NetworkCheckError,
    NetworkCost,
    exchangers_from_records,
    network_tac,
    published_network,
)
from .errors import HenMinlpError, MissingOptionalDependencyError  # noqa: F401
from .sequential import solve_sequential
from .indicators import EnergyIndicators, energy_indicators  # noqa: F401
from .line_prices import (  # noqa: F401
    LINE_LAYING_MODES, LinePriceTable, UnsourcedLinePriceError, line_price_table,
    peters_1991_installed_pipe_usd_per_m,
)
from .routing import (  # noqa: F401
    Building,
    DetourFactor,
    DistanceMatrix,
    ImposedPaths,
    Obstacles,
    RackGraph,
    UtilityHeader,
)
