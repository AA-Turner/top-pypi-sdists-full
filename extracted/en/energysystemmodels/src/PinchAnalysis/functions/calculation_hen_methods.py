"""Choix de la méthode de synthèse du réseau d'échangeurs : `Object.hen_design(method=...)`.

Point d'entrée UNIQUE qui laisse l'utilisateur choisir sa méthode. Il ne remplace rien :
chaque méthode historique reste appelable directement, avec le même résultat qu'avant.

* ``"graphical"`` — méthode graphique, réseau MER (Kemp 2007) -> ``self.df_exchangers`` ;
* ``"transshipment"`` — transbordement LP + MILP (Papoulias & Grossmann 1983)
  -> ``self.hen_transshipment`` ;
* ``"stagewise"`` — superstructure étagée, SLSQP (Yee & Grossmann 1990) -> ``self.optimal_hen`` ;
* ``"yang2025"`` — GA + IPOPT, superstructure étendue (Yang et al. 2025) -> ``self.hen_yang2025`` ;
* ``"layout"`` — méthode de l'article : Yang 2025 + coût d'implantation (distance de
  Manhattan, tuyauterie, pompage, déperditions) -> ``self.hen_layout``.

Pour ``"yang2025"`` et ``"layout"``, les données de coût viennent du même
`HenCostModel` que ``"stagewise"`` (utilités, coûts, ΔTmin), ou d'arguments explicites.
Yang et al. calculent ``U = 1/(1/h_chaud + 1/h_froid)`` depuis des coefficients de film :
à partir d'un `HenCostModel`, on pose ``h_procédé = 2·u_process`` (ce qui redonne
exactement ``U = u_process`` entre deux courants) et on en déduit le ``h`` de chaque
utilité pour redonner ``U = u_utility`` côté utilité. Un tableau de courants portant une
colonne ``h`` est utilisé tel quel. Les utilités tirées d'un `HenCostModel` s'appellent ``"HU"`` et
``"CU"`` (noms à employer dans ``positions`` pour la méthode ``"layout"``).
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

METHODS = ("graphical", "transshipment", "stagewise", "yang2025", "layout")


def _h_from_model(model: Any) -> tuple[float, float]:
    """(h procédé, h utilité) qui redonnent u_process et u_utility du modèle."""
    h_p = 2.0 * float(model.u_process)
    inv = 1.0 / float(model.u_utility) - 1.0 / h_p
    if inv <= 0:
        raise ValueError(
            "u_utility >= 2*u_process : aucun coefficient de film d'utilité ne redonne ce U "
            "avec h_procede = 2*u_process. Fournir une colonne 'h' et les utilités explicitement."
        )
    return h_p, 1.0 / inv


def hen_case_from_object(
    self: Any,
    model: Any = None,
    *,
    hot_utilities: Sequence[Mapping[str, Any]] | None = None,
    cold_utilities: Sequence[Mapping[str, Any]] | None = None,
    h: float | None = None,
    dt_min: float | None = None,
    area_coef: float | None = None,
    area_exp: float | None = None,
    annual: float | None = None,
    fixed_cost: float | None = None,
) -> Any:
    """Construit le cas `PinchAnalysis.HEN.HenCase` d'une étude de pincement.

    Les arguments explicites l'emportent sur ``model`` (`HenCostModel`).
    """
    from ..HEN import case_from_dataframe

    df = self.stream_list.copy()
    if "name" not in df.columns and "id" in df.columns:
        df["name"] = df["id"].astype(str)
    if model is not None:
        h_p, h_u = _h_from_model(model)
        if h is None and "h" not in df.columns:
            h = h_p
        u_h = h_u
        if hot_utilities is None:
            hu = model.hot_utility
            hot_utilities = [{"name": "HU", "t_in": hu.t_in, "t_out": hu.t_out_effective, "cost": hu.cost, "h": u_h}]
        if cold_utilities is None:
            cu = model.cold_utility
            cold_utilities = [{"name": "CU", "t_in": cu.t_in, "t_out": cu.t_out_effective, "cost": cu.cost, "h": u_h}]
        dt_min = model.dTmin if dt_min is None else dt_min
        area_coef = model.ca if area_coef is None else area_coef
        area_exp = model.beta if area_exp is None else area_exp
        annual = model.kf if annual is None else annual
        fixed_cost = model.cf if fixed_cost is None else fixed_cost
    manquants = [
        n
        for n, v in (
            ("hot_utilities", hot_utilities),
            ("cold_utilities", cold_utilities),
            ("dt_min", dt_min),
            ("area_coef", area_coef),
            ("annual", annual),
        )
        if v is None
    ]
    if manquants:
        raise ValueError(
            "Données de coût manquantes (" + ", ".join(manquants) + ") : passer model=HenCostModel(...) "
            "ou ces arguments explicitement."
        )
    return case_from_dataframe(
        df,
        hot_utilities=hot_utilities,
        cold_utilities=cold_utilities,
        dt_min=dt_min,
        area_coef=area_coef,
        annual=annual,
        area_exp=1.0 if area_exp is None else area_exp,
        fixed_cost=0.0 if fixed_cost is None else fixed_cost,
        h=h,
        name="PinchAnalysis.Object",
    )


_CASE_KEYS = ("hot_utilities", "cold_utilities", "h", "dt_min", "area_coef", "area_exp", "annual", "fixed_cost")
_LAYOUT_KEYS = ("pipe_cost_per_m", "heat_loss", "elec_price", "u_loss", "dn_exponent")


def hen_design(self: Any, method: str = "graphical", model: Any = None, **kwargs: Any) -> Any:
    """Synthétise le réseau d'échangeurs avec la méthode choisie.

    Parameters
    ----------
    method
        ``"graphical"`` (défaut, Kemp 2007), ``"transshipment"`` (Papoulias &
        Grossmann 1983), ``"stagewise"`` (Yee & Grossmann 1990),
        ``"yang2025"`` (Yang et al. 2025) ou ``"layout"`` (méthode de l'article).
    model
        `HenCostModel` (obligatoire pour ``"stagewise"`` ; pour ``"yang2025"`` et
        ``"layout"``, il peut être remplacé par les arguments de `hen_case_from_object`).
    **kwargs
        Transmis à la méthode : ``plot``/``U`` (graphique) ; ``n_stages``, ``max_iter``…
        (stagewise) ; ``n_stages``, ``pop_size``, ``max_gen``, ``seed``, ``topology``…
        (`PinchAnalysis.HEN.solve_yang2025`). Pour ``"layout"`` : ``positions``
        ``{nom_du_courant: (x, y, z)}`` en mètres (obligatoire, utilités comprises), ou
        ``layout=PlantLayout(...)``, et les coûts ``pipe_cost_per_m``, ``u_loss``…

    Returns
    -------
    Le résultat propre à la méthode : DataFrame (graphique), `OptimalHENResult`
    (stagewise), `PinchAnalysis.HEN.HenResult` (yang2025, layout).
    """
    if method not in METHODS:
        raise ValueError(f"Méthode inconnue {method!r} : choisir parmi {', '.join(METHODS)}")
    if method == "graphical":
        return self.graphical_hen_design(**kwargs)
    if method == "stagewise":
        if model is None:
            raise ValueError("La méthode 'stagewise' exige model=HenCostModel(...)")
        return self.optimal_hen_design(model, **kwargs)

    from .. import HEN

    if method == "transshipment":
        hu = kwargs.pop("hot_utilities", None)
        cu = kwargs.pop("cold_utilities", None)
        if model is not None:
            if hu is None:
                u = model.hot_utility
                hu = [{"name": "HU", "t_in": u.t_in, "t_out": u.t_out_effective, "cost": u.cost}]
            if cu is None:
                u = model.cold_utility
                cu = [{"name": "CU", "t_in": u.t_in, "t_out": u.t_out_effective, "cost": u.cost}]
            kwargs.setdefault("dt_min", model.dTmin)
        if hu is None or cu is None:
            raise ValueError("La méthode 'transshipment' exige les utilités (model=... ou hot_utilities/cold_utilities)")
        res = HEN.transshipment_from_object(self, hot_utilities=hu, cold_utilities=cu, **kwargs)
        self.hen_transshipment = res
        return res

    case_kw = {k: kwargs.pop(k) for k in _CASE_KEYS if k in kwargs}
    case = hen_case_from_object(self, model, **case_kw)
    if method == "yang2025":
        if "layout" in kwargs or "positions" in kwargs:
            raise ValueError("Implantation fournie : utiliser method='layout'")
        res = HEN.solve_yang2025(case, **kwargs)
        self.hen_yang2025 = res
        return res

    layout = kwargs.pop("layout", None)
    positions = kwargs.pop("positions", None)
    layout_kw = {k: kwargs.pop(k) for k in _LAYOUT_KEYS if k in kwargs}
    if layout is None:
        if positions is None:
            raise ValueError(
                "La méthode 'layout' exige positions={courant: (x, y, z)} [m] ou layout=PlantLayout(...)"
            )
        layout = HEN.build_layout(case, positions, **layout_kw)
    elif layout_kw:
        raise ValueError("Paramètres de coût d'implantation ignorés quand layout=... est fourni")
    res = HEN.solve_layout_aware(case, layout, **kwargs)
    self.hen_layout = res
    return res


def plot_hen(self: Any, result: Any = None, **kwargs: Any) -> Any:
    """Schéma du réseau d'échangeurs rendu par N'IMPORTE QUELLE méthode de `hen_design`
    (ajout du 12/12/2026) ; rend une ``matplotlib.figure.Figure``.

    * ``None`` ou ``DataFrame`` (méthode graphique, ``self.df_exchangers`` par défaut) et
      `OptimalHENResult` (superstructure de Yee & Grossmann) : schéma en grille
      (`HEN.plot_dataframe_network`), étages en colonnes, utilités en bout de courant ;
    * `HEN.HenResult` (Yang 2025, implantation, séquentiel) : même schéma (`HEN.plot_network`),
      courants de cette étude ;
    * `HEN.TransshipmentResult` : appariements par sous-réseau (`HEN.plot_matches`).

    ``kwargs`` : ``title``, ``show_area``, ``figsize``, ``min_duty_kW`` (selon le tracé).
    """
    from .. import HEN

    if result is None:
        result = getattr(self, "df_exchangers", None)
        if result is None:
            raise ValueError("plot_hen : aucun réseau ; appeler hen_design(...) ou passer result=")
    if isinstance(result, HEN.TransshipmentResult):
        return HEN.plot_matches(result, **kwargs)
    if isinstance(result, HEN.HenResult):
        case = HEN.plot._stream_case(self.stream_list, list(result.exchangers), "étude de pincement")
        return HEN.plot_network(result, case, **kwargs)
    if hasattr(result, "df_exchangers") and hasattr(result, "df_utilities"):  # OptimalHENResult
        kwargs.setdefault("title", f"Superstructure étagée (Yee & Grossmann 1990) — TAC {result.tac:,.0f} /an"
                          .replace(",", " "))
        return HEN.plot_dataframe_network(result.df_exchangers, self.stream_list, result.df_utilities, **kwargs)
    if hasattr(result, "columns"):  # DataFrame de la méthode graphique
        kwargs.setdefault("title", "Méthode graphique (réseau à utilité minimale)")
        return HEN.plot_dataframe_network(result, self.stream_list, None, **kwargs)
    raise TypeError(f"plot_hen : résultat non reconnu ({type(result).__name__})")


__all__ = ["METHODS", "hen_case_from_object", "hen_design", "plot_hen"]
