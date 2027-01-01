# -*- coding: utf-8 -*-
"""Vitesse débitante dans une ligne ronde : un seul endroit pour toute la librairie.

Demande de Zoheir (13/12/2026) : les relations vitesse ↔ débit ↔ diamètre et les
vitesses usuelles de dimensionnement étaient écrites trois fois
(`Aeraulic.DuctSizing.velocity`, `PinchAnalysis.HEN.hydraulics.dn_for_velocity`,
`Hydraulic.TAValveOptim.flow_for_velocity`), et la vitesse par fluide du réseau
d'échangeurs ajoutait une troisième table de vitesses à côté de celles des
conduits d'air (`Aeraulic.duct_sizes.RECOMMENDED_VELOCITIES_M_S`) et des lignes
vapeur (`Hydraulic.steam_line_sizing.CRANE_STEAM_SERVICES`). Ces modules
appellent désormais celui-ci ; leurs valeurs sont inchangées au bit près (même
ordre des opérations).

Relations (section ronde A = π·d²/4, débit volumique V̇, débit massique ṁ = ρ·V̇) :

* ``velocity(V̇, d)``                 v = V̇ / (π·d²/4)
* ``diameter_for_velocity(V̇, v)``    d = √(4·(V̇/v)/π)
* ``mass_flow_for_velocity(d, v, ρ)`` ṁ = ρ·v·π·d²/4
* ``governing_diameter(côtés)``       le plus grand d parmi plusieurs (V̇, v) :
  une ligne commune à deux courants est dimensionnée par celui qui demande le
  plus grand diamètre.

Vitesses de dimensionnement par fluide (`STANDARD_VELOCITY_M_S`), valeurs
d'avant-projet à remplacer par la règle de l'exploitant. Chacune est prise DANS
une plage publiée et le test le vérifie :

=========  ========  ===============  ==================================================
Fluide     Retenue   Plage publiée    Source
=========  ========  ===============  ==================================================
water      1 m/s     1 à 3 m/s        Towler & Sinnott 2022, § 20.10 p. 987 (liquides
                                      pompés, non visqueux)
air        20 m/s    15 à 30 m/s      Towler & Sinnott 2022, § 20.10 p. 987 (gaz et
                                      vapeurs)
steam      25 m/s    20,3 à 30,5 m/s  Crane TP-410 p. A-10, service « heating »
                                      (vapeur saturée 0-25 psig, 4 000-6 000 ft/min)
=========  ========  ===============  ==================================================

La vapeur haute pression (> 8 bar) a sa propre plage, 30 à 60 m/s (Towler p. 987),
et les conduits d'air de ventilation les leurs (`duct_sizes.velocity_range`) :
ce ne sont pas des valeurs par défaut, on les demande explicitement.
"""
import math

#: Vitesse de dimensionnement par défaut [m/s] par fluide (voir le tableau).
STANDARD_VELOCITY_M_S = {"water": 1.0, "air": 20.0, "steam": 25.0}

#: Plages publiées [m/s] : (v_min, v_max, clé du registre, page, libellé).
_TOWLER_P = "987"
DESIGN_VELOCITY_RANGES_M_S = {
    "liquid_pumped": (1.0, 3.0, "towler_sinnott_2022", _TOWLER_P,
                      "Liquids, pumped (not viscous)"),
    "gas": (15.0, 30.0, "towler_sinnott_2022", _TOWLER_P, "Gases and vapors"),
    "steam_hp": (30.0, 60.0, "towler_sinnott_2022", _TOWLER_P,
                 "High-pressure steam, >8 bar"),
}

#: Plage publiée qui justifie chaque vitesse par défaut.
_RANGE_OF = {"water": "liquid_pumped", "air": "gas", "steam": "steam_heating"}


class LineVelocityError(ValueError):
    """Débit, diamètre ou vitesse non strictement positif, ou fluide inconnu."""


def velocity(flow_m3_s, d_m):
    """Vitesse débitante [m/s] dans une section ronde de diamètre ``d_m`` [m]."""
    return float(flow_m3_s) / (math.pi * float(d_m) ** 2 / 4.0)


def diameter_for_velocity(flow_m3_s, velocity_m_s):
    """Diamètre intérieur [m] qui donne ``velocity_m_s`` pour le débit [m³/s]."""
    if not (flow_m3_s > 0 and velocity_m_s > 0):
        raise LineVelocityError("débit et vitesse doivent être > 0, reçu V̇=%r v=%r"
                                % (flow_m3_s, velocity_m_s))
    return math.sqrt(4.0 * (flow_m3_s / velocity_m_s) / math.pi)


def mass_flow_for_velocity(d_m, velocity_m_s, rho):
    """Débit massique [kg/s] qui donne ``velocity_m_s`` dans un tube de ``d_m`` [m]."""
    if not (d_m > 0.0 and velocity_m_s > 0.0):
        raise LineVelocityError("diamètre et vitesse > 0 requis, reçu d=%r v=%r"
                                % (d_m, velocity_m_s))
    return rho * velocity_m_s * math.pi * d_m ** 2 / 4.0


def governing_diameter(sides):
    """Diamètre [m] d'une ligne commune : le plus grand de ``(V̇, v)`` par côté.

    ``sides`` : itérable de couples (débit volumique [m³/s], vitesse [m/s]).
    Rend ``(d, indice du côté retenu)``. À vitesse égale, c'est le plus grand débit.
    """
    best = None
    for i, (q, v) in enumerate(sides):
        d = diameter_for_velocity(q, v)
        if best is None or d > best[0]:
            best = (d, i)
    if best is None:
        raise LineVelocityError("governing_diameter : aucun côté")
    return best


def design_velocity_range(kind):
    """Plage publiée (v_min, v_max) [m/s] : clé de `DESIGN_VELOCITY_RANGES_M_S`
    ou ``"steam_heating"`` (Crane TP-410 p. A-10, via `steam_line_sizing`)."""
    from ThermodynamicCycles.References import cite
    if kind == "steam_heating":
        from ThermodynamicCycles.Hydraulic.steam_line_sizing import velocity_range
        cite("crane_tp410", page="A-10")
        return velocity_range("heating")
    if kind not in DESIGN_VELOCITY_RANGES_M_S:
        raise LineVelocityError("plage %r inconnue : %s" % (
            kind, sorted(DESIGN_VELOCITY_RANGES_M_S) + ["steam_heating"]))
    v_min, v_max, key, page, _ = DESIGN_VELOCITY_RANGES_M_S[kind]
    cite(key, chapter=20, page=page)
    return v_min, v_max


def design_velocity(fluid):
    """Vitesse de dimensionnement par défaut [m/s] d'un fluide de
    `STANDARD_VELOCITY_M_S` ; la source de sa plage est citée."""
    if fluid not in STANDARD_VELOCITY_M_S:
        raise LineVelocityError("fluide %r sans vitesse par défaut : %s"
                                % (fluid, sorted(STANDARD_VELOCITY_M_S)))
    design_velocity_range(_RANGE_OF[fluid])
    return STANDARD_VELOCITY_M_S[fluid]
