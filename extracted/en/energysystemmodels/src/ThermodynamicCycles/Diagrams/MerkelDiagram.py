"""Diagramme de Merkel (enthalpie-concentration h-X) pour couples d'absorption.

Comme la bibliotheque genere des diagrammes T-s / p-h pour les fluides purs, ce
module genere le diagramme de MERKEL (dit aussi enthalpie-concentration, ou
Bosnjakovic) utilise pour l'analyse des machines a absorption : enthalpie
massique en ordonnee, fraction massique de l'absorbant/refrigerant en abscisse,
reseau d'ISOTHERMES (et, pour les couples a deux volatils, lignes de saturation
liquide-bulle et vapeur-rosee a pression constante).

Couples supportes :
  - 'LiBr'    : LiBr-H2O (absorbant LiBr non volatil, refrigerant eau). Domaine
                liquide seul ; isothermes h_solution(T, X_LiBr) (ASHRAE, ref eau 0 degC).
  - 'NH3H2O'  : ammoniac-eau (deux volatils). Isothermes liquide h_liq(T, x_NH3)
                + lignes de saturation bulle/rosee a P donnee (module AmmoniaWater).

Rendu matplotlib en backend Agg (sans affichage), sauvegarde PNG.
"""
import logging
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from ThermodynamicCycles.AbsorptionChiller import LiBrH2O
from ThermodynamicCycles.AmmoniaWater import AmmoniaWater as AW


def _merkel_libr(ax, T_list_degC, X_min=40.0, X_max=70.0):
    """Isothermes d'enthalpie de la solution LiBr-H2O (kJ/kg) vs % massique LiBr."""
    X = np.linspace(X_min, X_max, 60)
    for T in T_list_degC:
        h = [LiBrH2O.enthalpy_ashrae(T, x) for x in X]
        ax.plot(X, h, lw=1.2)
        ax.annotate(f"{T:.0f} C", (X[-1], h[-1]), fontsize=7, va='center',
                    ha='left', color='0.3')
    ax.set_xlabel("Fraction massique de LiBr  X  (%)")
    ax.set_ylabel("Enthalpie massique  h  (kJ/kg)")
    ax.set_title("Diagramme de Merkel  LiBr-H2O  (isothermes de solution, ref. eau 0 C)")
    ax.grid(True, alpha=0.3)


def _merkel_nh3h2o(ax, T_list_degC, P_list_bar=(2.0, 10.0)):
    """Isothermes liquide h_liq(T, x_NH3) + lignes de saturation bulle/rosee a P donnee.
    Abscisse = fraction MASSIQUE d'ammoniac (0-1)."""
    w = np.linspace(0.001, 0.999, 60)
    x_mole = [AW.mass_to_mole(wi) for wi in w]
    # isothermes de l'enthalpie du liquide
    for T in T_list_degC:
        h = [AW.h_liquid(T + 273.15, xm) / 1000.0 for xm in x_mole]   # kJ/kg
        ax.plot(w, h, lw=1.0, color='0.55')
        ax.annotate(f"{T:.0f} C", (w[len(w) // 3], h[len(w) // 3]), fontsize=6,
                    color='0.4')
    # lignes de saturation a pression constante : bulle (liquide) et rosee (vapeur)
    for P_bar in P_list_bar:
        P = P_bar * 1e5
        hb, hd, wb, wd = [], [], [], []
        for wi, xm in zip(w, x_mole):
            try:
                Tb = AW.T_bubble(P, xm)
                hb.append(AW.h_liquid(Tb, xm) / 1000.0); wb.append(wi)
                ym = AW.equilibrium_vapor_mole_fraction(P, xm)
                Td = AW.T_dew(P, ym)
                hd.append(AW.h_vapor(Td, ym) / 1000.0); wd.append(AW.mole_to_mass(ym))
            except Exception:
                logging.getLogger(__name__).info("Erreur contournée : point absent du diagramme de Merkel", exc_info=True)
        ax.plot(wb, hb, lw=1.8, label=f"bulle {P_bar:.0f} bar")
        ax.plot(wd, hd, lw=1.8, ls='--', label=f"rosee {P_bar:.0f} bar")
    ax.set_xlabel("Fraction massique d'ammoniac  w  (-)")
    ax.set_ylabel("Enthalpie massique  h  (kJ/kg)")
    ax.set_title("Diagramme de Merkel  NH3-H2O  (isothermes liquide + saturation bulle/rosee)")
    ax.legend(fontsize=7, loc='best')
    ax.grid(True, alpha=0.3)


def _oldham_libr(ax, X_list_pct, T_sol_range=(20.0, 160.0)):
    """Diagramme d'Oldham LiBr-H2O : log(P) vs T_solution, isoconcentrations.
    Pour une concentration X et une T de solution, l'equilibre donne la T de
    refrigerant (LiBrH2O.refrig_temp) d'ou la pression (LiBrH2O.pressure_kPa)."""
    Ts = np.linspace(*T_sol_range, 60)
    for X in X_list_pct:
        P = [LiBrH2O.pressure_kPa(LiBrH2O.refrig_temp(t, X)) for t in Ts]
        ax.semilogy(Ts, P, lw=1.2)
        ax.annotate(f"{X:.0f}%", (Ts[-1], P[-1]), fontsize=7, color='0.3', va='center')
    # ligne du refrigerant pur (eau, X=0) : P = Psat(T)
    P0 = [LiBrH2O.pressure_kPa(t) for t in Ts]
    ax.semilogy(Ts, P0, 'k--', lw=1.6, label="eau pure (X=0)")
    ax.set_xlabel("Temperature de solution  T  (C)")
    ax.set_ylabel("Pression  P  (kPa)  [echelle log]")
    ax.set_title("Diagramme d'Oldham  LiBr-H2O  (isoconcentrations)")
    ax.legend(fontsize=7, loc='upper left'); ax.grid(True, which='both', alpha=0.3)


def _oldham_nh3h2o(ax, w_list=(0.0, 0.2, 0.4, 0.6, 0.8), T_range=(-20.0, 140.0)):
    """Diagramme d'Oldham NH3-H2O : log(P) vs T, isoconcentrations (fraction massique).
    P(T, x) obtenue en inversant T_bubble(P, x) par bissection."""
    Ts = np.linspace(*T_range, 50)

    def P_of_T(T_K, x_mole):
        lo, hi = 1e3, 1.2e7
        for _ in range(60):
            mid = (lo * hi) ** 0.5
            if AW.T_bubble(mid, x_mole) < T_K:
                lo = mid
            else:
                hi = mid
        return (lo * hi) ** 0.5
    for w in w_list:
        xm = AW.mass_to_mole(min(max(w, 1e-4), 0.9999))
        P = [P_of_T(t + 273.15, xm) / 1000.0 for t in Ts]     # kPa
        ax.semilogy(Ts, P, lw=1.2)
        ax.annotate(f"w={w:.1f}", (Ts[-1], P[-1]), fontsize=7, color='0.3', va='center')
    ax.set_xlabel("Temperature  T  (C)")
    ax.set_ylabel("Pression  P  (kPa)  [echelle log]")
    ax.set_title("Diagramme d'Oldham  NH3-H2O  (isoconcentrations massiques)")
    ax.grid(True, which='both', alpha=0.3)


def plot_oldham(pair, savepath, **kwargs):
    """Genere et sauvegarde le diagramme d'Oldham du couple ('LiBr' ou 'NH3H2O')."""
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    if pair.upper() in ('LIBR', 'LIBR-H2O', 'LIBRH2O'):
        _oldham_libr(ax, kwargs.pop('X_list_pct', [40, 45, 50, 55, 60, 65]), **kwargs)
    elif pair.upper() in ('NH3H2O', 'NH3-H2O', 'AMMONIA'):
        _oldham_nh3h2o(ax, **kwargs)
    else:
        raise ValueError(f"couple inconnu '{pair}' (utiliser 'LiBr' ou 'NH3H2O')")
    fig.tight_layout(); fig.savefig(savepath, dpi=110); plt.close(fig)
    return savepath


def plot_merkel(pair, savepath, T_list_degC=None, **kwargs):
    """Genere et sauvegarde le diagramme de Merkel du couple ('LiBr' ou 'NH3H2O')."""
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    if pair.upper() in ('LIBR', 'LIBR-H2O', 'LIBRH2O'):
        _merkel_libr(ax, T_list_degC or [20, 40, 60, 80, 100, 120, 140, 160], **kwargs)
    elif pair.upper() in ('NH3H2O', 'NH3-H2O', 'AMMONIA'):
        _merkel_nh3h2o(ax, T_list_degC or [0, 20, 40, 60, 80, 100, 120], **kwargs)
    else:
        raise ValueError(f"couple inconnu '{pair}' (utiliser 'LiBr' ou 'NH3H2O')")
    fig.tight_layout()
    fig.savefig(savepath, dpi=110)
    plt.close(fig)
    return savepath
