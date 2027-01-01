# -*- coding: utf-8 -*-
"""Helper commun aux composants hydrauliques : COURBE DE RESEAU (perte de charge
en fonction du debit) avec le POINT DE FONCTIONNEMENT courant.

Trois briques reutilisables :
  - ``compute_network_curve``  -> DONNEES (arrays) : debit balaye + series de perte
    + point de fonctionnement. Pas de matplotlib -> utilisable pour un rendu
    embarque temps reel (canvas Qt) comme pour ``.Plot()``.
  - ``render_network_figure``  -> dessine ces donnees sur une figure matplotlib.
  - ``plot_pressure_network``  -> compute + render + ``plt.show()`` (le ``.Plot()``).

Principe : on balaye le debit massique sur une COPIE du modele (recalcul
silencieux), on lit une ou plusieurs grandeurs de perte, et on marque la valeur
courante. matplotlib est importe paresseusement (jamais au chargement du module)."""
import copy
import io
from contextlib import redirect_stdout

_PORTS = ("Inlet", "Outlet", "Inlet_St", "Inlet_S", "Outlet_St", "Outlet_S")


def _silent_calculate(model):
    with redirect_stdout(io.StringIO()):
        model.calculate()


def _detach_callbacks(model):
    for name in _PORTS:
        port = getattr(model, name, None)
        if port is not None:
            try:
                port.callback = None
            except Exception:
                pass


def _reset_downstream_pressure(model):
    for name in ("Outlet", "Outlet_St", "Outlet_S"):
        port = getattr(model, name, None)
        if port is not None:
            try:
                port.P = None
            except Exception:
                pass


def compute_network_curve(model, dp_series, set_flow, get_flow, area,
                          title="Courbe de réseau", npts=100, v_max=3.0,
                          curve_label=None, info=None, regime=None):
    """Renvoie les DONNEES de la courbe de reseau (sans tracer) :
        {q, q0, title, area, v_max, curve_label, info, regime,
         series:[{label, y, y0}]}    (perte en Pa, debit en m3/h).
    - dp_series : [(attribut, legende), ...]  grandeurs de perte (Pa).
    - set_flow(m, F) / get_flow(m) : imposent / lisent le debit massique balaye.
    - area (m2) : section de reference (plage + lignes d'iso-vitesse).
    - curve_label : legende riche de la 1re courbe (sinon la legende de dp_series).
    - info : liste de lignes pour l'encadre technique (evaluees au point courant).
    - regime : ex. 'Turbulent' -> ajoute au titre."""
    import numpy as np

    rho = getattr(model, "rho", None)
    if not rho:
        raise ValueError("rho non défini : appeler d'abord calculate()")

    F0 = get_flow(model) or 0.0
    op = {attr: getattr(model, attr, None) for attr, _ in dp_series}

    F_candidates = [2.0 * F0]
    if area:
        F_candidates.append(v_max * rho * area)
    F_max = max([f for f in F_candidates if f] or [max(F0, 1e-6)])
    F_grid = np.linspace(max(F_max * 1e-3, 1e-9), F_max, npts)

    work = copy.deepcopy(model)
    _detach_callbacks(work)
    acc = {attr: [] for attr, _ in dp_series}
    for F in F_grid:
        set_flow(work, F)
        _reset_downstream_pressure(work)
        try:
            _silent_calculate(work)
            for attr, _ in dp_series:
                v = getattr(work, attr, None)
                acc[attr].append(np.nan if v is None else v)
        except Exception:
            for attr, _ in dp_series:
                acc[attr].append(np.nan)

    return {
        "q": F_grid / rho * 3600.0,
        "q0": F0 / rho * 3600.0,
        "title": title,
        "area": area,
        "v_max": v_max,
        "curve_label": curve_label,
        "info": list(info) if info else None,
        "regime": regime,
        "series": [
            {"label": legend, "y": np.array(acc[attr], dtype=float),
             "y0": (None if op.get(attr) is None else float(op[attr]))}
            for attr, legend in dp_series
        ],
    }


def render_network_figure(data, fig=None, ax=None):
    """Dessine ``compute_network_curve`` avec le meme habillage que
    ``StraightPipe.Plot()`` : perte de charge en Pa (unite commune, 2026-09-24), lignes
    d'iso-vitesse (si section connue), point(s) de fonctionnement, encadre technique
    et regime dans le titre. Reutilisable pour un canvas embarque (passer fig/ax)."""
    import numpy as np
    import matplotlib.pyplot as plt

    if fig is None and ax is None:
        fig, ax = plt.subplots(figsize=(10, 6))
    elif ax is None:
        ax = fig.add_subplot(111)
    ax.clear()

    q = data["q"]
    q0 = data["q0"]
    series = data["series"]

    for i, s in enumerate(series):
        label = data.get("curve_label") if (i == 0 and data.get("curve_label")) else s["label"]
        line, = ax.plot(q, np.asarray(s["y"]), linewidth=2, label=label)
        if s["y0"] is not None:
            pt_label = None
            if i == 0:
                pt_label = "Point de fonctionnement (%.2f m³/h, %.0f Pa)" % (q0, s["y0"])
            ax.plot(q0, s["y0"], 'o', markersize=10, color='red' if len(series) == 1
                    else line.get_color(), markeredgecolor='k', zorder=6, label=pt_label)

    # Lignes d'ISO-VITESSE (si la section est connue) : q = v * A * 3600.
    area = data.get("area")
    if area:
        qmax = float(np.nanmax(q)) if len(q) else 0.0
        for v in (0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
            q_ref = v * area * 3600.0
            if 0 < q_ref <= qmax:
                ax.axvline(x=q_ref, color='gray', linestyle='--', alpha=0.3)
                y0, y1 = ax.get_ylim()
                ax.text(q_ref, y0 + (y1 - y0) * 0.33, "%.1f m/s" % v, rotation=90,
                        va='center', fontsize=8, color='gray')

    title = data.get("title", "Courbe de réseau")
    if data.get("regime"):
        title = "%s (%s)" % (title, data["regime"])
    ax.set_xlabel("Débit (m³/h)", fontsize=12)
    ax.set_ylabel("Perte de charge (Pa)", fontsize=12, color='b')
    ax.tick_params(axis='y', labelcolor='b')
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left", fontsize=9)

    # Encadre technique (bas-droite), evalue au point de fonctionnement.
    if data.get("info"):
        ax.text(0.98, 0.02, "\n".join(data["info"]), transform=ax.transAxes,
                fontsize=9, va='bottom', ha='right',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

    return fig


def plot_pressure_network(model, dp_series, set_flow, get_flow, area,
                          title="Courbe de réseau", npts=100, v_max=3.0,
                          curve_label=None, info=None, regime=None, show=True):
    """Trace (fenetre autonome) la courbe de reseau + point de fonctionnement.

    Accepte les memes arguments que :func:`compute_network_curve`
    (``curve_label``, ``info``, ``regime``) : ``network_plot_kwargs()`` des
    modeles les renvoie, et leur absence ici faisait lever ``TypeError`` a
    ``Plot()`` pour les dix modeles qui deleguent a cette fonction (defaut
    releve par le guide, corrige le 28/09/2026). ``show=False`` rend la figure
    sans ouvrir de fenetre."""
    import matplotlib.pyplot as plt
    data = compute_network_curve(model, dp_series, set_flow, get_flow, area,
                                 title=title, npts=npts, v_max=v_max,
                                 curve_label=curve_label, info=info,
                                 regime=regime)
    fig = render_network_figure(data)
    if show:
        plt.show()
    return fig
