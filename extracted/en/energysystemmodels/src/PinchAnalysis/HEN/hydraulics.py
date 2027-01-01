"""Hydraulique des conduites : perte de charge + dimensionnement DN (Story 2-7).

Modele identique a ``ThermodynamicCycles.Hydraulic.StraightPipe`` (Darcy-Weisbach +
Colebrook-White), reimplemente en pur math pour rester autoportant (NFR-27) : le
package d'origine tire CoolProp/matplotlib/Tk, trop lourd pour le solveur. Parite
verifiee < 5 % vs l'exemple doc (d=0.05, L=500, eau, 8 m3/h -> ~137 kPa).

Convention cout piping/pompage Manhattan (Etape 4 README) :
  - longueur conduite = 2 x distance Manhattan (aller-retour),
  - DN choisi pour v ~ 1 m/s sur le **max(debit source, debit puits)**,
  - circuit ferme -> pas de hauteur statique (friction seule),
  - pertes singulieres (coudes, vannes) = **x1.5 des pertes lineaires**.

Proprietes eau par defaut : rho = 997 kg/m3, mu = 8.9e-4 Pa.s, cp = 4180 J/(kg.K) (~25 C).
"""

from __future__ import annotations

import math

from ThermodynamicCycles.line_velocity import diameter_for_velocity

RHO_WATER = 997.0  # kg/m3 (~25 C)
MU_WATER = 8.9e-4  # Pa.s  (~25 C)
CP_WATER = 4180.0  # J/(kg.K)
ROUGHNESS_STEEL = 2e-5  # m (acier commercial, cf. doc StraightPipe K=0.00002)
SINGULAR_LOSS_FACTOR = 1.5  # pertes singulieres = x1.5 des pertes lineaires


def volumetric_flow_from_mcp(
    mcp_kW_per_K: float, rho: float = RHO_WATER, cp: float = CP_WATER
) -> float:
    """Debit volumique d'eau [m3/s] equivalent a un mcp [kW/K] : Q = mcp/(rho.cp)."""
    return mcp_kW_per_K * 1000.0 / (rho * cp)  # kW/K -> W/K via *1000


def dn_for_velocity(q_vol_m3s: float, velocity_target: float = 1.0) -> float:
    """Diametre interne [m] donnant ``velocity_target`` (m/s) pour le debit donne."""
    if q_vol_m3s <= 0 or velocity_target <= 0:
        raise ValueError("q_vol_m3s et velocity_target doivent etre > 0")
    # relation commune a la librairie (ThermodynamicCycles.line_velocity)
    return diameter_for_velocity(q_vol_m3s, velocity_target)


def colebrook_white(reynolds: float, rel_roughness: float, n_iter: int = 50) -> float:
    """Facteur de friction de Darcy (Colebrook-White ; laminaire = 64/Re)."""
    if reynolds <= 0:
        return 0.0
    if reynolds < 2300:
        return 64.0 / reynolds
    f = 0.02
    for _ in range(n_iter):
        rhs = -2.0 * math.log10(rel_roughness / 3.7 + 2.51 / (reynolds * math.sqrt(f)))
        f_new = 1.0 / rhs**2
        if abs(f_new - f) < 1e-10:
            return f_new
        f = f_new
    return f


def linear_pressure_drop_pa(
    q_vol_m3s: float,
    diameter_m: float,
    length_m: float,
    roughness_m: float = ROUGHNESS_STEEL,
    rho: float = RHO_WATER,
    mu: float = MU_WATER,
) -> float:
    """Perte de charge LINEAIRE [Pa] (Darcy-Weisbach + Colebrook-White)."""
    if diameter_m <= 0 or length_m <= 0 or q_vol_m3s <= 0:
        return 0.0
    velocity = q_vol_m3s / (math.pi * diameter_m**2 / 4.0)
    reynolds = rho * velocity * diameter_m / mu
    f = colebrook_white(reynolds, roughness_m / diameter_m)
    return f * (length_m / diameter_m) * (rho * velocity**2 / 2.0)


def total_pressure_drop_pa(
    q_vol_m3s: float,
    diameter_m: float,
    length_m: float,
    singular_factor: float = SINGULAR_LOSS_FACTOR,
    roughness_m: float = ROUGHNESS_STEEL,
    rho: float = RHO_WATER,
    mu: float = MU_WATER,
) -> float:
    """Perte de charge TOTALE [Pa] = ``singular_factor`` x perte lineaire.

    ``singular_factor = 1.5`` par defaut : majoration forfaitaire des pertes
    singulieres (coudes, vannes, raccords) sur les pertes lineaires.
    """
    return singular_factor * linear_pressure_drop_pa(
        q_vol_m3s, diameter_m, length_m, roughness_m, rho, mu
    )


def pumping_power_w(q_vol_m3s: float, dp_pa: float, pump_efficiency: float = 0.7) -> float:
    """Puissance ELECTRIQUE consommee par la pompe [W] = Qv.dP / eta_pompe.

    Qv.dP est la puissance hydraulique (utile au fluide) ; divisee par le rendement
    eta_pompe -> puissance electrique a l'entree, base de l'OPEX electrique
    (OPEX = pumping_power_w / 1000 * heures_an * prix_kWh).
    """
    if pump_efficiency <= 0:
        raise ValueError("pump_efficiency doit etre > 0")
    return q_vol_m3s * dp_pa / pump_efficiency
