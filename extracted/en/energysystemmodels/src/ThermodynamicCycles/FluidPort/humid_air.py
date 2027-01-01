# -*- coding: utf-8 -*-
"""Air humide dans un ``FluidPort`` : MÉLANGE CoolProp (``HEOS``) azote /
oxygène / argon / eau. Le port reste un ``FluidPort`` ordinaire (fluide =
chaîne CoolProp) : compresseur, conduites, ballons… le calculent comme tout
autre fluide, sans type de port nouveau. Les modèles de TRAITEMENT D'AIR (CTA,
``AHU``) gardent leurs équations ASHRAE (``air_humide``, ``AirPort``) ;
``W_from_fluid`` / ``humid_air_fluid`` font le pont entre les deux.

Composition de l'air sec : ASHRAE *Fundamentals* 2021, ch. 1
« Psychrometrics », p. 1.1 (Harrison 1965, % en volume) : azote 78,084,
oxygène 20,9476, argon 0,934. HYPOTHÈSE DÉCLARÉE : les constituants mineurs
(CO₂ ~0,04 %, néon…) sont reportés au prorata sur ces trois.

Condensation : flash pression-TEMPÉRATURE du mélange (``condensate_PT``).
LIMITE MESURÉE : le flash pression-enthalpie diphasique de CoolProp se
trompe de 0,77 K (8 bar, 6 °C) -- un ballon calcule donc sa condensation à
température connue.

PIEGE COOLPROP, DOCUMENTE (03/12/2026, test_fluidport_melange_un_flash.py) :
pour un air humide DIPHASIQUE (eau condensee), le flash P-h de CoolProp
echoue (« HSU_P_flash ... misclassifying the phase », PropsSI qui peine des
dizaines de secondes) ou, par AbstractState, rend un etat METASTABLE
monophasique faux sans erreur (8,09 bar : 312,29 K au lieu de 313,15 K).
FluidPort controle donc chaque flash P-h de melange par PropsSI en P-T et
retombe sinon sur un encadrement h(P, T) = h en P-T (analyse de stabilite) :
T exacte, ~0,3 s.

VALIDATION (test/ThermodynamicCycles/test_air_humide_comprime.py, 2026-12-02)
----------------------------------------------------------------------------
* Atlas Copco, *Compressed Air Manual* 8e éd. (2015), § 5.4.1
  « Condensation quantity calculation », p. 118 : 445 l/s aspirés à
  1 bar(a), 30 °C, 60 % HR, à 8 bar(a) refroidis à +6 °C : condensat
  f3 = 7,6 g/s ≈ 27,4 kg/h publiés ; retrouvé à 2,5 % (calcul massique,
  sans l'approximation de volume de la source). ÉCART DE LA SOURCE,
  DOCUMENTÉ : f2 = 0,007246 × 445 / 8 prend le volume réel au seul rapport
  des pressions, sans celui des températures (279,15 / 303,15 : −7,4 %).
* Recoupement ASHRAE (``HAPropsSI``, RP-1485) : W de l'air construit à
  1e-9 ; hausse d'enthalpie à la compression (30 °C / 1 bar -> 604,5 K /
  8 bar) à 0,03 % (l'air SEC de CoolProp s'en écarte de 1,4 %) ; condensat
  du flash PT à 6 °C / 8 bar contre W_sat de HAPropsSI.
"""
from __future__ import annotations

from CoolProp.CoolProp import PropsSI
from CoolProp.HumidAirProp import HAPropsSI

#: ASHRAE Fundamentals 2021 ch. 1 p. 1.1 (Harrison 1965), % en volume
DRY_AIR_VOL_PCT = {'Nitrogen': 78.084, 'Oxygen': 20.9476, 'Argon': 0.934}
#: masses molaires (kg/mol), CoolProp
_M = {k: PropsSI('M', k) for k in ('Nitrogen', 'Oxygen', 'Argon', 'Water')}
_S = sum(DRY_AIR_VOL_PCT.values())
Y_DRY = {k: v / _S for k, v in DRY_AIR_VOL_PCT.items()}
M_DRY = sum(Y_DRY[k] * _M[k] for k in Y_DRY)


def humid_air_fluid(x_water):
    """Chaîne CoolProp du mélange d'air humide de fraction MOLAIRE d'eau
    ``x_water``."""
    if not 0.0 <= x_water < 1.0:
        raise ValueError("fraction molaire d'eau hors de [0, 1[")
    parts = ["%s[%.10f]" % (k, Y_DRY[k] * (1.0 - x_water)) for k in ('Nitrogen', 'Oxygen', 'Argon')]
    return "HEOS::" + "&".join(parts + ["Water[%.10f]" % x_water])


def x_water_from_W(W):
    """Fraction molaire d'eau d'un air d'humidité absolue W (kg/kg air sec)."""
    n_w, n_a = W / _M['Water'], 1.0 / M_DRY
    return n_w / (n_w + n_a)


def W_from_x_water(x):
    return x * _M['Water'] / ((1.0 - x) * M_DRY)


def x_water_from_fluid(fluid):
    """Fraction molaire d'eau lue dans la chaîne CoolProp (None si le fluide
    n'est pas un air humide de ce module)."""
    s = str(fluid)
    if 'Water[' not in s or 'Nitrogen[' not in s:
        return None
    return float(s.split('Water[')[1].split(']')[0])


def W_from_fluid(fluid):
    x = x_water_from_fluid(fluid)
    return None if x is None else W_from_x_water(x)


def set_humid_air(port, P, T, RH=None, W=None, F=None):
    """Prépare un port d'air humide à (P, T) et RH (0-1, ASHRAE/HAPropsSI) ou
    W. Rend la chaîne de fluide."""
    if W is None:
        W = HAPropsSI('W', 'T', T, 'P', P, 'R', RH)
    fluid = humid_air_fluid(x_water_from_W(W))
    port.fluid, port.P = fluid, P
    port.h = PropsSI('H', 'P', P, 'T', T, fluid)
    if F is not None:
        port.F = F
    return fluid


def condensate_PT(fluid, m_dot, P, T):
    """Flash pression-température : eau condensée (kg/s) d'un débit massique
    total ``m_dot`` du mélange porté à (P, T). Rend (m_cond, fluide de la
    phase gazeuse, débit gazeux)."""
    x = x_water_from_fluid(fluid)
    if x is None:
        raise ValueError("condensate_PT : fluide d'air humide attendu")
    q = PropsSI('Q', 'T', T, 'P', P, fluid)       # fraction MOLAIRE vapeur
    if not 0.0 <= q < 1.0:                         # gaz seul (ou -1 : monophasique)
        return 0.0, fluid, m_dot
    M_mix = (1.0 - x) * M_DRY + x * _M['Water']
    n_tot = m_dot / M_mix
    n_liq = (1.0 - q) * n_tot                      # liquide = eau (gaz dissous négligés)
    x_gas = (x * n_tot - n_liq) / (q * n_tot)
    m_cond = n_liq * _M['Water']
    return m_cond, humid_air_fluid(x_gas), m_dot - m_cond
