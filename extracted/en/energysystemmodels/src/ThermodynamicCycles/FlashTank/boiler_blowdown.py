# -*- coding: utf-8 -*-
"""Purge de fond d'une chaudière vapeur -- modèle de BILAN (VB100, 20/12/2026).

Énergie évacuée, masse purgée, revaporisation à la pression du bac de purge et
volumes de vapeur et d'eau qui en sortent. La revaporisation réutilise
``FlashTank.Object`` (inchangé) ; propriétés CoolProp (invariant n°6).

Le débit de purge est une DONNÉE : la source le lit sur un abaque (Fig. 3.14.1,
selon pression, diamètre et longueur équivalente de la ligne), non reproduit ici.

SOURCE : Spirax Sarco, *The Steam and Condensate Loop*, Block 3, module 3.14
« Bottom Blowdown », p. 3.14.2-3.14.3, Example 3.14.1 : 10 bar g, 6,2 kg/s,
3 s -> hf 782 kJ/kg, 4,85 MW, 18,6 kg, 16 % revaporisés, 4,98 m³ de vapeur.

VALIDATION : test/Reference/test_spirax_sarco_purge_de_fond.py (purge de fond),
test/Reference/test_frayne_2002_purge_tds.py (TDS et récupération).
"""
from CoolProp.CoolProp import PropsSI

from ThermodynamicCycles.FlashTank import FlashTank
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort

P_ATM_PA = 101325.0


def bottom_blowdown(p_boiler_barg, m_dot_kg_s, duration_s, p_vessel_Pa=P_ATM_PA,
                    p_atm_Pa=P_ATM_PA, fluid="Water"):
    """Bilan d'une purge de fond. Renvoie un dict :
    h_f (J/kg), puissance (W), masse (kg), fraction revaporisée, volume de
    vapeur (m³) et volume d'eau restante (m³) à ``p_vessel_Pa``."""
    for nom, v in (("m_dot_kg_s", m_dot_kg_s), ("duration_s", duration_s),
                   ("p_vessel_Pa", p_vessel_Pa)):
        if v is None or not v > 0:
            raise ValueError("bottom_blowdown : %s > 0 attendu (reçu %r)" % (nom, v))
    p_b = p_boiler_barg * 1e5 + p_atm_Pa
    if not p_b > p_vessel_Pa:
        raise ValueError("bottom_blowdown : pression chaudière > pression du bac attendue")
    h_f = PropsSI("H", "P", p_b, "Q", 0, fluid)
    masse = m_dot_kg_s * duration_s

    ft = FlashTank.Object()
    ft.Inlet = FluidPort(fluid=fluid, h=h_f, F=m_dot_kg_s)
    ft.Inlet.P = p_b  # état d'entrée posé après création (aucun port préchargé en P)
    ft.P_flash = p_vessel_Pa
    ft.calculate()
    x = ft.x
    v_vap = 1.0 / PropsSI("D", "P", p_vessel_Pa, "Q", 1, fluid)
    v_liq = 1.0 / PropsSI("D", "P", p_vessel_Pa, "Q", 0, fluid)
    return {
        "h_f_J_kg": h_f,
        "power_W": h_f * m_dot_kg_s,
        "mass_kg": masse,
        "flash_fraction": x,
        "flash_steam_volume_m3": masse * x * v_vap,
        "water_volume_m3": masse * (1 - x) * v_liq,
    }


# ---------------------------------------------------------------------------
# Purge de déconcentration (TDS) et récupération de chaleur (VB100, 20/12/2026)
# SOURCE : Frayne, *Boiler Water Treatment: Principles and Practice* (2002),
# vol. 1, « Calculating Blowdown » p. 78 (PDF 106) et « Example of Heat
# Recovery Calculation » p. 96-97 (PDF 124-125).
# ---------------------------------------------------------------------------

def tds_blowdown(steam_kg_h, feedwater_tds, boiler_water_tds):
    """Purge de déconcentration (Frayne p. 78) : cycles de concentration
    COC = TDS eau de chaudière / TDS eau alimentaire ; renvoie un dict avec
    ``coc``, ``pct_of_evaporation`` (FW/(BW-FW)), ``pct_of_feedwater`` (FW/BW)
    et ``blowdown_kg_h`` = vapeur / (COC - 1)."""
    if not steam_kg_h > 0 or not feedwater_tds > 0:
        raise ValueError("tds_blowdown : débit de vapeur et TDS alimentaire > 0 attendus")
    if not boiler_water_tds > feedwater_tds:
        raise ValueError("tds_blowdown : TDS chaudière > TDS alimentaire attendu")
    coc = boiler_water_tds / feedwater_tds
    return {
        "coc": coc,
        "pct_of_evaporation": 100.0 * feedwater_tds / (boiler_water_tds - feedwater_tds),
        "pct_of_feedwater": 100.0 * feedwater_tds / boiler_water_tds,
        "blowdown_kg_h": steam_kg_h / (coc - 1.0),
    }


def blowdown_heat_recovery(p_boiler_barg, blowdown_kg_h, p_flash_barg,
                           t_makeup_C, t_drain_C, hours, p_atm_Pa=P_ATM_PA,
                           fluid="Water"):
    """Chaleur récupérable sur une purge continue (Frayne p. 96-97) :
    revaporisation au ballon (``FlashTank.Object``), vapeur condensée et
    refroidie jusqu'à l'eau d'appoint, eau résiduelle refroidie dans un
    échangeur jusqu'à ``t_drain_C`` (échange supposé parfait, comme la source).
    Énergies en J sur ``hours`` heures."""
    for nom, v in (("blowdown_kg_h", blowdown_kg_h), ("hours", hours)):
        if not v > 0:
            raise ValueError("blowdown_heat_recovery : %s > 0 attendu" % nom)
    p_b = p_boiler_barg * 1e5 + p_atm_Pa
    p_f = p_flash_barg * 1e5 + p_atm_Pa
    if not p_b > p_f:
        raise ValueError("blowdown_heat_recovery : pression chaudière > pression du ballon attendue")
    h_b = PropsSI("H", "P", p_b, "Q", 0, fluid)
    ft = FlashTank.Object()
    ft.Inlet = FluidPort(fluid=fluid, h=h_b, F=blowdown_kg_h / 3600.0)
    ft.Inlet.P = p_b  # état d'entrée posé après création (aucun port préchargé en P)
    ft.P_flash = p_f
    ft.calculate()
    x = ft.x
    h_mu = PropsSI("H", "T", t_makeup_C + 273.15, "P", p_atm_Pa, fluid)
    h_dr = PropsSI("H", "T", t_drain_C + 273.15, "P", p_atm_Pa, fluid)
    flash = blowdown_kg_h * x
    q_flash = flash * (ft.h_vapor - h_mu) * hours
    q_residual = blowdown_kg_h * (1 - x) * (ft.h_liquid - h_dr) * hours
    return {"flash_fraction": x, "flash_steam_kg_h": flash,
            "T_flash_C": ft.T_flash_degC,
            "heat_flash_J": q_flash, "heat_residual_J": q_residual,
            "heat_total_J": q_flash + q_residual,
            "condensate_recovered_m3": flash * hours / 1000.0}
