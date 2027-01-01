# -*- coding: utf-8 -*-
"""Schéma en grille d'un réseau d'échangeurs (ajout du 12/12/2026), même type que la
figure 4 de l'article : courants chauds en haut (gauche → droite), courants froids en bas
(droite → gauche), étages de la superstructure en colonnes, échangeurs reliés par un
trait vertical avec leur charge, branches parallèles avec leur débit thermique,
chauffeurs et refroidisseurs avec leur charge, bilan des utilités sous le schéma.

Valable pour TOUTES les méthodes de `PinchAnalysis.HEN` (Yang 2025, séquentiel,
implantation, réseaux publiés) : il ne lit qu'une liste d'`Exchanger` et les courants du
cas. Depuis le 12/12/2026, `plot_dataframe_network` donne le même schéma pour la méthode
graphique et la superstructure de Yee & Grossmann (``df_exchangers``), et `plot_matches`
trace les appariements du transbordement ; point d'entrée unique :
``PinchAnalysis.Object.plot_hen(résultat)``. `draw_hen_from_df` reste inchangé.

Cœur headless (invariant n°5) : `matplotlib.figure.Figure`, jamais `pyplot` ; la figure
est RENDUE, à enregistrer par ``fig.savefig(...)``.
"""

from __future__ import annotations

from typing import Any

HOT = "#e05a1f"
COLD = "#257de0"
INK = "#10131a"
MUTE = "#5a606b"


def _fmt(x: float, nd: int = 0) -> str:
    s = f"{x:,.{nd}f}".replace(",", " ").replace(".", ",")
    return s


def _branch_mcp(q: float, t1: float, t2: float) -> float | None:
    dt = abs(t1 - t2)
    return q / dt if dt > 1e-6 else None


def plot_network(
    result: Any,
    case: Any = None,
    *,
    title: str | None = None,
    min_duty_kW: float = 0.5,
    show_area: bool = False,
    figsize: tuple[float, float] | None = None,
) -> Any:
    """Trace un réseau résolu (``HenResult``, ``InnerResult`` ou liste d'``Exchanger``).

    Parameters
    ----------
    result
        Résultat d'un solveur de `PinchAnalysis.HEN` (attribut ``exchangers``) ou liste
        d'``Exchanger``.
    case
        `HenCase` (courants : T et débit thermique). Facultatif si ``result.case_name``
        est un cas livré (`load_case`).
    title
        Titre ; défaut : méthode et TAC du résultat.
    min_duty_kW
        Échangeurs ignorés sous ce seuil (même seuil que le chiffrage d'implantation).
    show_area
        Ajoute l'aire [m²] sous la charge de chaque échangeur.

    Returns
    -------
    matplotlib.figure.Figure
    """
    from matplotlib.figure import Figure

    exs = list(getattr(result, "exchangers", result))
    if case is None:
        from .api import load_case

        name = getattr(result, "case_name", "")
        if not name:
            raise ValueError("plot_network : passer case= (le résultat ne nomme pas son cas)")
        case = _case_by_name(name)
    exs = [e for e in exs if e.q_kW > min_duty_kW]
    hot = list(case.hot)
    cold = list(case.cold)
    hu = {u.name for u in case.hot_utilities}
    cu = {u.name for u in case.cold_utilities}

    def stream_of(e: Any) -> tuple[str | None, str | None]:
        """(courant chaud procédé, courant froid procédé) de l'échangeur."""
        h = e.hot if e.hot not in hu and e.hot not in cu else None
        c = e.cold if e.cold not in hu and e.cold not in cu else None
        if e.kind == "cooler" and h is None:  # convention inverse (CW, H)
            h = e.cold if e.cold not in cu else None
            c = None
        if e.kind == "heater" and c is None:
            c = e.hot if e.hot not in hu else None
            h = None
        return h, c

    def util_of(e: Any) -> str:
        for n in (e.hot, e.cold):
            if n in hu or n in cu:
                return n
        return "?"

    stages = sorted({e.stage for e in exs if isinstance(e.stage, int)})
    ns = max(stages) if stages else 1
    # Colonnes : étage k occupe [k, k+1[ ; dans un étage, un créneau par échangeur procédé.
    proc = [e for e in exs if e.kind == "process"]
    slots: dict[int, list[Any]] = {}
    for e in sorted(proc, key=lambda e: (e.stage, e.hot, e.cold)):
        slots.setdefault(int(e.stage), []).append(e)
    xpos: dict[int, float] = {}
    for k, lst in slots.items():
        for n, e in enumerate(lst):
            xpos[id(e)] = k + (n + 1) / (len(lst) + 1)
    # Utilités intermédiaires : dans la colonne de leur étage, à droite des échangeurs.
    for e in exs:
        if e.kind != "process" and isinstance(e.stage, int):
            xpos[id(e)] = e.stage + 0.92
    x0, x1 = 0.55, ns + 1.45  # extrémités des lignes
    for e in exs:
        if e.kind == "heater" and not isinstance(e.stage, int):
            xpos[id(e)] = x0 + 0.2  # extrémité chaude d'un froid : à gauche
        if e.kind == "cooler" and not isinstance(e.stage, int):
            xpos[id(e)] = x1 - 0.2  # extrémité froide d'un chaud : à droite

    rows = len(hot) + len(cold)
    yh = {s.name: rows - n for n, s in enumerate(hot)}
    yc = {s.name: len(cold) - n - 0.6 for n, s in enumerate(cold)}
    fig = Figure(figsize=figsize or (3.0 + 1.6 * (ns + 1), 1.2 + 0.8 * rows + 1.0))
    ax = fig.add_subplot(111)
    ax.set_axis_off()

    def mcp_label(v: float) -> str:
        return f"{_fmt(v, 1 if v < 10 else 0)} kW/K"

    # Lignes des courants
    for s in hot:
        y = yh[s.name]
        ax.annotate("", xy=(x1, y), xytext=(x0, y),
                    arrowprops=dict(arrowstyle="-|>", color=HOT, lw=2))
        ax.text(x0 - 0.05, y, f"{s.name}  {_fmt(s.t_in, 0)} °C", ha="right", va="center", color=INK, fontsize=9)
        ax.text(x1 + 0.05, y + 0.12, f"{_fmt(s.t_out, 0)} °C", ha="left", va="bottom", color=INK, fontsize=9)
        ax.text(x1 + 0.05, y - 0.12, mcp_label(s.mcp), ha="left", va="top", color=MUTE, fontsize=8)
    for s in cold:
        y = yc[s.name]
        ax.annotate("", xy=(x0, y), xytext=(x1, y),
                    arrowprops=dict(arrowstyle="-|>", color=COLD, lw=2))
        ax.text(x0 - 0.05, y, f"{s.name}  {_fmt(s.t_out, 0)} °C", ha="right", va="center", color=INK, fontsize=9)
        ax.text(x1 + 0.05, y + 0.12, f"{_fmt(s.t_in, 0)} °C", ha="left", va="bottom", color=INK, fontsize=9)
        ax.text(x1 + 0.05, y - 0.12, mcp_label(s.mcp), ha="left", va="top", color=MUTE, fontsize=8)
    # Frontières d'étages
    ytop, ybot = rows + 0.55, -0.15
    for k in range(1, ns + 2):
        ax.plot([k, k], [ybot, ytop], ls=(0, (5, 4)), color="#9aa1ad", lw=0.8)
    for k in range(1, ns + 1):
        ax.text(k + 0.5, ytop + 0.05, f"étage {k}", ha="center", va="bottom", color=MUTE, fontsize=8)

    # Branches parallèles : un courant qui a plusieurs échangeurs dans un même étage
    def draw_splits(lines: dict[str, float], side: str) -> None:
        for name, y in lines.items():
            for k, lst in slots.items():
                mine = [e for e in lst if (e.hot if side == "h" else e.cold) == name]
                if len(mine) < 2:
                    continue
                xs = [xpos[id(e)] for e in mine]
                xa, xb = k + 0.06, k + 0.94
                col = HOT if side == "h" else COLD
                for n, e in enumerate(mine):
                    dy = 0.22 * (n - (len(mine) - 1) / 2)
                    ax.plot([xa, xa + 0.06, xb - 0.06, xb], [y, y + dy, y + dy, y], color=col, lw=1.3)
                    t1, t2 = (e.hs_t_in, e.hs_t_out) if side == "h" else (e.cs_t_in, e.cs_t_out)
                    f = _branch_mcp(e.q_kW, t1, t2)
                    if f is not None:
                        ax.text(xa + 0.1, y + dy + (0.02 if dy >= 0 else -0.02), mcp_label(f),
                                ha="left", va="bottom" if dy >= 0 else "top", color=MUTE, fontsize=6.5)
                    xpos[(name, side, id(e))] = dy  # décalage vertical du nœud
                del xs

    draw_splits(yh, "h")
    draw_splits(yc, "c")

    def node(x: float, y: float, color: str, text: str | None = None) -> None:
        ax.plot([x], [y], marker="o", ms=11, mfc="white", mec=color, mew=1.6, zorder=4)
        if text:
            ax.text(x, y, text, ha="center", va="center", fontsize=6.5, color=INK, zorder=5)

    # Échangeurs procédé
    for n, e in enumerate(sorted(proc, key=lambda e: xpos[id(e)]), start=1):
        x = xpos[id(e)]
        y1 = yh[e.hot] + xpos.get((e.hot, "h", id(e)), 0.0)
        y2 = yc[e.cold] + xpos.get((e.cold, "c", id(e)), 0.0)
        ax.plot([x, x], [y2, y1], color=INK, lw=1, zorder=3)
        node(x, y1, INK, str(n))
        node(x, y2, INK, str(n))
        lab = f"{_fmt(e.q_kW, 0)} kW" + (f"\n{_fmt(e.area_m2, 1)} m²" if show_area else "")
        ax.text(x + 0.05, y1 - 0.2, lab, ha="left", va="top", fontsize=7, color=INK,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=6)
    # Utilités
    for e in exs:
        if e.kind == "process":
            continue
        h, c = stream_of(e)
        u = util_of(e)
        if e.kind == "heater" and c in yc:
            x, y, col = xpos[id(e)], yc[c], HOT
        elif e.kind == "cooler" and h in yh:
            x, y, col = xpos[id(e)], yh[h], COLD
        else:
            continue
        ax.plot([x], [y], marker="o", ms=13, mfc=col, mec=col, zorder=4)
        ax.text(x, y, "H" if e.kind == "heater" else "C", ha="center", va="center", fontsize=7,
                color="white", fontweight="bold", zorder=5)
        ax.text(x, y - 0.2, f"{u}\n{_fmt(e.q_kW, 0)} kW", ha="center", va="top", fontsize=7, color=INK)

    # Bilan des utilités
    loads: dict[str, float] = {}
    for e in exs:
        if e.kind != "process":
            u = util_of(e)
            loads[u] = loads.get(u, 0.0) + e.q_kW
    chaud = " ; ".join(f"{u} {_fmt(v, 0)} kW" for u, v in loads.items() if u in hu) or "aucune"
    froid = " ; ".join(f"{u} {_fmt(v, 0)} kW" for u, v in loads.items() if u in cu) or "aucune"
    ax.text((x0 + x1) / 2, ybot - 0.35,
            f"Utilités chaudes : {chaud}    Utilités froides : {froid}",
            ha="center", va="top", fontsize=9, color=INK)
    if title is None:
        tac = getattr(result, "tac_with_layout", None) or getattr(result, "tac", None)
        meth = getattr(result, "method", "")
        title = f"{case.name} — {meth}" + (f" — TAC {_fmt(tac, 0)} USD/an" if tac else "")
    ax.set_title(title, fontsize=10, color=INK)
    ax.set_xlim(x0 - 1.4, x1 + 1.1)
    ax.set_ylim(ybot - 0.9, ytop + 0.4)
    fig.tight_layout()
    return fig


def _case_by_name(name: str) -> Any:
    """Cas livré désigné par ``HenResult.case_name`` (nom interne, ex. ``yang_2025_ex2``)."""
    from .api import CASES, load_case

    key = name.replace("_", "").lower()
    for c in CASES:
        if c == name or c.replace("_", "").lower() == key:
            return load_case(c)
    raise ValueError(f"plot_network : cas {name!r} non livré, passer case=")


def network_figure_data(result: Any, case: Any = None, *, min_duty_kW: float = 0.5) -> dict[str, Any]:
    """Données du schéma (ce que `plot_network` affiche), pour les tests et l'export JSON."""
    if case is None:
        case = _case_by_name(result.case_name)
    exs = [e for e in getattr(result, "exchangers", result) if e.q_kW > min_duty_kW]
    hu = {u.name for u in case.hot_utilities}
    cu = {u.name for u in case.cold_utilities}
    loads: dict[str, float] = {}
    for e in exs:
        if e.kind != "process":
            u = next(n for n in (e.hot, e.cold) if n in hu or n in cu)
            loads[u] = loads.get(u, 0.0) + e.q_kW
    return {
        "streams": [(s.name, s.t_in, s.t_out, s.mcp) for s in (*case.hot, *case.cold)],
        "exchangers": [(e.kind, e.hot, e.cold, e.stage, e.q_kW) for e in exs],
        "hot_utilities": {u: v for u, v in loads.items() if u in hu},
        "cold_utilities": {u: v for u, v in loads.items() if u in cu},
    }


# --------------------------------------------------------------------------------------
# Réseaux des autres méthodes (ajout du 12/12/2026) : méthode graphique et superstructure
# de Yee & Grossmann (DataFrame ``df_exchangers``), transbordement (appariements seuls).
# Aucun module de calcul n'est modifié : on lit leurs sorties.
# --------------------------------------------------------------------------------------
def _stream_case(streams: Any, exchangers: list[Any], name: str) -> Any:
    """Cas minimal pour `plot_network` : courants de ``streams`` (``stream_list`` d'une étude
    de pincement : name, Ti, To, mCp, StreamType) et utilités NOMMÉES par les échangeurs."""
    from types import SimpleNamespace as NS

    def courant(r: Any) -> Any:
        return NS(name=str(r["name"]), t_in=float(r["Ti"]), t_out=float(r["To"]), mcp=float(r["mCp"]))

    df = streams[streams["integration"]] if "integration" in streams.columns else streams
    hot = [courant(r) for _, r in df.iterrows() if r["StreamType"] == "HS"]
    cold = [courant(r) for _, r in df.iterrows() if r["StreamType"] == "CS"]
    hu = sorted({e.hot for e in exchangers if e.kind == "heater"})
    cu = sorted({e.cold for e in exchangers if e.kind == "cooler"})
    return NS(name=name, hot=hot, cold=cold,
              hot_utilities=[NS(name=n) for n in hu], cold_utilities=[NS(name=n) for n in cu])


def network_from_dataframe(
    df_exchangers: Any,
    streams: Any,
    df_utilities: Any = None,
    *,
    hot_utility: str = "HU",
    cold_utility: str = "CU",
    min_duty_kW: float = 0.5,
) -> list[Any]:
    """Liste d'`Exchanger` d'un réseau au format ``df_exchangers`` (méthode graphique,
    `optimal_hen_design`).

    Étage : colonne ``stage k`` (superstructure, k + 1) ; sinon l'ordre des lignes (méthode
    graphique : les échangeurs dans l'ordre où la méthode les place, au-dessus puis en
    dessous du pincement). Utilités : ``df_utilities`` s'il est fourni (une ligne par
    chauffeur/refroidisseur) ; sinon le RESTE de chaque courant, mCp·|Ti − To| moins ce
    qu'il échange, placé en bout de courant (c'est ce que la méthode graphique laisse aux
    utilités).
    """
    from .network import Exchanger

    exs: list[Any] = []
    for n, (_, r) in enumerate(df_exchangers.iterrows()):
        stage = int(r["stage k"]) + 1 if "stage k" in df_exchangers.columns else n + 1
        exs.append(Exchanger("process", str(r["HS_name"]), str(r["CS_name"]), float(r["HeatExchanged"]),
                             float(r.get("ExchangeArea", 0.0) or 0.0), float(r["HS_Ti"]), float(r["HS_To"]),
                             float(r["CS_Ti"]), float(r["CS_To"]), stage))
    df = streams[streams["integration"]] if "integration" in streams.columns else streams
    info = {str(r["name"]): r for _, r in df.iterrows()}
    if df_utilities is not None:
        charges = [(("heater" if u["type"] == "chauffeur" else "cooler"), str(u["courant"]), float(u["duty_kW"]),
                    float(u["t_in_C"]), float(u["t_out_C"])) for _, u in df_utilities.iterrows()]
    else:
        charges = []
        for nom, r in info.items():
            echange = sum(e.q_kW for e in exs if nom in (e.hot, e.cold))
            reste = float(r["mCp"]) * abs(float(r["Ti"]) - float(r["To"])) - echange
            kind = "cooler" if r["StreamType"] == "HS" else "heater"
            charges.append((kind, nom, reste, float("nan"), float("nan")))
    for kind, nom, q, tu_in, tu_out in charges:
        if q <= min_duty_kW:
            continue
        r = info[nom]
        mcp, fin = float(r["mCp"]), float(r["To"])
        if kind == "cooler":
            exs.append(Exchanger("cooler", nom, cold_utility, q, 0.0, fin + q / mcp, fin, tu_in, tu_out))
        else:
            exs.append(Exchanger("heater", hot_utility, nom, q, 0.0, tu_in, tu_out, fin - q / mcp, fin))
    return exs


def plot_dataframe_network(
    df_exchangers: Any,
    streams: Any,
    df_utilities: Any = None,
    *,
    title: str | None = None,
    name: str = "étude de pincement",
    **kwargs: Any,
) -> Any:
    """Même schéma en grille que `plot_network`, pour un réseau au format
    ``df_exchangers`` (méthode graphique, `optimal_hen_design`)."""
    exs = network_from_dataframe(df_exchangers, streams, df_utilities)
    return plot_network(exs, _stream_case(streams, exs, name), title=title, **kwargs)


def plot_matches(result: Any, *, title: str | None = None, figsize: tuple[float, float] | None = None) -> Any:
    """Appariements d'un transbordement (Papoulias & Grossmann 1983) : un panneau par
    sous-réseau, sources à gauche, puits à droite, flèche = appariement et sa charge.

    Le transbordement ne donne ni étage ni température d'échangeur : il n'a pas de schéma en
    grille, seulement ses appariements (ce que (P2) décide)."""
    from matplotlib.figure import Figure
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    m = list(result.matches)
    if not m:
        raise ValueError("plot_matches : aucun appariement (résultat de (P1) seul, min_units=False ?)")
    hot_names = set(getattr(result, "_hot_names", frozenset()))
    sous = sorted({x["subnetwork"] for x in m})
    chauds = sorted({x["hot"] for x in m}, key=lambda n: (n not in hot_names, n))
    froids = sorted({x["cold"] for x in m}, key=lambda n: (n in result.utilities, n))
    fig = Figure(figsize=figsize or (4.6 * len(sous), 1.2 + 0.75 * max(len(chauds), len(froids))))
    qmax = max(x["Q"] for x in m) or 1.0
    for i, k in enumerate(sous):
        ax = fig.add_subplot(1, len(sous), i + 1)
        ax.set_axis_off()
        yc = {n: len(chauds) - j for j, n in enumerate(chauds)}
        yf = {n: len(froids) - j for j, n in enumerate(froids)}
        for n, y in yc.items():
            ax.add_patch(FancyBboxPatch((0, y - 0.25), 1.1, 0.5, boxstyle="round,pad=0.02",
                                        color=MUTE if n in result.utilities else HOT))
            ax.text(0.55, y, n, ha="center", va="center", color="white", weight="bold", fontsize=9)
        for n, y in yf.items():
            ax.add_patch(FancyBboxPatch((3, y - 0.25), 1.1, 0.5, boxstyle="round,pad=0.02",
                                        color=MUTE if n in result.utilities else COLD))
            ax.text(3.55, y, n, ha="center", va="center", color="white", weight="bold", fontsize=9)
        ici = [x for x in m if x["subnetwork"] == k]
        for x in ici:
            y1, y2 = yc[x["hot"]], yf[x["cold"]]
            ax.add_patch(FancyArrowPatch((1.15, y1), (2.95, y2), arrowstyle="-|>", mutation_scale=12,
                                         lw=0.8 + 2.5 * x["Q"] / qmax, color=INK))
            # étiquette au tiers, côté source : les flèches d'une même source divergent
            ax.text(1.75, y1 + (y2 - y1) * 0.6 / 1.8, f"{_fmt(x['Q'], 0)} kW", ha="center", va="center",
                    fontsize=8, bbox=dict(fc="white", ec="none", pad=0.3))
        ax.set_title(f"sous-réseau {k} : {len(ici)} unité{'s' if len(ici) > 1 else ''}", fontsize=9, color=INK)
        ax.set_xlim(-0.2, 4.3)
        ax.set_ylim(0.4, max(len(chauds), len(froids)) + 0.6)
    util = " ; ".join(f"{n} {_fmt(q, 0)} kW" for n, q in result.utilities.items())
    fig.suptitle(title or f"Transbordement — {result.n_units} unités — utilités : {util}", fontsize=10, color=INK)
    fig.tight_layout()
    return fig


__all__ = ["plot_network", "network_figure_data", "network_from_dataframe", "plot_dataframe_network",
           "plot_matches"]
