# -*- coding: utf-8 -*-
"""Dimensionnement d'une ligne de vapeur : plus petit tube normalisé qui
respecte la vitesse admissible du service (et, en option, une perte de
charge linéique maximale).

SOURCES ET DÉLÉGATIONS
----------------------
* Vitesses : Crane TP-410 (éd. 2009), Appendix A, table « Reasonable
  Velocities for Flow of Steam Through Pipe », p. A-10 (registre
  ``crane_tp410``), en ft/min, converties ici (1 ft/min = 0,00508 m/s) :
    - vapeur saturée 0-25 psig, chauffage (lignes courtes) : 4 000-6 000 ;
    - vapeur saturée >= 25 psig, chaufferie, process : 6 000-10 000 ;
    - vapeur surchauffée >= 200 psig, départs chaudière/turbine : 7 000-20 000.
  Le dimensionnement retient la borne HAUTE de la plage (vitesse maximale) ;
  la borne basse est publiée pour information (ligne surdimensionnée).
* Tubes : ``fluids.piping.nearest_pipe`` (ASME B36.10M / B36.19M) -- aucune
  table recopiée.
* Masse volumique : ``ThermoPropsSI`` (CoolProp) ; perte de charge :
  ``Hydraulic.SteamLine`` / ``StraightPipe`` (validé Crane Ex. 7-10).

Le service n'est PAS déduit de la pression : il est choisi par l'utilisateur
(la table croise état, pression et usage). Une pression hors de la colonne
« Pressure (psig) » du service choisi lève ``SteamSizingError``.

VALIDATION (test/Hydraulic/test_dimensionnement_vapeur.py, 2026-12-02)
--------------------------------------------------------------------
* ``nearest_pipe(6", Sch 80)`` : d = 5,762 in contre 5,761 in (Crane, p. B-14 ;
  écart d'arrondi métrique 0,02 %) ;
* Crane Ex. 7-10 (p. 7-6) : la conduite retenue par Crane (6" Sch 80,
  90 000 lb/h, 600 psig, 850 °F) a une vitesse de 10 070 ft/min (masse
  volumique CoolProp, v̄ = 1,216 ft³/lb, table A-18) -- dans la plage
  « surchauffée » de la p. A-10 ; le module retient pour ce service le 5"
  Sch 80 (14 435 ft/min <= 20 000) et, à la limite « process » (10 000), le
  8" (5 749 ft/min ; le 6" dépasse de 0,7 %).
"""
from __future__ import annotations

import logging
import math

from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI

FT_MIN = 0.3048 / 60.0                     # m/s par ft/min
PSI = 6894.757
P_ATM = 101325.0

#: Crane TP-410, p. A-10 : (état, psig min, psig max, usage, v min, v max ft/min)
CRANE_STEAM_SERVICES = {
    'heating': ('saturated', 0.0, 25.0, "Heating (short lines)", 4000.0, 6000.0),
    'process': ('saturated', 25.0, math.inf,
                "Power house equipment, process piping, etc.", 6000.0, 10000.0),
    'superheated': ('superheated', 200.0, math.inf,
                    "Boiler and turbine leads, etc.", 7000.0, 20000.0),
}

#: Tailles nominales parcourues (pouces), de fluids.piping (Sch 40).
_NPS = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0, 8.0, 10.0,
        12.0, 14.0, 16.0, 18.0, 20.0, 24.0)


class SteamSizingError(ValueError):
    """Service inconnu, pression hors du service, ou aucun tube ne convient."""


def velocity_range(service):
    """(v_min, v_max) en m/s du service Crane p. A-10."""
    if service not in CRANE_STEAM_SERVICES:
        raise SteamSizingError("service %r : %s" % (service, sorted(CRANE_STEAM_SERVICES)))
    s = CRANE_STEAM_SERVICES[service]
    return s[4] * FT_MIN, s[5] * FT_MIN


def size_steam_line(fluid, P, h, m_dot, service, schedule='40', dp_max_Pa_m=None,
                    roughness=0.046e-3):
    """Plus petit tube (``schedule``) dont la vitesse <= v_max du service et,
    si ``dp_max_Pa_m`` est donné, dont la perte de charge linéique <= la limite.

    Rend un dict : NPS (in), d_i (m), v (m/s), v_range (m/s), below_range
    (vitesse sous la plage : ligne surdimensionnée), dp_Pa_m (si demandé),
    service, source."""
    from fluids.piping import nearest_pipe
    etat, p_min, p_max = CRANE_STEAM_SERVICES.get(service, (None, None, None))[:3]
    v_min, v_max = velocity_range(service)
    p_g = (P - P_ATM) / PSI
    if not p_min - 1e-9 <= p_g <= p_max:
        raise SteamSizingError("%.1f psig hors du service %r (%g à %g psig, Crane p. A-10)"
                               % (p_g, service, p_min, p_max))
    rho = ThermoPropsSI('D', 'P', P, 'H', h, fluid)
    for nps in _NPS:
        try:
            _, d_i, _, _ = nearest_pipe(NPS=nps, schedule=schedule)
        except Exception:
            logging.getLogger(__name__).info("Erreur contournée : diamètre absent du tableau de choix", exc_info=True)
            continue
        v = m_dot / (rho * math.pi * d_i ** 2 / 4.0)
        if v > v_max:
            continue
        res = dict(NPS=nps, d_i=d_i, v=v, v_range=(v_min, v_max), service=service,
                   schedule=schedule, source="Crane TP-410 (2009) p. A-10",
                   # vitesse sous la plage Crane : ligne surdimensionnee
                   # (typiquement imposee par la limite de perte de charge)
                   below_range=v < v_min)
        if dp_max_Pa_m is not None:
            from ThermodynamicCycles.Hydraulic.SteamLine import line_pressure_drop
            res['dp_Pa_m'] = line_pressure_drop(fluid, P, h, m_dot, d_i, 100.0, roughness) / 100.0
            if res['dp_Pa_m'] > dp_max_Pa_m:
                continue
        return res
    raise SteamSizingError("aucun tube Sch %s jusqu'à 24\" ne respecte les limites" % schedule)
