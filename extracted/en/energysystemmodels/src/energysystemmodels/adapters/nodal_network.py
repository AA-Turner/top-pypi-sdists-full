"""Solveur NODAL pour les scenes PyqtSimulator (phase 2 du backlog solveur).

Traduit un `SystemModel` (scene legacy chargee par `load_legacy_scene`) en
`ThermodynamicCycles.Hydraulic.network.HydraulicNetwork`, le resout par la
formulation nodale (debits de branche + pressions de noeud, Newton), puis
reinjecte les resultats par composant dans un `SolveResult` du backend.

POURQUOI UN SECOND SOLVEUR
--------------------------
`HydraulicSteadyStateSolver` cherche UN debit scalaire entre une source et un
puits (bissection) et ne connait qu'une topologie a deux branches
(1 pompe + 1 te + 2 tuyaux). Toute autre topologie est refusee ou, comme la
scene Bat7 (65 tuyaux, 60 coudes, 9 vannes TA), echoue. Le solveur nodal
resout n'importe quel graphe connexe portant au moins une pression imposee :
plusieurs sources, plusieurs puits, tes en cascade, mailles, boucles fermees.

TRADUCTION
----------
    boundary.source (Pression imposee)  -> noeud a pression fixee (p bar)
    boundary.source (Debit impose)      -> noeud libre avec injection F
    boundary.sink (pimp > 0)            -> noeud a pression fixee
    hydraulic.diverging_tee             -> noeud + TeeElement sur les deux
                                           branches sortantes (Idel'chik 7.18/7.20)
    hydraulic.converging_tee            -> noeud + TeeElement sur les deux
                                           branches entrantes (Idel'chik 7.4)
    hydraulic.manifold                  -> distributeur / collecteur a N
                                           piquages : sous-reseau interne
                                           (troncons + tes) cree par
                                           Hydraulic.Manifold.add_manifold
    port a plusieurs successeurs/       -> noeud (noeud hydraulique legacy)
      predecesseurs
    straight_pipe, curved_bend, edged_bend, sudden_contraction/expansion,
    gradual_contraction/expansion, ta_valve, pump (mode courbe)
                                        -> elements de branche
    instrument.sensor                   -> ignore pour la resolution ; recoit
                                           la pression et le debit du port
                                           qu'il observe
    aeraulic.fan_system_effect          -> ECARTE du reseau (composant
                                           autonome) ; calcule par son kernel,
                                           sa valeur se retranche a la courbe
                                           du ventilateur
    entrance_shaft, ergun_packed_bed, free_discharge, movable_flap,
    rect_butterfly_valve, screen_grid, thick_grid_plate, iris_damper,
    obstruction                         -> elements de branche (les sept
                                           premieres par ModelLossElement : leur
                                           zeta depend du Reynolds)

    hydraulic.pump (Debit impose)       -> noeud de refoulement LIBRE + debit
                                           impose sur la branche d'aspiration ;
                                           la pompe absorbe le dp que l'aval
                                           determine (pdis seulement rapporte)

Limites explicites (levent une erreur, ne devinent pas) : puits sans
pression, pompe imposee sans debit (flow), types inconnus, source sans
pression ni debit. Un seul fluide et une seule temperature par reseau (ceux de la
premiere source) : les proprietes sont evaluees une fois par CoolProp.
"""

from __future__ import annotations

import logging
import math
from collections import defaultdict
from dataclasses import replace

from ThermodynamicCycles.saisie import lire_liste, lire_nombre

from ..results import ComponentResult, SolveRequest, SolveResult, SolveStatus
from ..solver import Solver


TWO_PORT_TYPES = (
    "hydraulic.straight_pipe", "hydraulic.curved_bend", "hydraulic.coil",
    "hydraulic.edged_bend",
    "hydraulic.sudden_contraction", "hydraulic.sudden_expansion",
    "hydraulic.gradual_contraction", "hydraulic.gradual_expansion",
    "hydraulic.ta_valve", "hydraulic.dp_regulator", "hydraulic.pump",
    # Aeraulique : le solveur nodal est agnostique du fluide, seules rho et mu
    # changent. Une gaine est une branche comme une autre (boucle 2026-09-14).
    "aeraulic.straight_pipe", "aeraulic.bend", "aeraulic.tee",
    "aeraulic.damper", "aeraulic.filter",
    "aeraulic.iris_damper", "aeraulic.obstruction",
    # Singularites du 2026-09-14 : leur zeta depend du Reynolds, elles passent
    # par ModelLossElement (modele re-evalue au debit), pas par un zeta fige.
    "hydraulic.entrance_shaft", "hydraulic.ergun_packed_bed",
    "hydraulic.free_discharge", "hydraulic.movable_flap",
    "hydraulic.rect_butterfly_valve", "hydraulic.screen_grid",
    "hydraulic.thick_grid_plate",
    # Robinetterie (crash-test 2026-09-24) : vanne Kv, clapet anti-retour
    # (element directionnel), vannes Crane et orifice (ModelLossElement).
    "hydraulic.general_valve", "hydraulic.check_valve", "hydraulic.orifice",
    "hydraulic.gate_valve", "hydraulic.globe_valve", "hydraulic.ball_valve",
    "hydraulic.butterfly_valve",
    # Equipements d'EPANET (2026-11-09) : vannes de consigne, brise-charge,
    # courbe de perte, emetteur (son port de sortie est un noeud a la
    # pression de rejet, cree d'office -- voir build_network).
    "hydraulic.prv", "hydraulic.psv", "hydraulic.fcv", "hydraulic.pbv",
    "hydraulic.gpv", "hydraulic.emitter",
    # Charge thermique d'un circuit (12/11/2026) : resistance en Kv + chaleur
    # echangee, prise dans le bilan d'enthalpie de `regime_values`.
    "hydraulic.thermal_load",
)
#: Vannes a ouverture : a 0 %, la branche est ISOLEE (debit impose nul) plutot
#: que portee par un zeta infini qui rendrait la jacobienne singuliere.
ISOLATING_TYPES = ("hydraulic.general_valve", "hydraulic.gate_valve",
                   "hydraulic.globe_valve", "hydraulic.ball_valve",
                   "hydraulic.butterfly_valve")
NODE_TYPES = ("boundary.source", "boundary.sink",
              "hydraulic.diverging_tee", "hydraulic.converging_tee",
              "hydraulic.valve_3way", "hydraulic.tank",
              "hydraulic.manifold")
#: Composants qui se calculent HORS reseau : l'effet de systeme degrade la
#: courbe du ventilateur, il n'est pas une branche (2021 SI, ch.21, p.21.12).
#: Les mettre en serie reviendrait a compter leur perte deux fois.
STANDALONE_TYPES = ("aeraulic.fan_system_effect",)

#: Familles de composants de FLUX : un tel composant qui ressort du calcul sans
#: aucune valeur n'a pas été pris dans le réseau résolu (non relié, ou relié à
#: rien de calculable). Il est rendu INVALIDE avec un message, pas valide et
#: vide -- invariant n.2 (2026-11-09). Les nœuds de signal (PID, consigne,
#: afficheur), sans valeur hydraulique par nature, ne sont pas concernés.
FLOW_TYPE_PREFIXES = ("hydraulic.", "aeraulic.", "boundary.", "instrument.")
NOT_IN_NETWORK = ("Non relié au réseau résolu : non calculé (aucune valeur). "
                  "Le reste du réseau, lui, est calculé.")


#: Bilan thermique itere (charges a chute de temperature ou temperature de
#: sortie imposee) : tolerance sur la variation des puissances, passes maximales.
THERMAL_TOL_W = 0.01
THERMAL_MAX_ITER = 2000


def _num(params, key, default=0.0):
    return lire_nombre(params.get(key, default), default, key)


def _num_list(params, key, default):
    return lire_liste(params.get(key, default), key)


def _source_mass_flow(params, rho=1000.0):
    """Debit massique (kg/s) d'une source a debit impose.

    CORRIGE LE 05/12/2026 : un debit volumique etait converti avec 1000 kg/m3
    fixes, alors que le noeud Source (moteur historique, `F_m3h`) prend la masse
    volumique du fluide a (P, T) de la source : 20 m3/h d'eau a 25 degC
    devenaient 5,5556 kg/s au lieu de 5,5390 kg/s (+0,3 %). `rho` est la masse
    volumique CoolProp du fluide a la pression et a la temperature de CETTE
    source (`_source_density`), comme `Source.Object`.
    """
    value = _num(params, "f", 0.0)
    unit = str(params.get("choice_flow_unit", "kg/s")).lower()
    if "kg/h" in unit:
        return value / 3600.0
    if "m³/h" in unit or "m3/h" in unit or "mł/h" in unit:
        return value * rho / 3600.0
    if "m³/s" in unit or "m3/s" in unit or "mł/s" in unit:
        return value * rho
    return value


def _source_density(params, fluid):
    """Masse volumique (kg/m3) CoolProp du fluide a (P, T) de la source."""
    from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
    P = max(1.0e3, _num(params, "p", 1.01325) * 1e5)
    T = _num(params, "t", 15.0) + 273.15
    return ThermoPropsSI("D", "P", P, "T", T, fluid)


def _is_flow_imposed(params):
    value = str(params.get("choice_boundary", params.get("boundary", ""))).lower()
    return ("débit" in value or "debit" in value or "d�bit" in value) and "impos" in value


class NetworkTranslation:
    """Reseau construit + correspondances composant/port -> branche/noeud."""

    def __init__(self, network, element_of, node_of, branch_of_port, port_nodes,
                 sensors, fluid, T_K, composition=None, composition_basis=None,
                 drawoffs=None):
        self.network = network
        # (cid, port) -> debit soutire (kg/s) : sortie laterale d'un te
        # divergent HORS reseau, dont le debit `fs` quitte le reseau au noeud
        # du te. Sans branche, ce port se publiait a 0 kg/s (2026-11-09).
        self.drawoffs = dict(drawoffs or {})
        self.element_of = element_of        # component_id -> (branch, element)
        self.node_of = node_of              # component_id -> node name (noeuds)
        self.branch_of_port = branch_of_port  # (cid, port) -> branch name
        self.port_nodes = port_nodes        # (cid, port) -> node name
        self.sensors = sensors              # sensor_id -> (cid, port) observe
        self.fluid, self.T_K = fluid, T_K
        # Le reseau nodal est MONO-FLUIDE par construction (rho et mu evalues
        # une fois pour toutes) : tous ses ports portent donc la composition de
        # la source. C'est exact tant que les sources s'accordent -- et
        # `build_network` refuse le cas contraire plutot que d'en choisir une.
        self.composition = dict(composition or {})
        self.composition_basis = composition_basis


def _aeraulic_section(p, default_d_mm=200.0):
    """(kwargs de section, diametre hydraulique) pour un composant aeraulique."""
    a_mm, b_mm = _num(p, "amm", 0.0), _num(p, "bmm", 0.0)
    if a_mm > 0 and b_mm > 0:
        a, b = a_mm / 1000.0, b_mm / 1000.0
        return {"a": a, "b": b}, 4.0 * (a * b) / (2.0 * (a + b))
    d = _num(p, "dmm", default_d_mm) / 1000.0
    return {"d": d}, d


def _aeraulic_element(t, p, cid):
    """Composant aeraulique -> element de branche du solveur nodal.

    Les singularites (coude, te, registre, filtre) sont ramenees a un
    LocalLossElement porte par le coefficient que rend leur modele : le
    coefficient vient du catalogue ASHRAE, jamais d'une valeur inventee ici.
    Le filtre, lui, suit une loi constructeur en (Qv/Qv_nom)^n : ce n'est pas
    un zeta, c'est une fonction du debit -- d'ou le FunctionElement.
    """
    from ThermodynamicCycles.Hydraulic.network import (
        DuctElement, FunctionElement, LocalLossElement,
    )
    section, d_hyd = _aeraulic_section(p)

    if t == "aeraulic.straight_pipe":
        return DuctElement(_num(p, "length", 10.0),
                           epsilon=_num(p, "eps", 0.09) / 1000.0,
                           friction_model=p.get("choice_friction", "haaland"),
                           name="gaine %s" % cid, **section)

    if t == "aeraulic.filter":
        section, d_hyd = _aeraulic_section(p, default_d_mm=400.0)
        dp_nom = _num(p, "dpnom", 120.0)
        qv_nom = _num(p, "qvnom", 1000.0)
        expo = _num(p, "expo", 2.0)

        def _dp_filtre(m, rho, mu, _dp=dp_nom, _q=qv_nom, _n=expo):
            if m == 0.0 or _q <= 0:
                return 0.0
            qv_m3h = abs(m) / rho * 3600.0
            return math.copysign(_dp * (qv_m3h / _q) ** _n, m)

        return FunctionElement(_dp_filtre, name="filtre %s" % cid)

    if t == "aeraulic.iris_damper":
        if p.get("choice_law", "kt") == "kt":
            # Loi constructeur Qv[l/s] = Kt.sqrt(dPt[Pa]) : ce n'est pas un
            # zeta (aucune vitesse de reference n'y entre), d'ou la fonction.
            kt = _num(p, "kt", 9.1)
            if kt <= 0:
                raise ValueError("registre iris %s : Kt doit etre > 0" % cid)

            def _dp_iris(m, rho, mu, _kt=kt):
                if m == 0.0:
                    return 0.0
                qv_l_s = abs(m) / rho * 1000.0
                return math.copysign((qv_l_s / _kt) ** 2, m)

            return FunctionElement(_dp_iris, name="iris %s" % cid)
        return LocalLossElement(_num(p, "ximan", 2.0), d_hyd,
                                name="iris %s" % cid)

    zeta = _aeraulic_zeta(t, p)
    return LocalLossElement(zeta, d_hyd, name="%s %s" % (t.split(".")[-1], cid))


def _aeraulic_zeta(t, p):
    """Coefficient de perte singuliere, demande au MODELE aeraulique.

    Le modele est instancie hors reseau, avec une section et un debit
    arbitraires : le coefficient d'un coude, d'un te ou d'un registre ne depend
    que de la geometrie et du partage de debit, pas du debit lui-meme -- c'est
    ce qui autorise a le figer dans un LocalLossElement. Le filtre, lui, depend
    du debit : il passe par FunctionElement, pas par ici.
    """
    from ThermodynamicCycles.Aeraulic import (
        BladeDamper as _Damper, EdgedBend as _Bend, TeeJunction as _Tee,
    )
    section, _ = _aeraulic_section(p)
    if t == "aeraulic.bend":
        m = _Bend()
        m.model = p.get("choice_model", "idelchik")
        m.angle_deg = _num(p, "angle", 90.0)
        if m.model == "ashrae":
            m.ashrae_code = p.get("choice_code", "CD3-1")
            r = _num(p, "rsurd", 0.0)
            if r > 0:
                m.r_over_D = m.r_over_W = r
            hw = _num(p, "hsurw", 0.0)
            if hw > 0:
                m.aspect_ratio = hw
    elif t == "aeraulic.tee":
        m = _Tee()
        m.mode = p.get("choice_mode", "branch")
        m.model = p.get("choice_model", "constant")
        if m.model == "ashrae":
            m.ashrae_code = p.get("choice_code", "SD5-9")
            m.q_ratio_branch = _num(p, "qb", 0.3)
            m.area_ratio_branch = _num(p, "ab", 0.25)
            a_s = _num(p, "asc", 0.0)
            if a_s > 0:
                m.area_ratio_straight = a_s
        if m.model != "ashrae":
            return m.xi_branch if m.mode == "branch" else m.xi_straight
    elif t == "aeraulic.obstruction":
        from ThermodynamicCycles.Aeraulic import Obstruction as _Obstruction
        m = _Obstruction()
        code = p.get("choice_code", "CD6-1")
        m.ashrae_code = code
        m.free_area_ratio = _num(p, "n", 0.5)
        m.area_ratio = _num(p, "a1ao", 0.5)
        if code[1:2] == "R":
            side = _num(p, "dmm", 200.0) / 1000.0
            section = {"a": side, "b": side}
    elif t == "aeraulic.damper":
        m = _Damper()
        code = p.get("choice_code", "CD9-1")
        m.ashrae_code = code
        m.theta_deg = _num(p, "theta", 0.0)
        ratio = _num(p, "dratio", 0.5)
        m.d_ratio = m.aspect_ratio = m.l_over_r = ratio
        if code[1:2] == "R":
            side = _num(p, "dmm", 200.0) / 1000.0
            section = {"a": side, "b": side}
    else:
        raise ValueError("type aeraulique non traduit : %s" % t)

    if "d" in section:
        m.shape, m.d_hyd = "circular", section["d"]
    else:
        m.shape, m.a, m.b = "rectangular", section["a"], section["b"]
    # Etat d'essai : le coefficient est geometrique, ces valeurs n'y entrent pas.
    rho_essai, debit_essai = 1.2, 1.2
    m.rho_override = rho_essai
    m.Inlet.callback = None
    m.Outlet.callback = None
    m.Inlet.fluid, m.Inlet.P, m.Inlet.h = "air", 101325.0, 0.0
    m.Inlet.F = debit_essai
    m.calculate()
    # zeta = dp / (rho.u^2/2) plutot que `C_o` : en mode 'idelchik' le modele ne
    # renseigne PAS `C_o` (il n'y a pas de coefficient de catalogue), et en mode
    # 'constant' le te n'en renseigne pas non plus. La division rend le
    # coefficient effectivement applique, quel que soit le modele.
    pv = 0.5 * m.rho * m.u ** 2
    if pv <= 0:
        raise ValueError("pression dynamique nulle : section ou debit d'essai invalide (%s)" % t)
    return m.delta_P / pv


def valve_opening(params):
    """Ouverture (0..1) d'une vanne de la scene ; 1 si le parametre est absent."""
    return max(0.0, min(1.0, _num(params, "ouverture", 100.0) / 100.0))


def _densite_relative(p):
    """Choix « Densité relative » des noeuds Vanne TA et Vanne generale (VB6) :
    rho1/rho0 applique par defaut, « Non (historique) » = ancien calcul."""
    return p.get("choice_densrel", "Oui") != "Non (historique)"


def _valve_element(t, p, cid):
    """Robinetterie -> element nodal, parametree EXACTEMENT comme le noeud
    graphique (`PyqtSimulator/nodes/<vanne>.py`, evalOperation) : memes cles,
    memes conversions mm -> m, memes libelles de choix. Le modele est
    configure sans `set_opening`, qui lance un calcul sur un port vide."""
    from ThermodynamicCycles.Hydraulic.network import (
        CheckValveElement, ControlValveElement, ModelLossElement,
    )
    if t == "hydraulic.general_valve":
        curve = "linear" if "Lin" in str(p.get("choice_curve", "")) else "equal_percentage"
        return ControlValveElement(_num(p, "kvs", 20.0), max(valve_opening(p), 1e-6),
                                   curve, name="vanne %s" % cid,
                                   densite_relative=_densite_relative(p))
    if t == "hydraulic.check_valve":
        from ThermodynamicCycles.Hydraulic import CheckValve
        m = CheckValve.Object()
        m.d_hyd = _num(p, "d_hyd", 50.0) / 1000.0
        choice = str(p.get("choice_check_type", "Swing"))
        m.check_type = ("tilting" if "Tilting" in choice
                        else "lift" if "Lift" in choice else "swing")
        return CheckValveElement.from_model(m, name="clapet %s" % cid)
    if t == "hydraulic.orifice":
        from ThermodynamicCycles.Hydraulic import Orifice
        m = Orifice.Object()
        m.D1 = _num(p, "d1", 50.0) / 1000.0
        m.d = _num(p, "d", 25.0) / 1000.0
        m.L = _num(p, "l", 2.0) / 1000.0
        choice = str(p.get("choice_orifice_type", "Mince"))
        if "Crane" in choice:
            m.orifice_type, m.Cd = "crane", _num(p, "cd", 0.6094)
        else:
            m.orifice_type = "thin" if "Mince" in choice else "thick"
            m.zeta_model = "legacy" if "historique" in choice else "idelchik"
        return ModelLossElement(m, name="orifice %s" % cid)
    from ThermodynamicCycles.Hydraulic import (
        BallValve, ButterflyValve, GateValve, GlobeValve,
    )
    cls = {"hydraulic.gate_valve": GateValve, "hydraulic.globe_valve": GlobeValve,
           "hydraulic.ball_valve": BallValve, "hydraulic.butterfly_valve": ButterflyValve}[t]
    m = cls.Object()
    m.d_hyd = _num(p, "d_hyd", 50.0) / 1000.0
    m.D_in_pouces = _num(p, "d_in_pouces", 2.0)
    if t == "hydraulic.globe_valve":
        m.config = "straight" if "Droite" in str(p.get("choice_config", "Droite")) else "angle"
    elif t == "hydraulic.butterfly_valve":
        m.center_type = ("eccentric" if "Excentr" in str(p.get("choice_center_type", ""))
                         else "centered")
    else:
        m.bore_type = ("full-bore" if "gral" in str(p.get("choice_bore_type", ""))
                       else "standard")
    # une vanne fermee est traitee par isolement de branche (build_network)
    m.ouverture = max(valve_opening(p), 1e-3)
    return ModelLossElement(m, name="%s %s" % (t.split(".")[-1], cid))


def valve3way_family(params):
    """'mixing' (2 entrees -> 1 sortie : melange, injection) | 'diverting'
    (1 entree -> 2 sorties : repartition / decharge), comme le noeud graphique."""
    m = str(params.get("choice_montage", "mélange")).strip().lower()
    if m.startswith(("répart", "repart", "divert")) or "décharge" in m or "decharge" in m:
        return "diverting"
    return "mixing"


def valve3way_model(params):
    """`Valve3Way.Object` parametre EXACTEMENT comme le noeud graphique
    (`PyqtSimulator/nodes/valve3way.py`, _push_params) : ouverture -> alpha,
    DN -> Kvs (resolve_kvs), caracteristique exacte ou table fabricant."""
    from ThermodynamicCycles.Valve3Way import Valve3Way
    family = valve3way_family(params)
    m = Valve3Way.Object(mode=family)
    m.alpha = max(0.0, min(1.0, _num(params, "opening", 100.0) / 100.0))
    m.rangeability = _num(params, "rangeability", 50.0)
    m.DN = params.get("choice_dn", "DN25")
    m.valve_type = None
    m.Kvs_bypass = None
    m.resolve_kvs()
    vc = params.get("choice_vc", "linear")
    curve = str(params.get("choice_curve", "") or "")
    if curve and not curve.startswith("—") and curve != "-":
        if m.load_characteristic_preset(curve) is None:
            m.valve_characteristic = vc
            m.set_characteristic_table(None)
    else:
        m.valve_characteristic = vc
        m.set_characteristic_table(None)
    return m


#: modes de pompe d'EPANET (noeud pompe, 2026-11-09)
PUMP_POWER_CURVE = "Loi de puissance (1 ou 3 points)"
PUMP_MULTIPOINT = "Courbe multipoint"
PUMP_CONSTANT_POWER = "Puissance constante"


def _epanet_element(t, p, cid, rho):
    """Equipements d'EPANET : vannes de consigne, PBV, GPV, emetteur."""
    from ThermodynamicCycles.Hydraulic.network import (
        ControlledValveElement, EmitterElement, HeadLossCurveElement,
        PressureBreakerElement,
    )
    if t in ("hydraulic.prv", "hydraulic.psv"):
        return ControlledValveElement(t[-3:].upper(), _num(p, "setpoint", 0.0) * 1e5,
                                      _num(p, "kvmax", 0.0), name="%s %s" % (t[-3:], cid))
    if t == "hydraulic.fcv":
        return ControlledValveElement("FCV", _num(p, "setpoint", 0.0) / 3600.0 * rho,
                                      _num(p, "kvmax", 0.0), name="fcv %s" % cid)
    if t == "hydraulic.pbv":
        return PressureBreakerElement(_num(p, "setting", 0.0) * 1e3, _num(p, "kvmax", 0.0),
                                      name="pbv %s" % cid)
    if t == "hydraulic.gpv":
        return HeadLossCurveElement(_num_list(p, "xq", ""), _num_list(p, "yh", ""),
                                    name="gpv %s" % cid)
    if t == "hydraulic.emitter":
        if "orifice" in str(p.get("choice_law", "")).lower():
            return EmitterElement.orifice(_num(p, "area", 0.0) * 1e-6, _num(p, "cd", 0.0),
                                          name="orifice %s" % cid)
        return EmitterElement.k_factor(_num(p, "k", 0.0), _num(p, "gamma", 0.5),
                                       name="emetteur %s" % cid)
    raise ValueError("type de composant non traduit : %s (%s)" % (t, cid))


#: Libelles du choix « Consigne thermique » du noeud Charge thermique
#: (`PyqtSimulator/nodes/thermal_load.py`) -> mode de `HeatExchangeElement`.
THERMAL_LOAD_POWER = "Puissance prélevée (kW)"
THERMAL_LOAD_DELTA_T = "Chute de température (K)"
THERMAL_LOAD_T_OUT = "Température de sortie (°C)"
THERMAL_LOAD_UA = "Émetteur : UA et température ambiante"
THERMAL_LOAD_MODES = (THERMAL_LOAD_POWER, THERMAL_LOAD_DELTA_T, THERMAL_LOAD_T_OUT,
                      THERMAL_LOAD_UA)


def _thermal_load_element(p, cid):
    """Noeud Charge thermique -> `HeatExchangeElement`. Le Kv n'a pas de
    valeur par defaut : c'est la caracteristique du circuit, a renseigner."""
    from ThermodynamicCycles.Hydraulic.network import HeatExchangeElement
    kv = _num(p, "kv", 0.0)
    if not kv > 0.0:
        raise ValueError("charge thermique %s : Kv du circuit à renseigner (> 0)" % cid)
    choice = str(p.get("choice_mode", THERMAL_LOAD_POWER))
    if choice == THERMAL_LOAD_DELTA_T:
        mode, value = "delta_t", _num(p, "dt", 0.0)
    elif choice == THERMAL_LOAD_T_OUT:
        mode, value = "outlet_temperature", _num(p, "tset", 0.0) + 273.15
    elif choice == THERMAL_LOAD_POWER:
        mode, value = "power", _num(p, "power", 0.0) * 1e3
    elif choice == THERMAL_LOAD_UA:
        ua = _num(p, "ua", 0.0) * 1e3
        if not ua > 0.0:
            raise ValueError("charge thermique %s : UA de l'émetteur à renseigner (> 0)" % cid)
        return HeatExchangeElement(kv, "ua", ua, name="charge thermique %s" % cid,
                                   T_ambient=_num(p, "tamb", 20.0) + 273.15)
    else:
        raise ValueError("charge thermique %s : consigne inconnue %r" % (cid, choice))
    return HeatExchangeElement(kv, mode, value, name="charge thermique %s" % cid)


def _element_for(component, gravity, rho=None):
    from ThermodynamicCycles.Hydraulic.network import (
        AreaChangeElement, CoilElement, CurvedBendElement, DpRegulatorElement, EdgedBendElement,
        PipeElement, PumpElement, TAValveElement,
    )
    p = component.parameter_dict()
    t = component.type
    cid = component.id
    if t == "hydraulic.straight_pipe":
        L = _num(p, "length", 10.0)
        alpha = math.radians(_num(p, "alpha", 0.0))
        static = str(p.get("choice_static_head", "No")).strip().lower() in ("yes", "true", "1")
        return PipeElement(L, _num(p, "dmm", 40.0) / 1000.0,
                           _num(p, "rough", 0.0015) * 1e-3,
                           dz=L * math.sin(alpha) if (gravity or static) else 0.0,
                           roughness=p.get("choice_roughness", "Considered"),
                           name="tuyau %s" % cid)
    if t == "hydraulic.curved_bend":
        d = _num(p, "dmm", 40.0) / 1000.0
        r = _num(p, "rmm", 20.0) / 1000.0
        return CurvedBendElement(d, r / d, _num(p, "angle", 90.0),
                                 _num(p, "rough", 0.0015) * 1e-3,
                                 correlation=p.get("choice_correlation", "idelchik"),
                                 name="coude %s" % cid)
    if t == "hydraulic.coil":
        d = _num(p, "dmm", 20.0) / 1000.0
        r = _num(p, "rmm", 100.0) / 1000.0
        spires = _num(p, "turns", 1.0)
        return CoilElement(d, r / d,
                           turns=spires if spires > 0 else None,
                           angle_deg=None if spires > 0 else _num(p, "angle", 360.0),
                           K=_num(p, "rough", 0.0015) * 1e-3,
                           section=p.get("choice_section", "circular"),
                           lambda_source=p.get("choice_lambda_source", "auto"),
                           name="serpentin %s" % cid)
    if t == "hydraulic.edged_bend":
        # Champs du noeud 550 (VB5, 09/12/2026) : zmodel 1 (defaut) = Idel'chik
        # Diagr. 6.7 p. 433, 0 = ancien calcul ; a0b0 > 0 = C1 de la table.
        a0b0 = _num(p, "a0b0", 0.0)
        return EdgedBendElement(_num(p, "dmm", 40.0) / 1000.0,
                                _num(p, "angle", 90.0), name="coude vif %s" % cid,
                                zeta_model=('idelchik_6_7' if _num(p, "zmodel", 1.0) >= 0.5
                                            else 'historique'),
                                a0_over_b0=a0b0 if a0b0 > 0 else None)
    if t == "hydraulic.sudden_contraction":
        return AreaChangeElement(_num(p, "dlarge", 100.0) / 1000.0,
                                 _num(p, "dsmall", 40.0) / 1000.0, "sudden",
                                 name="contraction %s" % cid)
    if t == "hydraulic.sudden_expansion":
        return AreaChangeElement(_num(p, "dsmall", 40.0) / 1000.0,
                                 _num(p, "dlarge", 100.0) / 1000.0, "sudden",
                                 name="elargissement %s" % cid)
    if t == "hydraulic.gradual_contraction":
        return AreaChangeElement(_num(p, "dlarge", 100.0) / 1000.0,
                                 _num(p, "dsmall", 40.0) / 1000.0, "conical",
                                 angle_deg=_num(p, "angle", 30.0),
                                 name="confuseur %s" % cid)
    if t == "hydraulic.gradual_expansion":
        return AreaChangeElement(_num(p, "dsmall", 40.0) / 1000.0,
                                 _num(p, "dlarge", 100.0) / 1000.0, "conical",
                                 angle_deg=_num(p, "angle", 10.0),
                                 name="diffuseur %s" % cid)
    if t == "hydraulic.dp_regulator":
        from ThermodynamicCycles.Hydraulic.DpRegulator import kv_max_of
        return DpRegulatorElement(_num(p, "setpoint", 20.0) * 1e3,
                                  kv_max_of(p.get("choice_dn", "STAP-DN25")),
                                  name="regulateur dp %s" % cid)
    if t == "hydraulic.ta_valve":
        return TAValveElement(p.get("choice_dn", "STAD-DN20"), _num(p, "turns", 2.0),
                              name="vanne TA %s" % cid,
                              densite_relative=_densite_relative(p))
    if t in ("hydraulic.prv", "hydraulic.psv", "hydraulic.fcv", "hydraulic.pbv",
             "hydraulic.gpv", "hydraulic.emitter"):
        return _epanet_element(t, p, cid, rho)
    if t == "hydraulic.thermal_load":
        return _thermal_load_element(p, cid)
    if t == "hydraulic.pump" and p.get("choice_mode") in (
            PUMP_POWER_CURVE, PUMP_MULTIPOINT, PUMP_CONSTANT_POWER):
        from ThermodynamicCycles.Hydraulic.network import (
            ConstantPowerPumpElement, PiecewisePumpElement, PowerCurvePumpElement,
        )
        running = _pump_running(p)
        if p["choice_mode"] == PUMP_CONSTANT_POWER:
            return ConstantPowerPumpElement(_num(p, "power", 0.0) * 1e3,
                                            name="pompe %s" % cid, running=running)
        if _pump_speed(p):
            raise ValueError(
                "pompe %s : la variation de vitesse n'est disponible qu'en mode "
                "« Courbe (3 points) » (mode « %s »)" % (cid, p["choice_mode"]))
        cls = PowerCurvePumpElement if p["choice_mode"] == PUMP_POWER_CURVE else PiecewisePumpElement
        return cls(_num_list(p, "xf", ""), _num_list(p, "yhmt", ""),
                   name="pompe %s" % cid, running=running)
    if t == "hydraulic.pump":
        yeta = _num_list(p, "yeta", "")
        xf = _num_list(p, "xf", "2,15,30")
        running = _pump_running(p)
        # courbe de rendement : ne sert qu'a la PUISSANCE ; invalide (0, > 1,
        # longueur differente), elle est ecartee -> puissance a l'arbre None,
        # visible, plutot que de faire refuser tout le reseau pour elle.
        if len(yeta) != len(xf) or not all(0.0 < e <= 1.0 for e in yeta):
            yeta = None
        return PumpElement(xf, _num_list(p, "yhmt", "44,35,20"), name="pompe %s" % cid,
                           Y_eta=yeta, running=running, **_pump_speed(p),
                           **_pump_electrical(p))
    if t.startswith("aeraulic."):
        return _aeraulic_element(t, p, cid)
    if t in ("hydraulic.general_valve", "hydraulic.check_valve", "hydraulic.orifice",
             "hydraulic.gate_valve", "hydraulic.globe_valve", "hydraulic.ball_valve",
             "hydraulic.butterfly_valve"):
        return _valve_element(t, p, cid)
    from ..kernels.hydraulic import SINGULARITY_SPECS, singularity_model
    if t in SINGULARITY_SPECS:
        # Meme fabrique que le kernel sequentiel : un seul cablage
        # parametres -> modele, donc pas de derive possible entre les solveurs.
        from ThermodynamicCycles.Hydraulic.network import ModelLossElement
        return ModelLossElement(singularity_model(t, p),
                                name="%s %s" % (t.split(".")[-1], cid))
    raise ValueError("type de composant non traduit : %s (%s)" % (t, cid))


def _volume_curve(text):
    """Courbe de volume d'une bache : « niveau:volume, ... » -> [(m, m3)], ou
    None si le champ est vide (section constante)."""
    text = str(text or "").strip()
    if not text:
        return None
    points = []
    for item in text.replace(";", ",").split(","):
        if not item.strip():
            continue
        if ":" not in item:
            raise ValueError("courbe de volume illisible : %r (attendu niveau:volume)" % item)
        h, v = item.split(":", 1)
        points.append((float(h), float(v)))
    return points


def build_network(model, gravity=False):
    """Construit le HydraulicNetwork d'un SystemModel. Rend NetworkTranslation."""
    from ThermodynamicCycles.Hydraulic.network import (
        FunctionElement, HydraulicNetwork, TeeElement,
    )
    comps = {c.id: c for c in model.components
             if not c.type.startswith("instrument")
             and c.type not in STANDALONE_TYPES}
    sensors = {}
    drawoffs = {}                     # (cid, port) -> soutirage kg/s (te lateral hors reseau)
    for k in model.connections:
        tgt = next((c for c in model.components if c.id == k.target.component_id), None)
        if tgt is not None and tgt.type.startswith("instrument"):
            sensors[tgt.id] = (k.source.component_id, k.source.port)
    succ, pred = defaultdict(list), defaultdict(list)
    for k in model.connections:
        if k.source.component_id not in comps or k.target.component_id not in comps:
            continue
        succ[(k.source.component_id, k.source.port)].append((k.target.component_id, k.target.port))
        pred[(k.target.component_id, k.target.port)].append((k.source.component_id, k.source.port))

    # Noeuds de SIGNAL (afficheur, generateur, regulateur...) : leurs liaisons
    # de commande sont deja ecartees par `legacy_scene_to_model` ; un noeud de
    # type non hydraulique SANS aucune liaison de fluide n'appartient donc pas
    # au reseau et n'a rien a y faire (validation des exemples 2026-09-24 :
    # l'afficheur de signal op 920 faisait refuser la scene << Pompe et vanne
    # d'equilibrage >>). Un type inconnu RELIE au fluide reste refuse.
    fluid_linked = set()
    for k in model.connections:
        fluid_linked.add(k.source.component_id)
        fluid_linked.add(k.target.component_id)
    for cid in [cid for cid, c in comps.items()
                if c.type.startswith("legacy.opcode.") and cid not in fluid_linked]:
        del comps[cid]
    for c in comps.values():
        if c.type not in TWO_PORT_TYPES + NODE_TYPES:
            raise ValueError("type de composant non traduit : %s (%s)" % (c.type, c.id))

    def _pump_imposed(c):
        return (c.type == "hydraulic.pump" and "impos" in str(
            c.parameter_dict().get("choice_mode", c.parameter_dict().get("mode", ""))).lower())

    # Pompes a DEBIT IMPOSE : semantique legacy (Pump.Object, F_impose +
    # Pdischarge) = la pompe delivre exactement F a la pression de refoulement
    # Pdis quelle que soit l'aspiration. Traduction nodale : son refoulement
    # est un noeud a pression fixee, la branche qui arrive a son aspiration
    # porte un debit impose (son equation de pression est remplacee).
    imposed_pumps = {c.id: c for c in comps.values() if _pump_imposed(c)}

    sources = [c for c in comps.values() if c.type == "boundary.source"]
    if not sources:
        raise ValueError("aucune source : fluide et temperature indetermines")
    composition, base = _composition_des_sources(sources)
    p0 = sources[0].parameter_dict()
    # Melanges CoolProp (eau glycolee, saumures...) : meme resolution que le
    # noeud Source -> `INCOMP::MEG[0.3]` (2026-09-24).
    from ThermodynamicCycles.FluidPort.coolprop_mixtures import resolve_fluid
    fluids = {resolve_fluid(c.parameter_dict().get("choice_fluid", "water"),
                            c.parameter_dict().get("concentration", ""))
              for c in sources}
    if len(fluids) > 1:
        raise ValueError("sources de fluides differents %s : le reseau nodal est "
                         "mono-fluide (rho et mu evalues une fois)" % sorted(fluids))
    fluid = fluids.pop()
    T_K = _num(p0, "t", 15.0) + 273.15
    P_ref = max(1.0e5, _num(p0, "p", 1.01325) * 1e5)
    net = HydraulicNetwork(fluid=fluid, T_K=T_K, P_ref=P_ref)

    # --- noeuds ---------------------------------------------------------
    node_of, port_nodes = {}, {}
    manifolds = {}                    # component_id -> ManifoldPorts
    for c in comps.values():
        p = c.parameter_dict()
        if c.type == "boundary.source":
            name = "source:%s" % c.id
            if _is_flow_imposed(p):
                net.add_node(name, demand=-_source_mass_flow(p, _source_density(p, fluid)))
            else:
                net.add_node(name, fixed_pressure=_num(p, "p", 1.01325) * 1e5)
            node_of[c.id] = name
            port_nodes[(c.id, "output_0")] = name
        elif c.type == "boundary.sink":
            pimp = _num(p, "pimp", 0.0)
            if pimp <= 0:
                raise ValueError("puits %s sans pression imposee (pimp) : renseigner sa "
                                 "« Pression imposée » (bar, > 0) ; 0 = libre "
                                 "n'est accepté que par le moteur historique" % c.id)
            name = "sink:%s" % c.id
            net.add_node(name, fixed_pressure=pimp * 1e5)
            node_of[c.id] = name
            port_nodes[(c.id, "input_0")] = name
        elif c.type == "hydraulic.tank":
            # bache a niveau variable : noeud a pression P_ciel + rho.g.h
            name = "tank:%s" % c.id
            net.add_tank(name, area=_num(p, "area", 2.0), level=_num(p, "level", 1.5),
                         level_min=_num(p, "level_min", 0.0),
                         level_max=_num(p, "level_max", float("inf")),
                         P_top=_num(p, "ptop", 1.01325) * 1e5,
                         volume_curve=_volume_curve(p.get("volume_curve", "")),
                         can_overflow=str(p.get("choice_overflow", "Non")).strip().lower()
                         in ("oui", "yes", "true", "1"))
            node_of[c.id] = name
            port_nodes[(c.id, "input_0")] = name
            port_nodes[(c.id, "output_0")] = name
        elif c.type == "hydraulic.valve_3way":
            # la voie commune AB est un noeud ; les voies A et B sont des
            # elements poses sur les branches qui y arrivent / en partent
            name = "v3v:%s" % c.id
            net.add_node(name)
            node_of[c.id] = name
            for port in ("input_0", "input_1", "output_0", "output_1"):
                port_nodes[(c.id, port)] = name
        elif c.type == "hydraulic.manifold":
            # Distributeur / collecteur : le sous-reseau interne (troncons du
            # collecteur + un te par piquage) est cree ici ; le reste de la
            # scene se branche sur le raccord principal et sur les piquages.
            from ThermodynamicCycles.Hydraulic.Manifold import (
                add_manifold, spec_from_fields)
            spec = spec_from_fields(p)
            ports = add_manifold(net, "collecteur:%s" % c.id, spec)
            manifolds[c.id] = ports
            node_of[c.id] = ports.feed
            if spec.kind == "distributor":
                port_nodes[(c.id, "input_0")] = ports.feed
                for i, tap in enumerate(ports.taps):
                    port_nodes[(c.id, "output_%d" % i)] = tap
            else:
                port_nodes[(c.id, "output_0")] = ports.feed
                for i, tap in enumerate(ports.taps):
                    port_nodes[(c.id, "input_%d" % i)] = tap
        elif c.type in ("hydraulic.diverging_tee", "hydraulic.converging_tee"):
            name = "tee:%s" % c.id
            net.add_node(name)
            node_of[c.id] = name
            for port in ("input_0", "input_1", "output_0", "output_1"):
                port_nodes[(c.id, port)] = name
    for c in comps.values():
        if c.type == "hydraulic.emitter":
            # rejet a l'atmosphere (ou a la pression saisie) : noeud fixe
            name = "rejet:%s" % c.id
            net.add_node(name, fixed_pressure=_num(c.parameter_dict(), "ptop", 1.01325) * 1e5)
            node_of[c.id] = name
            port_nodes[(c.id, "output_0")] = name
    for c in imposed_pumps.values():
        # Le refoulement est un noeud LIBRE : le debit est impose, la pompe
        # absorbe l'ecart de pression que le reseau aval determine (Pump.Object :
        # << pompe supposee selectionnee pour ce debit >>). `pdis` n'est que
        # rapporte (pdis_requested), pas impose : l'imposer en plus du debit
        # violerait la conservation de la masse au refoulement.
        name = "pumpout:%s" % c.id
        net.add_node(name)
        node_of[c.id] = name
        port_nodes[(c.id, "output_0")] = name
        port_nodes[(c.id, "input_0")] = name     # fin de branche a l'aspiration
    # noeuds hydrauliques implicites (port partage)
    for key, lst in succ.items():
        if len(lst) > 1 and key not in port_nodes:
            name = "port:%s:%s" % key
            net.add_node(name)
            port_nodes[key] = name
    for key, lst in pred.items():
        if len(lst) > 1 and key not in port_nodes:
            name = "port:%s:%s" % key
            net.add_node(name)
            port_nodes[key] = name

    # --- branches : marche depuis chaque port de noeud sortant --------------
    element_of, branch_of_port = {}, {}
    branches = []          # (name, from_node, to_node, elements, first_cid, last_cid)
    visited_first = set()

    def out_ports_of_node(cid):
        c = comps[cid]
        if c.type == "boundary.source" or cid in imposed_pumps:
            return ["output_0"]
        if c.type == "hydraulic.diverging_tee":
            return ["output_0", "output_1"]
        if c.type == "hydraulic.converging_tee":
            return ["output_0"]
        if c.type == "hydraulic.manifold":
            ports = manifolds[cid]
            if ports.spec.kind == "distributor":
                return ["output_%d" % i for i in range(ports.spec.n)]
            return ["output_0"]
        if c.type == "hydraulic.tank":
            return ["output_0"]
        if c.type == "hydraulic.valve_3way":
            return (["output_0", "output_1"]
                    if valve3way_family(c.parameter_dict()) == "diverting" else ["output_0"])
        return []

    starts = []
    for cid in comps:
        for port in out_ports_of_node(cid):
            starts.append((cid, port))
    for key, name in port_nodes.items():
        cid, port = key
        if comps[cid].type in TWO_PORT_TYPES and port.startswith("output"):
            starts.append(key)

    for start in starts:
        from_node = port_nodes[start]
        for (tid, tport) in succ.get(start, []):
            if (tid, tport) in visited_first:
                continue
            visited_first.add((tid, tport))
            elements, cur, cur_port = [], tid, tport
            first_cid = tid
            to_node = None
            fixed_flow = None
            while True:
                c = comps[cur]
                if (cur, cur_port) in port_nodes and c.type in NODE_TYPES:
                    to_node = port_nodes[(cur, cur_port)]
                    break
                if cur in imposed_pumps and cur_port == "input_0":
                    to_node = port_nodes[(cur, cur_port)]
                    pp = comps[cur].parameter_dict()
                    fixed_flow = _num(pp, "flow", 0.0)
                    if fixed_flow <= 0:
                        raise ValueError("pompe %s a debit impose sans debit (flow)" % cur)
                    break
                if (cur, cur_port) in port_nodes:   # noeud de port en entree
                    to_node = port_nodes[(cur, cur_port)]
                    break
                if c.type not in TWO_PORT_TYPES:
                    raise ValueError("composant %s (%s) atteint hors noeud" % (cur, c.type))
                el = _element_for(c, gravity, rho=net.rho)
                elements.append((cur, el))
                out_key = (cur, "output_0")
                if out_key in port_nodes:           # noeud de port en sortie
                    to_node = port_nodes[out_key]
                    break
                nxt = succ.get(out_key, [])
                if len(nxt) != 1:
                    raise ValueError("port %s sans successeur unique" % (out_key,))
                cur, cur_port = nxt[0]
            if to_node is None:
                raise ValueError("branche sans noeud d'arrivee depuis %s" % (start,))
            bname = "b%d:%s" % (len(branches) + 1, first_cid)
            branches.append([bname, from_node, to_node, elements, start, (cur, cur_port),
                             fixed_flow])

    # --- elements de te (couples aux debits des branches voisines) ---------
    by_end = defaultdict(list)     # (cid, port) d'arrivee -> branche
    by_start = {}                  # (cid, port) de depart -> branche
    for b in branches:
        by_end[b[5]].append(b[0])
        by_start[b[4]] = b[0]
    for c in comps.values():
        p = c.parameter_dict()
        d = _num(p, "dmm", 40.0) / 1000.0
        dsmm = _num(p, "dsmm", 0.0)
        d_side = dsmm / 1000.0 if dsmm > 0 else None
        alpha = _num(p, "angle", 90.0)
        corr = p.get("choice_correlation", "idelchik")
        if c.type == "hydraulic.diverging_tee":
            b_in = by_end.get((c.id, "input_0"), [None])[0]
            b_st = by_start.get((c.id, "output_0"))
            b_s = by_start.get((c.id, "output_1"))
            if b_st is None:
                raise ValueError("te divergent %s : passage droit non connecte -- le "
                                 "relier à la suite du réseau (une Sortie à "
                                 "pression imposée suffit) ; un capteur n'est "
                                 "pas un exutoire" % c.id)
            side_flow = None
            if b_s is None:
                # Branche laterale hors reseau (rien de connecte, ou un simple
                # capteur) : le legacy impose son debit `fs`. Ce debit QUITTE le
                # reseau au noeud du te -> soutirage, et le coefficient du te
                # est evalue avec ce debit lateral constant.
                side_flow = _num(p, "fs", 0.0)
                net.nodes[node_of[c.id]].demand += side_flow
                drawoffs[(c.id, "output_1")] = side_flow
            for b in branches:
                if b[0] == b_st:
                    b[3].insert(0, (c.id, TeeElement("diverging_straight", d, b_in, b_s,
                                                     d_side, alpha, corr, straight=b_st,
                                                     side_flow=side_flow)))
                if b_s is not None and b[0] == b_s:
                    b[3].insert(0, (c.id, TeeElement("diverging_side", d, b_in, b_s,
                                                     d_side, alpha, corr, straight=b_st)))
        elif c.type == "hydraulic.converging_tee":
            b_st = by_end.get((c.id, "input_0"), [None])[0]
            b_s = by_end.get((c.id, "input_1"), [None])[0]
            b_out = by_start.get((c.id, "output_0"))
            if b_st is None or b_s is None:
                raise ValueError("te convergent %s : deux entrees requises" % c.id)
            for b in branches:
                if b[0] == b_st:
                    b[3].append((c.id, TeeElement("converging_straight", d, b_out, b_s,
                                                  d_side, alpha, corr, straight=b_st)))
                if b[0] == b_s:
                    b[3].append((c.id, TeeElement("converging_side", d, b_out, b_s,
                                                  d_side, alpha, corr, straight=b_st)))

    # --- vannes 3 voies : une voie par branche ------------------------------
    closed_ways = set()
    for c in comps.values():
        if c.type != "hydraulic.valve_3way":
            continue
        from ThermodynamicCycles.Hydraulic.network import ThreeWayValveElement
        p = c.parameter_dict()
        valve = valve3way_model(p)
        ways = ThreeWayValveElement.pair(valve, name="V3V %s" % c.id)
        if valve3way_family(p) == "mixing":
            ends = {"input_0": ways[0], "input_1": ways[1]}
            for port, el in ends.items():
                b_names = by_end.get((c.id, port), [])
                if not b_names:
                    raise ValueError("vanne 3 voies %s : entree %s non connectee" % (c.id, port))
                for b in branches:
                    if b[0] == b_names[0]:
                        b[3].append((c.id, el))
                        if el.closed:
                            closed_ways.add(b[0])
        else:
            for port, el in (("output_0", ways[0]), ("output_1", ways[1])):
                b_name = by_start.get((c.id, port))
                if b_name is None:
                    raise ValueError("vanne 3 voies %s : sortie %s non connectee" % (c.id, port))
                for b in branches:
                    if b[0] == b_name:
                        b[3].insert(0, (c.id, el))
                        if el.closed:
                            closed_ways.add(b[0])

    for bname, from_node, to_node, elements, start, end, fixed_flow in branches:
        if bname in closed_ways:
            # voie fermee (Kv plancher du modele) : isolement exact
            if fixed_flow not in (None, 0.0):
                raise ValueError("branche %s : voie de vanne 3 voies fermee en serie avec "
                                 "une pompe a debit impose" % bname)
            fixed_flow = 0.0
        if not elements:
            elements.append((None, FunctionElement(lambda m, rho, mu: 0.0, "liaison")))
        # Regulateur de dp a prise deportee : `circuit_end` nomme (par son
        # titre) le noeud qui FERME le circuit regule ; la grandeur reglee est
        # p(arrivee de la branche) - p(ce noeud). Vide : reste de branche.
        for cid, el in elements:
            if cid is None or comps[cid].type != "hydraulic.dp_regulator":
                continue
            end_title = str(comps[cid].parameter_dict().get("circuit_end", "") or "").strip()
            if not end_title:
                continue
            matches = [k for k, c in comps.items()
                       if str(dict(c.metadata or {}).get("title", "")).strip() == end_title]
            if len(matches) != 1:
                raise ValueError("regulateur %s : fin de circuit %r introuvable ou ambigue "
                                 "(%d noeuds portent ce titre)" % (cid, end_title, len(matches)))
            if matches[0] not in node_of:
                raise ValueError("regulateur %s : %r n'est pas un noeud du reseau (te, "
                                 "source, puits)" % (cid, end_title))
            el.sensed = (to_node, node_of[matches[0]])
            if el.sensed[0] == el.sensed[1]:
                raise ValueError("regulateur %s : la fin de circuit est le noeud "
                                 "d'arrivee de sa propre branche" % cid)
        # Vanne fermee (ouverture 0 %) : branche ISOLEE -- debit impose nul.
        closed = [cid for cid, _ in elements
                  if cid is not None and comps[cid].type in ISOLATING_TYPES
                  and valve_opening(comps[cid].parameter_dict()) <= 0.0]
        if closed:
            if fixed_flow not in (None, 0.0):
                raise ValueError("branche %s : vanne fermee %s en serie avec une pompe a "
                                 "debit impose" % (bname, closed))
            fixed_flow = 0.0
        net.add_branch(bname, from_node, to_node, [el for _, el in elements],
                       fixed_flow=fixed_flow)
        for cid, el in elements:
            if cid is not None and comps[cid].type in TWO_PORT_TYPES:
                element_of[cid] = (bname, el)
                branch_of_port[(cid, "input_0")] = bname
                branch_of_port[(cid, "output_0")] = bname
        branch_of_port[start] = branch_of_port.get(start, bname)
        branch_of_port[end] = branch_of_port.get(end, bname)

    tr = NetworkTranslation(net, element_of, node_of, branch_of_port,
                            port_nodes, sensors, fluid, T_K,
                            composition=composition, composition_basis=base,
                            drawoffs=drawoffs)
    tr.manifolds = manifolds
    return tr


def _composition_des_sources(sources):
    """Composition commune des sources, ou refus si elles divergent.

    Le solveur nodal evalue rho et mu UNE FOIS pour tout le reseau : il est
    mono-fluide par construction. Deux sources de compositions differentes
    violent cette hypothese, et le resultat serait faux sans le dire -- le
    melange des especes n'etant nulle part calcule. On refuse donc, au lieu de
    retenir la composition de la premiere source comme le faisait `Mixer`
    avant l'it. 20.
    """
    portees = []
    for source in sources:
        p = source.parameter_dict()
        brut = p.get('composition')
        if not brut:
            continue
        if isinstance(brut, str):
            try:
                paires = [morceau.split(':') for morceau in brut.split(',') if morceau.strip()]
                brut = {cle.strip(): float(valeur) for cle, valeur in paires}
            except (ValueError, AttributeError):
                raise ValueError(
                    'source %s : composition illisible %r (attendu "espece:fraction, ...")' % (source.id, p.get('composition')))
        base = p.get('composition_basis')
        if base not in ('mole', 'mass'):
            raise ValueError(
                "source %s : composition sans base declaree ('mole' ou 'mass'). "
                'Un melange gazeux se donne en mol%%, un liquide en wt%% '
                '(Seader 2011, 1.7.2).' % source.id)
        portees.append((source.id, dict(brut), base))
    if not portees:
        return None, None
    reference_id, reference, base = portees[0]
    for identifiant, composition, base_i in portees[1:]:
        if base_i != base or composition != reference:
            raise ValueError(
                'sources %s et %s de compositions differentes : le solveur '
                'NODAL est mono-fluide (rho et mu evalues une fois pour tout le '
                'reseau) et ne calcule aucun melange. Utiliser un melangeur en '
                'amont, ou le solveur sequentiel.' % (reference_id, identifiant))
    return reference, base


def _drawoff_warnings(model, tr):
    """Avertissements : té divergent dont la sortie latérale est HORS réseau.

    Le débit `fs` du nœud y quitte le réseau (convention historique, utile
    pour un soutirage mesuré par un capteur). Constat du 2026-11-09 : dans
    « Bâtiment 7 », une sortie latérale laissée NON CONNECTÉE soutirait ainsi
    la valeur par défaut du champ (0,1 kg/s, 31 % du débit de la ligne) sans
    rien dire. La convention reste ; elle est désormais affichée.
    """
    titles = {c.id: dict(c.metadata).get("title") or c.id for c in model.components}
    out = []
    for (cid, port), q in sorted(getattr(tr, "drawoffs", {}).items()):
        if q:
            out.append("té divergent « %s » : sortie latérale hors réseau, soutirage "
                       "imposé fs = %.4g kg/s (champ « Débit branche side ») -- "
                       "connecter la branche, ou mettre fs = 0 pour une sortie fermée"
                       % (titles.get(cid, cid), q))
    return tuple(out)


def port_pressure_flow(tr, res):
    """{(composant, port): (pression Pa, debit massique kg/s)} d'un regime
    resolu : pressions apres chaque element le long de sa branche, et pression
    des noeuds pour les ports qui y aboutissent. Commun au solveur et aux
    mesures des regulateurs (simulation temporelle)."""
    net = tr.network
    port_state = {}
    for bname in net.branches:
        br = net.branches[bname]
        m = res.flows[bname]
        p = res.pressures[br.from_node]
        profile = net.pressure_profile(res, bname)
        i = 0
        for cid, el in _elements_with_ids(tr, bname):
            p_in = p
            p = profile[i][1]
            i += 1
            if cid is not None and cid in tr.element_of:
                port_state[(cid, "input_0")] = (p_in, m)
                port_state[(cid, "output_0")] = (p, m)
    drawoffs = getattr(tr, "drawoffs", {})
    for key, node in tr.port_nodes.items():
        b = tr.branch_of_port.get(key)
        m = res.flows[b] if b else drawoffs.get(key, 0.0)
        port_state.setdefault(key, (res.pressures[node], m))
    return port_state


def regime_values(model, tr, res):
    """Grandeurs de chaque composant de la scene dans un regime resolu
    ({component_id: dict}) et etats des ports de sortie (format IHM).
    Commun au solveur permanent et a l'historique de la simulation
    temporelle : UNE definition des resultats par composant."""
    net = tr.network
    port_state = port_pressure_flow(tr, res)    # (cid, port) -> (P, m)

    # Enthalpies : sources a T fixee -> melange aux noeuds -> branches
    # isenthalpiques (post-traitement lineaire a debits connus).
    from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
    fixed_h = {}
    for c in model.components:
        if c.type == "boundary.source":
            p = c.parameter_dict()
            T = _num(p, "t", 15.0) + 273.15
            P = max(1.0e5, _num(p, "p", 1.01325) * 1e5)
            try:
                fixed_h[tr.node_of[c.id]] = ThermoPropsSI("H", "P", P, "T", T, tr.fluid)
            except Exception:
                logging.getLogger(__name__).info("Erreur contournée : source : enthalpie non calculée, température d'entrée non transmise au réseau", exc_info=True)
    # Travail des pompes (corrige le 10/11/2026) : une pompe est adiabatique
    # mais recoit du TRAVAIL, h_sortie = h_entree + W_arbre / m (premier
    # principe, regime permanent). Les branches restaient isenthalpiques : sur
    # les exemples, l'entropie du fluide BAISSAIT a la traversee de la pompe
    # (-1 J/kg/K), ce que le second principe interdit. Le frottement des
    # tuyaux, lui, reste isenthalpique a juste titre (aucun travail, aucune
    # chaleur echangee). Puissance d'arbre si le rendement est connu ; sinon la
    # puissance HYDRAULIQUE, qui est le minimum (pompe parfaite) -- jamais 0.
    # Le travail est cumule ELEMENT PAR ELEMENT le long de la branche : deux
    # pompes en serie dans une meme branche ne voient chacune que le leur.
    #
    # Charges thermiques (12/11/2026) : un `HeatExchangeElement` cede ou recoit
    # de la chaleur. A puissance imposee, le bilan reste lineaire (une passe).
    # A chute de temperature ou temperature de sortie imposee, la chaleur
    # depend de l'enthalpie d'entree : substitutions successives, convergence
    # MESUREE (variation maximale des puissances entre deux passes, en W) et
    # publiee dans `tr.thermal_balance` -- jamais supposee.
    from ThermodynamicCycles.Hydraulic.network import HeatExchangeElement, PumpElement

    def _steps(h_known):
        """Chaleur recue par le fluide, element par element, dans le sens
        EFFECTIF du debit. Rend ({branche: W}, {branche: (m, pas, inverse)},
        {cid: W})."""
        heat, cum, loads = {}, {}, {}
        for bname in net.branches:
            m = res.flows[bname]
            els = _elements_with_ids(tr, bname)
            has_load = any(isinstance(el, HeatExchangeElement) for _c, el in els)
            if m == 0.0 or (m < 0.0 and not has_load):
                continue
            br = net.branches[bname]
            inverse = m < 0.0
            if inverse:
                els = els[::-1]
            h_up = (h_known or {}).get(br.to_node if inverse else br.from_node)
            total, pas = 0.0, []
            for cid, el in els:
                avant = total
                if isinstance(el, PumpElement) and el.running and not inverse:
                    W = el.shaft_power_W
                    if W is None:
                        W = el.hydraulic_power_W
                    total += float(W or 0.0)
                elif isinstance(el, HeatExchangeElement):
                    q = None
                    if not el.state_dependent:
                        q = el.heat_to_fluid_W(abs(m), None, None, tr.fluid)
                    elif h_up is not None:
                        P_in = port_state[(cid, "output_0" if inverse else "input_0")][0]
                        P_out = port_state[(cid, "input_0" if inverse else "output_0")][0]
                        q = el.heat_to_fluid_W(abs(m), h_up + avant / abs(m),
                                               max(P_in, 1.0e3), tr.fluid,
                                               P_out=max(P_out, 1.0e3))
                    if q is not None:
                        total += q
                        loads[cid] = q
                pas.append((cid, avant, total))
            if total or has_load:
                heat[bname] = total
                cum[bname] = (abs(m), pas, inverse)
        return heat, cum, loads

    iterated = any(isinstance(el, HeatExchangeElement) and el.state_dependent
                   for br in net.branches.values() for el in br.elements)
    thermal = {"iterations": 0, "converged": None, "delta_W": None, "error": None}
    pump_heat, cumul, load_heat = _steps(None)
    h_nodes, h_out = {}, {}
    try:
        h_nodes, h_out = net.propagate_enthalpy(res, fixed_h, branch_heat=pump_heat)
        thermal["iterations"] = 1
        if iterated:
            delta = None
            for it in range(2, THERMAL_MAX_ITER + 2):
                heat_new, cumul, loads_new = _steps(h_nodes)
                delta = max([abs(loads_new[c] - load_heat.get(c, 0.0)) for c in loads_new]
                            or [0.0])
                pump_heat, load_heat = heat_new, loads_new
                h_nodes, h_out = net.propagate_enthalpy(res, fixed_h, branch_heat=pump_heat)
                thermal["iterations"] = it
                if delta < THERMAL_TOL_W:
                    break
            thermal["delta_W"] = delta
            thermal["converged"] = bool(delta is not None and delta < THERMAL_TOL_W)
    except Exception as exc:
        h_nodes, h_out = {}, {}
        thermal["error"] = str(exc)
    tr.thermal_balance = thermal
    h_element = {}
    for bname, (m, pas, inverse) in cumul.items():
        br = net.branches[bname]
        h_amont = h_nodes.get(br.to_node if inverse else br.from_node)
        if h_amont is None:
            continue
        entree, sortie = ("output_0", "input_0") if inverse else ("input_0", "output_0")
        for cid, avant, apres in pas:
            if cid is not None:
                h_element[(cid, entree)] = h_amont + avant / m
                h_element[(cid, sortie)] = h_amont + apres / m
    h_default = next(iter(fixed_h.values()), 0.0)

    def enthalpy_at(key):
        if key in h_element and key not in tr.port_nodes:
            return h_element[key]
        b = tr.branch_of_port.get(key)
        if key in tr.port_nodes:
            return h_nodes.get(tr.port_nodes[key], h_out.get(b, h_default))
        return h_out.get(b, h_default)

    # port_states : format consomme par l'UI (calc_sub_window._applyBackendResult)
    port_states = {}
    for (cid, port), (P, m) in port_state.items():
        if not port.startswith("output"):
            continue
        h = enthalpy_at((cid, port))
        try:
            T = ThermoPropsSI("T", "P", max(P, 1.0e3), "H", h, tr.fluid)
        except Exception:
            T = None
        port_states["%s.%s" % (cid, port)] = {
            "fluid": tr.fluid, "mass_flow": m, "pressure": P,
            "enthalpy": h, "temperature": T,
            "composition": dict(tr.composition) if tr.composition else {},
            "composition_basis": tr.composition_basis,
        }

    def temperature_at(P, h):
        if h is None or h != h:          # NaN : noeud stagnant, temperature indeterminee
            return None
        try:
            return ThermoPropsSI("T", "P", max(P, 1.0e3), "H", h, tr.fluid)
        except Exception:
            return None

    values_of = {}
    for c in model.components:
        values = {}
        if c.type.startswith("instrument"):
            obs = tr.sensors.get(c.id)
            if obs in port_state:
                P, m = port_state[obs]
                values = {"pressure": P, "pressure_bar": P / 1e5, "mass_flow": m,
                          "volume_flow": m / net.rho * 3600.0,
                          "observed_port": "%s:%s" % obs}
                # mesure au sens du capteur (unite, type) via le kernel existant
                try:
                    from ..kernels.base import HydraulicState
                    from ..kernels.hydraulic import SensorKernel
                    st = HydraulicState(tr.fluid, m, P, enthalpy_at(obs), None)
                    values.update(SensorKernel().evaluate(c, {"input_0": st}).value_dict())
                except Exception:
                    logging.getLogger(__name__).info("Erreur contournée : capteur : mesure non calculée", exc_info=True)
        elif c.type in STANDALONE_TYPES:
            # Hors reseau : son kernel le calcule seul, sa valeur se
            # retranche a la courbe du ventilateur (elle ne s'ajoute PAS
            # aux pertes de gaines).
            try:
                from ..kernels.hydraulic import default_hydraulic_registry
                values = default_hydraulic_registry().get(c.type).evaluate(
                    c, {}).value_dict()
            except Exception as exc:
                values = {"error": str(exc)}
        elif c.id in tr.element_of:
            bname, el = tr.element_of[c.id]
            P_in, m = port_state[(c.id, "input_0")]
            P_out, _ = port_state[(c.id, "output_0")]
            values = {"branch": bname, "mass_flow": m, "pressure_in": P_in,
                      "pressure_out": P_out, "delta_p": P_in - P_out}
            if getattr(el, "blocks_reverse_flow", None) is not None:
                # vanne de consigne (2026-11-09) : fermee par l'ensemble actif ?
                values["closed"] = bool(getattr(el, "closed", False))
            if c.type in ("hydraulic.prv", "hydraulic.psv", "hydraulic.fcv",
                          "hydraulic.pbv", "hydraulic.gpv", "hydraulic.emitter"):
                values["flow_m3h"] = m / net.rho * 3600.0
            if c.type == "hydraulic.ta_valve" and hasattr(el, "turns_table"):
                # Vanne TA (12/11/2026) : en nodal son noeud n'affichait ni
                # debit ni Kv (« - ») -- le debit du circuit ne se lisait que
                # sur ses voisins.
                table = el.turns_table()
                values.update({"ta_flow_m3h": m / net.rho * 3600.0, "ta_kv": el.Kv,
                               "ta_turns_min": table[0][0], "ta_turns_max": table[-1][0]})
            if hasattr(el, "Kv_effective") and hasattr(el, "opening"):
                values.update({"opening": el.opening, "kv_effective": el.Kv_effective})
            if hasattr(el, "regulating") and hasattr(el, "setpoint"):
                values.update({"regulating": el.regulating, "dp_open": el.dp_open,
                               "kv_max": el.kv_max, "setpoint": el.setpoint})
            if hasattr(el, "head_m"):
                values.update({"head": el.head_m, "volume_flow_m3h": el.Q_m3h,
                               "extrapolated": el.extrapolated,
                               "speed_ratio": getattr(el, "speed_ratio", 1.0),
                               "variable_speed": bool(getattr(el, "variable_speed", False)),
                               "hydraulic_power": m / net.rho * (P_out - P_in),
                               # puissance A L'ARBRE (None sans courbe de
                               # rendement exploitable) -- c'est elle que le
                               # noeud Pompe affiche (10/11/2026)
                               "shaft_power": getattr(el, "shaft_power_W", None),
                               # rendement au point de fonctionnement (None sans
                               # courbe exploitable) : le noeud affichait « - »
                               # alors que la puissance a l'arbre en derivait
                               "efficiency": getattr(el, "eta", None),
                               "electrical_power": getattr(el, "electrical_power_W", None),
                               "eta_basis": getattr(el, "eta_basis", "shaft")})
            if isinstance(el, HeatExchangeElement):
                h_a = h_element.get((c.id, "input_0"))
                h_b = h_element.get((c.id, "output_0"))
                P_a, P_b = P_in, P_out
                if m < 0.0:                       # debit inverse : entree = output_0
                    h_a, h_b, P_a, P_b = h_b, h_a, P_b, P_a
                q = load_heat.get(c.id)
                values.update({
                    "flow_m3h": m / net.rho * 3600.0,
                    # puissance CEDEE par le fluide (W, > 0 = charge)
                    "heat_power": None if q is None or not h_nodes else -q,
                    "temperature_in": None if h_a is None else temperature_at(P_a, h_a),
                    "temperature_out": None if h_b is None else temperature_at(P_b, h_b),
                })
            if hasattr(el, "reynolds"):
                ctx_flows = res.flows
                from ThermodynamicCycles.Hydraulic.network import FlowContext
                ctx = FlowContext(net.rho, net.mu, ctx_flows)
                values.update({"reynolds": el.reynolds(m, ctx),
                               "velocity": el.velocity(m, ctx)})
        elif c.id in tr.node_of:
            node = tr.node_of[c.id]
            values = {"node": node, "pressure": res.pressures[node]}
            if c.type == "hydraulic.diverging_tee":
                side_b = tr.branch_of_port.get((c.id, "output_1"))
                values.update({
                    "flow_straight": res.flows[tr.branch_of_port[(c.id, "output_0")]],
                    "flow_side": (res.flows[side_b] if side_b
                                  else _num(c.parameter_dict(), "fs", 0.0)),
                    "mass_flow": res.flows[tr.branch_of_port[(c.id, "input_0")]]
                    if (c.id, "input_0") in tr.branch_of_port else None,
                })
            elif c.type == "hydraulic.manifold":
                from ThermodynamicCycles.Hydraulic.Manifold import manifold_summary
                ports = getattr(tr, "manifolds", {})[c.id]
                values.update(manifold_summary(ports.spec, ports, res))
                # Bilan thermique (12/11/2026) : temperature de l'eau a chaque
                # piquage et au raccord principal. Dans un distributeur, celle
                # d'un piquage est la temperature de DEPART du circuit branche.
                values["tap_temperatures"] = [
                    None if t not in h_nodes else temperature_at(res.pressures[t], h_nodes[t])
                    for t in ports.taps]
                values["temperature"] = (
                    None if ports.feed not in h_nodes
                    else temperature_at(res.pressures[ports.feed], h_nodes[ports.feed]))
                values["temperature_degC"] = (None if values["temperature"] is None
                                              else values["temperature"] - 273.15)
            elif c.type == "hydraulic.converging_tee":
                values.update({
                    "flow_straight": res.flows[tr.branch_of_port[(c.id, "input_0")]],
                    "flow_side": res.flows[tr.branch_of_port[(c.id, "input_1")]],
                    "mass_flow": res.flows[tr.branch_of_port[(c.id, "output_0")]],
                })
            elif c.type == "hydraulic.tank":
                bal = net.node_balance(res)
                tank = net.tanks[node]
                values.update({"level": tank.level,
                               "net_inflow_m3h": bal[node] / net.rho * 3600.0,
                               "mass_flow": bal[node]})
            elif c.type == "hydraulic.valve_3way":
                from ThermodynamicCycles.Hydraulic.network import ThreeWayValveElement
                ways = {}
                for bname, br in net.branches.items():
                    for el in br.elements:
                        if (isinstance(el, ThreeWayValveElement)
                                and el.name.startswith("V3V %s " % c.id)):
                            ways[el.way] = (bname, el)
                values.update({
                    "alpha": ways["direct"][1].alpha,
                    "kv_direct": ways["direct"][1].Kv,
                    "kv_bypass": ways["bypass"][1].Kv,
                    "flow_direct": res.flows[ways["direct"][0]],
                    "flow_bypass": res.flows[ways["bypass"][0]],
                    "mass_flow": res.flows[ways["direct"][0]] + res.flows[ways["bypass"][0]],
                })
            elif c.type == "hydraulic.pump":
                b_in = tr.branch_of_port.get((c.id, "input_0"))
                b_out = tr.branch_of_port.get((c.id, "output_0"))
                m = res.flows[b_in] if b_in else (res.flows[b_out] if b_out else 0.0)
                p_in = (net.pressure_profile(res, b_in)[-1][1] if b_in
                        else res.pressures[node])
                values.update({"mass_flow": m, "pressure_in": p_in,
                               "pressure_out": res.pressures[node],
                               "delta_p": res.pressures[node] - p_in,
                               "head": (res.pressures[node] - p_in) / (net.rho * 9.80665),
                               "volume_flow_m3h": m / net.rho * 3600.0,
                               "imposed_flow": True,
                               "pdis_requested": _num(c.parameter_dict(), "pdis", 0.0) * 1e5})
            else:
                port = "output_0" if c.type == "boundary.source" else "input_0"
                b = tr.branch_of_port.get((c.id, port))
                values["mass_flow"] = res.flows[b] if b else 0.0
                values["pressure_in"] = res.pressures[node]
                values["boundary_pressure_residual"] = 0.0
        values_of[c.id] = values
    return values_of, port_states


#: Libelles du choix « Rôle dans TAValveOptim » du noeud Vanne TA.
TA_OPTIM_CIRCUIT = "Vanne de circuit"
TA_OPTIM_PARTNER = "Vanne principale (reprend l'excès)"


def _pump_running(p):
    """Choix « État » du noeud Pompe : « Arrêt » = pompe arretee electriquement.
    Elle ne fournit aucune hauteur et ne se laisse pas traverser a
    contre-sens (`PumpElement.blocks_reverse_flow`)."""
    return not str(p.get("choice_etat", "Marche")).strip().lower().startswith(
        ("arrêt", "arret"))


#: Choix « Le rendement de la courbe est celui » du noeud Pompe.
PUMP_ETA_PUMP = "de la pompe seule (puissance à l'arbre)"
PUMP_ETA_GROUP = "du groupe moto-pompe (puissance électrique absorbée)"


def _pump_electrical(p):
    """Arguments de puissance electrique de `PumpElement` : base de la courbe
    de rendement, rendements moteur et variateur (0 = non renseigne -> None,
    aucune valeur supposee)."""
    if str(p.get("choice_rendtype", PUMP_ETA_PUMP)).startswith("du groupe"):
        return {"eta_basis": "electrical"}
    motor, drive = _num(p, "etamot", 0.0), _num(p, "etavar", 0.0)
    return {"eta_basis": "shaft", "eta_motor": motor if motor > 0.0 else None,
            "eta_drive": drive if drive > 0.0 else None}


#: Choix « Variation de vitesse » du noeud Pompe.
PUMP_VSD_OFF, PUMP_VSD_ON = "Sans", "Avec (fréquence réglable)"
#: Pas de frequence du conseil de TAValveOptim (Hz) : resolution d'affichage
#: d'un variateur, choix de presentation.
PUMP_FREQUENCY_STEP_HZ = 0.1


def _pump_speed(p):
    """{} sans variation de vitesse, sinon {'omega': f, 'omega_ref': f_nom} :
    seule compte la FRACTION f / f_nom (lois de similitude, la vitesse de
    rotation suit la frequence d'alimentation), donc les frequences en Hz
    servent directement de vitesses. La courbe saisie est celle de f_nom."""
    if not str(p.get("choice_vsd", PUMP_VSD_OFF)).startswith("Avec"):
        return {}
    f, f_nom = _num(p, "freq", 50.0), _num(p, "freqnom", 50.0)
    if f <= 0.0 or f_nom <= 0.0:
        raise ValueError("pompe à variation de vitesse : fréquence (%g Hz) et fréquence "
                         "nominale (%g Hz) doivent être > 0 ; pour l'arrêter, État = "
                         "« Arrêt »" % (f, f_nom))
    return {"omega": f, "omega_ref": f_nom}


#: Cibles de TAValveOptim : un debit par vanne (defaut) ou le dT de l'usage.
TA_OPTIM_TARGET_FLOW, TA_OPTIM_TARGET_DELTA_T = "flow", "delta_t"
#: Passes cible thermique <-> equilibrage : la temperature d'entree des
#: usages peut dependre des debits (recirculation, travail des pompes).
TA_OPTIM_THERMAL_MAX_ITER = 10
TA_OPTIM_THERMAL_TOL = 1.0e-4            # variation relative des debits cibles


def series_blocks(net, bname):
    """Sous-reseaux EN SERIE avec la branche `bname` : ceux que TOUT le debit
    de la branche traverse, et lui seul.

    Les noeuds a pression imposee ou a debit soutire/injecte (sources,
    sorties, baches) sont confondus en un seul noeud « exterieur ». Un bloc
    est l'ensemble K des noeuds qu'isole la coupure de `bname` et d'UNE autre
    branche e : tout debit entrant dans K par `bname` en ressort par e. Cas
    type : vanne -> te -> (charge | by-pass) -> vanne 3 voies de melange ->
    retour ; le bloc est {te, vanne 3 voies} et contient la charge et le
    by-pass.

    Rend une liste [(cote, branches_du_bloc)], `cote` = noeud de `bname` qui
    appartient au bloc, branches internes (hors `bname` et e). Topologie
    seule : aucun debit, aucun modele physique. Vide si `bname` est un pont
    (sa coupure seule isole deja une partie du reseau : pas de debit)."""
    OUT = object()

    def node(n):
        nd = net.nodes[n]
        return OUT if (nd.fixed_pressure is not None or nd.demand != 0.0) else n

    edges = {b: (node(br.from_node), node(br.to_node)) for b, br in net.branches.items()}

    def isolated(removed):
        adj = defaultdict(set)
        for b, (u, v) in edges.items():
            if b not in removed:
                adj[u].add(v)
                adj[v].add(u)
        seen, todo = {OUT}, [OUT]
        while todo:
            for w in adj[todo.pop()]:
                if w not in seen:
                    seen.add(w)
                    todo.append(w)
        return {n for uv in edges.values() for n in uv if n not in seen}

    if bname not in edges:
        return []
    base = isolated(set())               # ilot deja hors reseau : sans objet ici
    if isolated({bname}) - base:
        return []
    blocks = []
    for e in edges:
        if e == bname:
            continue
        cut = isolated({bname, e}) - base
        sides = [n for n in edges[bname] if n in cut]
        if not cut or not sides:
            continue
        # la composante de `cut` qui touche `bname`
        adj = defaultdict(set)
        for b, (u, v) in edges.items():
            if b not in (bname, e) and u in cut and v in cut:
                adj[u].add(v)
                adj[v].add(u)
        comp, todo = {sides[0]}, [sides[0]]
        while todo:
            for w in adj[todo.pop()]:
                if w not in comp:
                    comp.add(w)
                    todo.append(w)
        inner = frozenset(b for b, (u, v) in edges.items()
                          if b not in (bname, e) and u in comp and v in comp)
        blocks.append((sides[0], inner))
    return blocks


def _circuit_load(tr, model, valve_cid, bname, titles):
    """LA charge thermique du circuit de la vanne `valve_cid` (branche `bname`).

    1. Dans la branche de la vanne : celle-ci, s'il y en a exactement une
       (comportement d'origine, inchange) ; plusieurs = refus.
    2. Sinon, a travers les noeuds de jonction (te, vanne 3 voies, piquages) :
       le plus PETIT bloc en serie avec la vanne (`series_blocks`) qui
       contienne une charge, de chaque cote de la vanne. Exactement une
       charge au total, sinon refus explicite (invariant 2 : on ne choisit
       pas a la place de l'utilisateur).

    Rend (id de la charge, True si elle est dans la branche de la vanne)."""
    from ThermodynamicCycles.Hydraulic.network import HeatExchangeElement
    from ThermodynamicCycles.Hydraulic.TAValveOptim import BalancingError
    loads_by_branch = defaultdict(list)
    for c in model.components:
        if c.id in tr.element_of and isinstance(tr.element_of[c.id][1], HeatExchangeElement):
            loads_by_branch[tr.element_of[c.id][0]].append(c.id)
    own = loads_by_branch.get(bname, [])
    if own:
        if len(own) != 1:
            raise BalancingError(
                "TAValveOptim, cible en ΔT : la vanne « %s » doit avoir UNE charge "
                "thermique dans son circuit (trouvé : %d)" % (titles[valve_cid], len(own)))
        return own[0], True
    best = {}                              # cote -> (taille, charges)
    for side, inner in series_blocks(tr.network, bname):
        found = [lid for b in inner for lid in loads_by_branch.get(b, [])]
        if found and (side not in best or len(inner) < best[side][0]):
            best[side] = (len(inner), found)
    found = sorted({lid for _n, f in best.values() for lid in f})
    if len(found) != 1:
        raise BalancingError(
            "TAValveOptim, cible en ΔT : la vanne « %s » doit avoir UNE charge "
            "thermique dans son circuit (trouvé : %d%s)" % (
                titles[valve_cid], len(found),
                " : %s" % ", ".join("« %s »" % titles[i] for i in found) if found
                else ", ni dans sa branche ni derrière un té ou une vanne 3 voies "
                     "qu'elle alimente seule"))
    return found[0], False


def ta_valve_optim(model, gravity=False, tolerance=0.01, turn_step=0.1, dp_min=None,
                   criterion=None, target=TA_OPTIM_TARGET_FLOW, default_velocity=None,
                   default_delta_t=None):
    """Reglage CONSEILLE des vannes TA d'une scene (`Hydraulic.TAValveOptim`).

    `target='flow'` (defaut, optimisation purement HYDRAULIQUE) : chaque
    vanne TA vise son « Débit visé » (`qtarget`, m3/h) ; une vanne qui n'en
    porte pas (0) vise le debit donnant `default_velocity` (m/s ; 1 m/s si
    None, `TAValveOptim.DEFAULT_DESIGN_VELOCITY`) dans le diametre de sa
    branche (`TAValveOptim.branch_diameter`). `default_velocity=0` : ces
    vannes sont laissees hors du calcul. 'target_source' dit, par vanne, d'ou
    vient la cible.

    `target='delta_t'` (option THERMIQUE) : chaque vanne TA vise son « ΔT
    visé » (`dttarget`, K) ; une vanne qui n'en porte pas (0) vise
    `default_delta_t` (K ; 20 K si None, `TAValveOptim.DEFAULT_DESIGN_DELTA_T`,
    choix de l'utilisateur), le ΔT commun de l'optimiseur. `default_delta_t=0` :
    ces vannes sont laissees hors du calcul. Le debit cible de chacune
    est celui qui donne ce dT sur la charge thermique de SA branche
    (`TAValveOptim.flow_for_delta_t`) -- ou, a defaut, du bloc te / vanne 3
    voies qu'elle alimente seule (`_circuit_load`, 16/11/2026 : la cible est
    alors le debit de la charge divise par sa part MESUREE du debit de la
    vanne, le by-pass prenant le reste) --, a la temperature d'entree du bilan
    thermique du reseau. Cette temperature pouvant dependre des debits, cible
    et equilibrage sont repris jusqu'a ce que les debits cibles ne bougent
    plus : convergence MESUREE, publiee dans `report['thermal']`. Les dT
    publies par vanne sont ceux du bilan thermique du reglage conseille.

    Le reseau est construit ICI, pour ce calcul : ni le modele ni la scene ne
    sont modifies -- appliquer les tours conseilles reste la decision de
    l'utilisateur.

    Rend le rapport de `TAValveOptim.optimize`, cles = identifiants des
    composants, avec en plus 'title', 'target_m3h', 'flow_m3h' et
    'current_flow_m3h' par vanne (et, en cible thermique, 'load_title',
    'delta_t_target', 'delta_t', 'current_delta_t', 'temperature_in',
    'temperature_out').
    """
    from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
    from ThermodynamicCycles.Hydraulic.network import HeatExchangeElement
    from ThermodynamicCycles.Hydraulic.TAValveOptim import (
        DEFAULT_DESIGN_DELTA_T, DEFAULT_DESIGN_VELOCITY, BalancingError, PartnerValve, TAValveOptim, ValveTarget,
        branch_diameter, flow_for_delta_t, flow_for_velocity)
    if default_velocity is None:
        default_velocity = DEFAULT_DESIGN_VELOCITY
    if default_delta_t is None:
        default_delta_t = DEFAULT_DESIGN_DELTA_T
    sources = {}
    if target not in (TA_OPTIM_TARGET_FLOW, TA_OPTIM_TARGET_DELTA_T):
        raise BalancingError("TAValveOptim : cible inconnue %r" % (target,))
    thermal_target = target == TA_OPTIM_TARGET_DELTA_T
    tr = build_network(model, gravity=gravity)
    net = tr.network
    rho = net.rho
    titles = {c.id: str(dict(c.metadata).get("title") or c.id) for c in model.components}
    wanted, partner = [], None            # [(cid, branche, element, cible brute)]
    for c in model.components:
        if c.type != "hydraulic.ta_valve" or c.id not in tr.element_of:
            continue
        p = c.parameter_dict()
        bname, el = tr.element_of[c.id]
        if str(p.get("choice_optrole", "")) == TA_OPTIM_PARTNER:
            if partner is not None:
                raise BalancingError("TAValveOptim : une seule vanne principale par calcul "
                                     "(« %s » et « %s »)" % (titles[partner.key], titles[c.id]))
            partner = PartnerValve(c.id, bname, el)
            continue
        q = _num(p, "dttarget" if thermal_target else "qtarget", 0.0)
        if q > 0.0:
            sources[c.id] = "saisi"
        elif thermal_target and default_delta_t > 0.0:
            q = float(default_delta_t)
            sources[c.id] = "ΔT par défaut de l'optimiseur"
        elif not thermal_target and default_velocity > 0.0:
            origine, d = branch_diameter(net, bname, el)
            q = flow_for_velocity(d, default_velocity, rho) / rho * 3600.0
            sources[c.id] = "%.2f m/s sur %s %.0f mm" % (
                default_velocity, "le tuyau Ø" if origine == "pipe" else "le DN nominal",
                d * 1000.0)
        if q > 0.0:
            wanted.append((c.id, bname, el, q))
    if not wanted:
        raise BalancingError(
            "TAValveOptim : aucune vanne TA ne porte de %s"
            % ("ΔT visé : saisir le « ΔT visé » de chaque vanne TA (K), ou un "
               "« ΔT visé d'une vanne sans ΔT visé » sur l'optimiseur, commun à "
               "toutes (il est à 0)" if thermal_target
               else "débit visé (champ « Débit visé » > 0) et la vitesse par "
                    "défaut est à 0"))
    options = {} if dp_min is None else {"dp_min": dp_min}
    if criterion is not None:
        options["criterion"] = criterion
    # --- pompes a vitesse variable EN MARCHE : leur frequence est conseillee -
    from ThermodynamicCycles.Hydraulic.network import PumpElement
    vsd = {}                              # cid -> (element, f_nom, f_min)
    for c in model.components:
        if c.type != "hydraulic.pump" or c.id not in tr.element_of:
            continue
        el = tr.element_of[c.id][1]
        p = c.parameter_dict()
        if type(el) is PumpElement and el.variable_speed and el.running:
            vsd[c.id] = (el, _num(p, "freqnom", 50.0), max(0.0, _num(p, "fmin", 0.0)))
    if vsd:
        from ThermodynamicCycles.Hydraulic.TAValveOptim import SPEED_RATIO_SEARCH_FLOOR
        options["speed_pumps"] = [el for el, _n, _m in vsd.values()]
        # une plage et un pas PAR POMPE : sa frequence minimale, sa nominale
        options["speed_range"] = [
            (min(1.0, f_min / f_nom) if f_min > 0.0 else SPEED_RATIO_SEARCH_FLOOR, 1.0)
            for _el, f_nom, f_min in vsd.values()]
        options["speed_step"] = [PUMP_FREQUENCY_STEP_HZ / f_nom
                                 for _el, f_nom, _m in vsd.values()]

    def run(flows_kg_s):
        targets = [ValveTarget(cid, bname, el, flows_kg_s[cid])
                   for cid, bname, el, _q in wanted]
        return TAValveOptim(net, targets, partner=partner, tolerance=tolerance,
                            turn_step=turn_step, **options).optimize()

    thermal = None
    if not thermal_target:
        report = run({cid: q / 3600.0 * rho for cid, _b, _e, q in wanted})
    else:
        # --- l'usage de chaque vanne : LA charge thermique de sa branche ----
        # Charge dans la branche de la vanne, ou derriere un te / une vanne 3
        # voies que la vanne alimente seule (`_circuit_load`). Dans ce second
        # cas la charge ne voit qu'une PART du debit de la vanne (le reste
        # passe par le by-pass) : la cible de la vanne est le debit de la
        # charge divise par cette part, MESUREE a chaque passe.
        load_of, shared = {}, set()
        for cid, bname, _el, _q in wanted:
            lid, same_branch = _circuit_load(tr, model, cid, bname, titles)
            other = [k for k, l in load_of.items() if l == lid
                     and (not same_branch or k in shared)]
            if other:
                raise BalancingError(
                    "TAValveOptim, cible en ΔT : la charge « %s » est dans le circuit "
                    "de deux vannes (« %s » et « %s ») ; laquelle règle son débit est "
                    "ambigu" % (titles[lid], titles[other[0]], titles[cid]))
            load_of[cid] = lid
            if not same_branch:
                shared.add(cid)

        def usage_states(res):
            """{vanne: (h_e, P_e, P_s, T_e, T_s, debit, part)} de l'usage, dans
            `res` ; part = debit de la charge / debit de la vanne (1 si la
            charge est dans la branche de la vanne)."""
            values, _ports = regime_values(model, tr, res)
            info = getattr(tr, "thermal_balance", None) or {}
            if info.get("error") or info.get("converged") is False:
                raise BalancingError("TAValveOptim, cible en ΔT : %s"
                                     % "; ".join(_thermal_warnings(tr)))
            pressures = port_pressure_flow(tr, res)
            out = {}
            for cid, lid in load_of.items():
                v = values.get(lid, {})
                P_a, m = pressures[(lid, "input_0")]
                P_b = pressures[(lid, "output_0")][0]
                if m < 0.0:
                    P_a, P_b = P_b, P_a
                T_e, T_s = v.get("temperature_in"), v.get("temperature_out")
                if T_e is None or T_s is None:
                    raise BalancingError(
                        "TAValveOptim, cible en ΔT : température de l'usage « %s » "
                        "indéterminée (circuit sans débit ?)" % titles[lid])
                P_a, P_b = max(P_a, 1.0e3), max(P_b, 1.0e3)
                part = 1.0
                if cid in shared:
                    m_v = abs(pressures[(cid, "input_0")][1])
                    if not (m_v > 0.0 and abs(m) > 0.0):
                        raise BalancingError(
                            "TAValveOptim, cible en ΔT : l'usage « %s » de la vanne « %s » "
                            "ne reçoit aucun débit (voie fermée ?) : son ΔT ne se règle "
                            "pas à la vanne" % (titles[lid], titles[cid]))
                    part = abs(m) / m_v
                out[cid] = (ThermoPropsSI("H", "P", P_a, "T", T_e, tr.fluid),
                            P_a, P_b, T_e, T_s, abs(m), part)
            return out

        def flows_for(states):
            # debit de la CHARGE pour le dT vise, ramene a la vanne par la part
            # mesuree (1 : charge dans la branche de la vanne, cas d'origine)
            out = {}
            for cid, _b, _e, q in wanted:
                m_load = flow_for_delta_t(
                    tr.element_of[load_of[cid]][1], q, states[cid][0], states[cid][1],
                    tr.fluid, P_out=states[cid][2], flow_guess=states[cid][5] or 1.0)
                out[cid] = m_load / states[cid][6] if cid in shared else m_load
            return out

        current = usage_states(net.solve(initial_flow=1.0))
        flows = flows_for(current)
        delta, it, report, states = None, 0, None, None
        for it in range(1, TA_OPTIM_THERMAL_MAX_ITER + 1):
            report = run(flows)
            # Les pressions internes d'une branche se relisent sur ses
            # elements : la vanne doit porter son reglage CONSEILLE le temps
            # du bilan (reseau construit ici, jamais celui de la scene), puis
            # reprend son reglage actuel pour la passe suivante.
            reglees = [(el, el.nb_tours, report["valves"][cid]["turns"])
                       for cid, _b, el, _q in wanted]
            if partner is not None:
                reglees.append((partner.element, partner.element.nb_tours,
                                report["partner"]["turns"]))
            vitesses = [(el, el.speed_ratio) for el, _n, _m in vsd.values()]
            try:
                for el, _avant, conseil in reglees:
                    el.set_turns(conseil)
                for (el, _avant), conseil in zip(
                        vitesses, (report.get("speed") or {}).get("ratios", [])):
                    el.set_speed_ratio(conseil)
                states = usage_states(report["result"])
            finally:
                for el, avant, _conseil in reglees:
                    el.set_turns(avant)
                for el, avant in vitesses:
                    el.set_speed_ratio(avant)
            new = flows_for(states)
            delta = max(abs(new[k] / flows[k] - 1.0) for k in flows)
            if delta < TA_OPTIM_THERMAL_TOL:
                break
            flows = new
        thermal = {"iterations": it, "delta": delta,
                   "converged": bool(delta is not None and delta < TA_OPTIM_THERMAL_TOL)}
        for cid, _b, _e, q in wanted:
            v = report["valves"][cid]
            v["load_title"] = titles[load_of[cid]]
            v["delta_t_target"] = q
            v["delta_t"] = abs(states[cid][3] - states[cid][4])
            v["current_delta_t"] = abs(current[cid][3] - current[cid][4])
            v["temperature_in"], v["temperature_out"] = states[cid][3], states[cid][4]
            # part du debit de la vanne qui traverse l'usage (by-pass, vanne 3 voies)
            v["load_share"] = states[cid][6]
    report["target"] = target
    report["thermal"] = thermal
    if report.get("speed") is not None:
        s = report["speed"]
        s["floor_declared"] = all(f_min > 0.0 for _el, _n, f_min in vsd.values())
        s["pumps"] = {
            cid: {"title": titles[cid], "frequency_nominal": f_nom,
                  "frequency_min": f_min or None, "limit": lim,
                  "current_frequency": r0 * f_nom, "frequency": r * f_nom}
            for (cid, (_el, f_nom, f_min)), r0, r, lim in zip(
                vsd.items(), s["current_ratios"], s["ratios"], s["limits"])}
    # Les m3/h du rapport sont convertis a la masse volumique UNIQUE du reseau
    # (celle de la source : le reseau est hydrauliquement isotherme). Un
    # capteur, lui, affiche le volume a la temperature LOCALE : sur un retour
    # a 63 °C d'un reseau a 90 °C, il lit 1,7 % de moins pour le meme kg/s.
    report["rho"] = rho
    if report["partner"] is not None:
        report["partner"]["title"] = titles[partner.key]
        report["partner"]["key"] = partner.key
        report["partner"]["flow_m3h"] = report["partner"]["flow"] / rho * 3600.0
    for cid, v in report["valves"].items():
        v["title"] = titles[cid]
        v["target_source"] = (
            "ΔT de l'usage, %s" % sources.get(cid, "saisi") if thermal_target
            else sources.get(cid, "saisi"))
        # Le circuit de la vanne, pour la RETROUVER dans la scene : titres des
        # composants de sa branche, dans l'ordre.
        v["circuit"] = [titles[i] for i, _el in _elements_with_ids(tr, tr.element_of[cid][0])
                        if i is not None]
        v["target_m3h"] = v["target"] / rho * 3600.0
        # Vitesses dans le diametre de la branche (tuyau, sinon DN nominal de
        # la vanne) : quand la pompe ne tient pas la vitesse visee partout, le
        # reglage reference rend la MEME vitesse reduite dans tous les circuits.
        _origine, d = branch_diameter(net, tr.element_of[cid][0], tr.element_of[cid][1])
        section = rho * math.pi * d ** 2 / 4.0
        v["diameter_m"] = d
        v["target_velocity"] = v["target"] / section
        v["velocity"] = v["flow"] / section
        v["current_velocity"] = v["current_flow"] / section
        v["flow_m3h"] = v["flow"] / rho * 3600.0
        v["current_flow_m3h"] = v["current_flow"] / rho * 3600.0
    return report


def _thermal_warnings(tr):
    """Bilan thermique en defaut : dit, jamais tu (les temperatures publiees
    ne sont alors pas celles d'un bilan ferme)."""
    info = getattr(tr, "thermal_balance", None) or {}
    if info.get("error"):
        return ("bilan thermique NON calculé : %s. Une puissance ou une chute de "
                "température IMPOSÉE dans une boucle qui recircule sur elle-même "
                "(départ alimenté par son propre retour) n'a pas de régime "
                "permanent : y retenir la consigne « %s »."
                % (info["error"], THERMAL_LOAD_UA),)
    if info.get("converged") is False:
        return ("bilan thermique NON convergé après %d passes (variation des "
                "puissances %.3g W)" % (info.get("iterations", 0), info.get("delta_W")),)
    return ()


#: Paramètre de la borne que lit le solveur, pour chaque grandeur imposée.
_BOUNDARY_PARAMETERS = {"pressure": ("p", "pimp"), "volume_flow": ("f",)}


def _boundary_warnings(model):
    """Conditions aux limites du modèle que le solveur n'applique pas (VB85).

    Les pressions et débits imposés sont lus dans les PARAMÈTRES des bornes.
    Une condition identique au paramètre est muette ; une autre est signalée.
    """
    components = model.component_map()
    out = []
    for bc in model.boundary_conditions:
        component = components[bc.target.component_id]
        parameters = component.parameter_dict()
        names = [n for n in _BOUNDARY_PARAMETERS.get(bc.variable, ()) if n in parameters]
        if any(parameters[n] == bc.value for n in names):
            continue
        used = ("le solveur emploie %s = %r" % (names[0], parameters[names[0]]) if names
                else "aucun paramètre du composant ne la porte")
        out.append("condition aux limites ignorée : %s = %r sur %s ; %s"
                   % (bc.variable, bc.value, bc.target.component_id, used))
    return tuple(out)


def _component_result(component, values):
    """Composant de flux sans valeur = hors du réseau résolu : invalide."""
    if not values and str(component.type or "").startswith(FLOW_TYPE_PREFIXES):
        return ComponentResult.create(component.id, values, valid=False,
                                      message=NOT_IN_NETWORK)
    return ComponentResult.create(component.id, values)


class NodalNetworkSolver(Solver):
    """Solver du backend fonde sur HydraulicNetwork (formulation nodale)."""

    def __init__(self, gravity=False):
        self.gravity = gravity

    def solve(self, request: SolveRequest) -> SolveResult:
        try:
            tr = build_network(request.model, gravity=self.gravity)
        except Exception as exc:
            return SolveResult(generation=request.generation,
                               status=SolveStatus.INVALID_MODEL, message=str(exc))
        net = tr.network
        options = dict(request.options)
        try:
            res = net.solve(initial_flow=float(options.get("initial_mass_flow", 1.0)),
                            tol=float(options.get("nodal_tolerance", 1e-8)))
        except Exception as exc:
            return SolveResult(generation=request.generation,
                               status=SolveStatus.FAILED, message=str(exc))

        values_of, port_states = regime_values(request.model, tr, res)
        results = [_component_result(c, values_of[c.id])
                   for c in request.model.components]

        balance = net.node_balance(res)
        free_balance = [abs(v) for n, v in balance.items()
                        if net.nodes[n].fixed_pressure is None] or [0.0]
        diagnostics = {
            "solver": "nodal",
            "residual_max": res.residual_max,
            "global_mass_balance_residual": max(free_balance),
            "boundary_pressure_residual_max": 0.0,
            # mesure (HydraulicNetwork.diagnose) : pression sous p_sat ou
            # negative, pompe a contre-sens -- plus seulement `converged`
            "physically_consistent": bool(res.physically_ok),
            "warnings": (tuple(res.warnings) + _boundary_warnings(request.model)
                         + _drawoff_warnings(request.model, tr)
                         + _thermal_warnings(tr)),
            "p_min_Pa": res.diagnostics.get("p_min_Pa"),
            "p_min_location": res.diagnostics.get("p_min_location"),
            "pumps": tuple(tuple(sorted((k, v) for k, v in p.items()
                                        if not isinstance(v, (list, dict))))
                           for p in res.pumps),
            "closed_check_valve_branches": tuple(
                res.diagnostics.get("closed_check_valve_branches", ())),
            "branches": len(net.branches),
            "nodes": len(net.nodes),
            "rho": net.rho, "mu": net.mu,
            # bilan d'enthalpie : passes, variation mesuree des puissances (W)
            # et statut (None = lineaire, rien a iterer)
            "thermal_balance": tuple(sorted(
                getattr(tr, "thermal_balance", {}).items(), key=lambda kv: kv[0])),
        }
        status = SolveStatus.CONVERGED if res.converged else SolveStatus.NOT_CONVERGED
        return SolveResult(
            generation=request.generation, status=status,
            component_results=tuple(results), iterations=res.iterations,
            residual_norm=res.residual_max, message=res.message,
            state=(("diagnostics", diagnostics),
                   ("port_states", port_states),
                   ("flows", tuple(sorted(res.flows.items()))),
                   ("pressures", tuple(sorted(res.pressures.items())))),
        )


def _elements_with_ids(tr, bname):
    """(component_id | None, element) dans l'ordre de la branche."""
    br = tr.network.branches[bname]
    ids = {id(el): cid for cid, (b, el) in tr.element_of.items() if b == bname}
    return [(ids.get(id(el)), el) for el in br.elements]


# ---------------------------------------------------------------------------
# Simulation temporelle d'une scene (baches a niveau variable), 2026-09-24
# ---------------------------------------------------------------------------

def level_controls(model, tr):
    """Consignes de marche / arret des pompes regulees sur le niveau d'une
    bache (champs du noeud Pompe : `ctrl_tank` = titre de la bache pilote,
    `ctrl_on`, `ctrl_off`). Hysteresis : niveau de marche < niveau d'arret
    = pompe de REMPLISSAGE (demarre quand le niveau baisse sous `ctrl_on`) ;
    l'inverse = pompe de VIDANGE. Rend une fonction controls(t, net)."""
    comps = {c.id: c for c in model.components}
    by_title = {}
    for c in model.components:
        by_title.setdefault(str(dict(c.metadata or {}).get("title", "")).strip(), []).append(c.id)
    rules = []
    for c in model.components:
        if c.type != "hydraulic.pump":
            continue
        p = c.parameter_dict()
        title = str(p.get("ctrl_tank", "") or "").strip()
        if not title:
            continue
        ids = [i for i in by_title.get(title, []) if comps[i].type == "hydraulic.tank"]
        if len(ids) != 1:
            raise ValueError("pompe %s : bache pilote %r introuvable ou ambigue" % (c.id, title))
        on, off = _num(p, "ctrl_on", 0.0), _num(p, "ctrl_off", 0.0)
        if on == off:
            raise ValueError("pompe %s : niveaux de marche et d'arret egaux (%g m)" % (c.id, on))
        if c.id not in tr.element_of:
            raise ValueError("pompe %s : non traduite dans le reseau" % c.id)
        rules.append((tr.element_of[c.id][1], tr.node_of[ids[0]], on, off))

    def controls(t, net):
        for pump, tank_node, on, off in rules:
            h = net.tanks[tank_node].level
            if on < off:              # remplissage
                if h <= on:
                    pump.running = True
                elif h >= off:
                    pump.running = False
            else:                     # vidange
                if h >= on:
                    pump.running = True
                elif h <= off:
                    pump.running = False
    return controls, rules


# ---------------------------------------------------------------------------
# Regulateurs PID dans la simulation temporelle (2026-09-24)
# ---------------------------------------------------------------------------

#: grandeurs d'un capteur qu'un regulateur peut lire dans le reseau nodal.
#: Le reseau est ISOTHERME (rho, mu evalues une fois) : une temperature, une
#: enthalpie ou une humidite n'y varient pas et sont refusees explicitement.
PID_MEASURABLE = ("pressure_bar", "mass_flow_kgs", "volume_flow_m3h",
                  "normal_volume_flow_Nm3h")
_PID_MEASUREMENT_OF_TYPE = {
    "Pression": "pressure_bar", "Débit massique": "mass_flow_kgs",
    "Débit en m3/h": "volume_flow_m3h", "Débit en Nm3/h": "normal_volume_flow_Nm3h",
}
#: actionneurs pilotables : type de composant -> attributs acceptes (0..1)
PID_ACTUATORS = {"hydraulic.general_valve": ("ouverture", "opening")}
PID_OPCODE = 910
#: PID adaptatif (2026-11-16) : memes liens, gains recales sur le gain du
#: procede (Signals.AdaptivePIDController).
ADAPTIVE_PID_OPCODE = 911
_ADAPTATIONS = {"En ligne": "online", "Par signal": "signal",
                "Désactivée (gains fixes)": "off"}


class PidLoop:
    """Une boucle : capteur (mesure) -> PID -> vanne (ouverture 0..1)."""

    def __init__(self, cid, title, controller, sensor_id, sensor_attr, sensor_port,
                 valve_id, valve_element, setpoint):
        self.cid, self.title, self.controller = cid, title, controller
        self.sensor_id, self.sensor_attr, self.sensor_port = sensor_id, sensor_attr, sensor_port
        self.valve_id, self.valve_element = valve_id, valve_element
        self.setpoint = setpoint                # f(t) -> consigne
        self.trace = {"t": [], "setpoint": [], "measurement": [], "output": []}
        self.frames = []                        # df du PIDController, un par action


def _links_by_id(signal_links):
    """Liens de signal -> [(src_id, src_attr, tgt_id, tgt_attr)] ; accepte les
    liens de la scene (objets noeuds) comme ceux du JSON (identifiants)."""
    out = []
    for link in signal_links or ():
        src, tgt = link.get("src"), link.get("tgt")
        src = getattr(src, "id", src)
        tgt = getattr(tgt, "id", tgt)
        out.append((str(src), str(link.get("src_attr")), str(tgt), str(link.get("tgt_attr"))))
    return out


def pid_loops(model, tr, signal_links):
    """Boucles PID d'une scene : noeud PID (op 910) dont la MESURE vient d'un
    capteur et dont la SORTIE pilote l'ouverture d'une vanne generique, par
    liens de signal (`scene._signal_links`, ou `signal_links` du JSON).

    La consigne est le champ `sp` du PID, ou un generateur de signal
    (Constante, Échelon, Rampe, Sinus, Créneau) relie a `setpoint`, evalue au
    temps simule. Un PID pose mais non cable est ignore ; un cablage incomplet
    ou non pris en charge leve une erreur explicite."""
    from ThermodynamicCycles.Signals.PIDController import Object as PID
    from ThermodynamicCycles.Signals import generators
    comps = {c.id: c for c in model.components}

    def meta(c):
        return dict(c.metadata or {})

    links = _links_by_id(signal_links)
    loops = []
    for c in model.components:
        opcode = int(meta(c).get("legacy_op_code", -1))
        if opcode not in (PID_OPCODE, ADAPTIVE_PID_OPCODE):
            continue
        title = meta(c).get("title") or c.id
        p = c.parameter_dict()
        meas = [(s, a) for s, a, t, ta in links if t == c.id and ta == "measurement"]
        outs = [(t, ta) for s, a, t, ta in links if s == c.id and a == "output"]
        sps = [(s, a) for s, a, t, ta in links if t == c.id and ta == "setpoint"]
        if not meas and not outs:
            continue
        if len(meas) != 1 or len(outs) != 1:
            raise ValueError("PID %r : il faut UN lien capteur -> « measurement » et UN "
                             "lien « output » -> vanne (trouvé %d et %d)"
                             % (title, len(meas), len(outs)))
        sid, sattr = meas[0]
        sensor = comps.get(sid)
        if sensor is None or not sensor.type.startswith("instrument"):
            raise ValueError("PID %r : la mesure doit venir d'un capteur" % title)
        if sattr in ("value", "measurement_value"):
            mtype = sensor.parameter_dict().get("choice_measurement", "Température")
            sattr = _PID_MEASUREMENT_OF_TYPE.get(mtype, mtype)
        if sattr not in PID_MEASURABLE:
            raise ValueError("PID %r : grandeur %r non mesurable en simulation nodale "
                             "(réseau isotherme) ; possibles : %s"
                             % (title, sattr, ", ".join(PID_MEASURABLE)))
        port = tr.sensors.get(sid)
        if port is None:
            raise ValueError("PID %r : le capteur %s n'observe aucun port du réseau"
                             % (title, sid))
        vid, vattr = outs[0]
        valve = comps.get(vid)
        if (valve is None or valve.type not in PID_ACTUATORS
                or vattr not in PID_ACTUATORS[valve.type]):
            raise ValueError("PID %r : la sortie doit piloter l'ouverture d'une vanne "
                             "générique (« ouverture »), reçu %s.%s"
                             % (title, getattr(valve, "type", vid), vattr))
        if vid not in tr.element_of:
            raise ValueError("PID %r : vanne %s absente du réseau" % (title, vid))
        element = tr.element_of[vid][1]
        if sps:
            gen = comps.get(sps[0][0])
            op = int(meta(gen).get("legacy_op_code", -1)) if gen is not None else -1
            if op not in generators.BY_OPCODE:
                raise ValueError("PID %r : la consigne doit venir d'un générateur de "
                                 "signal (Constante, Échelon, Rampe, Sinus, Créneau)" % title)
            gp = gen.parameter_dict()
            setpoint = (lambda t, _f=generators.BY_OPCODE[op], _p=gp: _f(_p, t))
        else:
            sp = _num(p, "sp", 60.0)
            setpoint = (lambda t, _v=sp: _v)
        pid = PID() if opcode == PID_OPCODE else _adaptive_pid(p)
        pid.Kp, pid.Ki, pid.Kd = _num(p, "kp", 0.015), _num(p, "ki", 0.003), _num(p, "kd", 0.0)
        if opcode == ADAPTIVE_PID_OPCODE:
            pid.Kp0, pid.Ki0, pid.Kd0 = pid.Kp, pid.Ki, pid.Kd
        pid.dt = max(1e-3, _num(p, "dt", 1.0))
        # Défaut « Direct », aligné sur le nœud IHM et sur PIDController.
        pid.reverse_action = str(p.get("choice_action", "Direct")) == "Inverse"
        pid.out_min, pid.out_max = _num(p, "umin", 0.0), _num(p, "umax", 1.0)
        pid.bias = _num(p, "bias", 0.0)
        pid.i_min, pid.i_max = _num(p, "imin", -2.0), _num(p, "imax", 2.0)
        loops.append(PidLoop(c.id, title, pid, sid, sattr, port, vid, element, setpoint))
    return loops


def _adaptive_pid(p):
    """PID adaptatif regle comme le noeud IHM (champs du noeud 911)."""
    from ThermodynamicCycles.Signals.AdaptivePIDController import Object as APID
    a = APID()
    choice = str(p.get("choice_adaptation", "En ligne"))
    if choice not in _ADAPTATIONS:
        raise ValueError("PID adaptatif : adaptation %r inconnue" % choice)
    a.adaptation = _ADAPTATIONS[choice]
    a.K0 = _num(p, "k0", 1.0)
    a.time_constant_s = _num(p, "tc", 60.0)
    a.dead_time_s = max(0.0, _num(p, "td", 0.0))
    memory = _num(p, "memory", 0.0)
    a.memory_s = memory if memory > 0 else None
    a.du_min = _num(p, "du_min", 0.005)
    change = _num(p, "change", 0.0)
    a.change_threshold = change if change > 0 else None
    a.ratio_min, a.ratio_max = _num(p, "rmin", 0.1), _num(p, "rmax", 10.0)
    if a.adaptation == "signal":
        raise ValueError("PID adaptatif « Par signal » : non pris en charge en "
                         "simulation nodale (aucun équipement du réseau isotherme "
                         "ne publie de gain) ; choisir « En ligne » ou « Désactivée ».")
    return a


def _measure(tr, res, port, attr):
    """Grandeur `attr` lue au port observe par le capteur, dans un regime
    resolu, avec le meme modele Sensor que le noeud graphique."""
    from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
    from ThermodynamicCycles.Sensor import Sensor
    P, m = port_pressure_flow(tr, res)[port]
    if attr == "pressure_bar":
        return P / 1e5
    fp = FluidPort(fluid=tr.fluid)
    fp.F = m
    fp.P = max(P, 1.0e3)
    fp.h = ThermoPropsSI("H", "P", max(P, 1.0e3), "T", tr.T_K, tr.fluid)
    s = Sensor.Object()
    s.Inlet = fp
    s.measurement_type = "Pression"
    s.calculate()
    return getattr(s, attr)


def pid_controls(tr, loops):
    """Fonction controls(t, net) : chaque PID lit sa mesure dans le regime du
    pas precedent (regulateur echantillonne), puis regle l'ouverture de sa
    vanne. Au premier appel, le regime initial est resolu et le PID demarre
    SANS A-COUP : sa sortie vaut l'ouverture initiale de la vanne."""
    def controls(t, net):
        if not loops:
            return
        res = getattr(net, "last_result", None)
        if res is None:
            res = net.solve(initial_flow="sections")
            if not res.converged:
                raise ValueError("régime initial non convergé : %s" % res.message)
            for lp in loops:
                lp.controller.preset_output(lp.valve_element.opening)
        for lp in loops:
            pid = lp.controller
            pid.Timestamp = t
            pid.setpoint = lp.setpoint(t)
            pid.measurement = _measure(tr, res, lp.sensor_port, lp.sensor_attr)
            lp.valve_element.set_opening(pid.calculate())
            # df du modele, horodate par Timestamp = t : historique du PID
            lp.frames.append(pid.df.copy())
            lp.trace["t"].append(t)
            lp.trace["setpoint"].append(pid.setpoint)
            lp.trace["measurement"].append(pid.measurement)
            lp.trace["output"].append(lp.valve_element.opening)
    return controls


def component_history(steps, loops=()):
    """Historique de chaque composant : {component_id: DataFrame}.

    Convention des modeles (`ThermodynamicCycles.results_frame`) : une ligne
    par grandeur, la PREMIERE etant `Timestamp` ; l'historique juxtapose une
    colonne par instant simule, `Timestamp` = t (s). Les grandeurs sont celles
    de `regime_values` (celles du solveur permanent) ; un regulateur PID garde
    le `df` de son modele `PIDController`, horodate a chaque action.
    `df.attrs["time_history"]` le signale a l'IHM (affichage une ligne par
    instant)."""
    import pandas as pd
    per_cid = {}
    for t, values_of in steps:
        for cid, values in values_of.items():
            if values:
                per_cid.setdefault(cid, []).append((t, values))
    out = {}
    for cid, series in per_cid.items():
        rows = ["Timestamp"]
        for _, values in series:
            for k in values:
                if k not in rows:
                    rows.append(k)
        df = pd.DataFrame({t: [t] + [values.get(k) for k in rows[1:]] for t, values in series},
                          index=rows)
        df.attrs["time_history"] = True
        out[cid] = df
    for lp in loops or ():
        if lp.frames:
            df = pd.concat(lp.frames, axis=1)
            df.columns = list(df.loc["Timestamp"])
            df.attrs["time_history"] = True
            out[lp.cid] = df
    return out


def simulate_scene(model, duration_s, dt_s, method="heun", signal_links=()):
    """Simulation temporelle d'une scene PyqtSimulator : traduction nodale,
    consignes de niveau des pompes, regulateurs PID (liens de signal),
    `HydraulicNetwork.simulate`. Rend (SimulationResult, NetworkTranslation) ;
    les boucles PID et leurs traces sont dans `sim.pid_loops`."""
    tr = build_network(model)
    loops = pid_loops(model, tr, signal_links)
    if not tr.network.tanks and not loops:
        raise ValueError("simulation temporelle : la scene ne contient aucune bache "
                         "(noeud « Bâche (niveau variable) ») ni regulateur PID relie "
                         "a un capteur et a une vanne")
    # Un regulateur echantillonne n'agit qu'une fois par pas de simulation :
    # des gains regles pour son pas (champ « Pas PID ») deviennent instables
    # si le pas est plus grand (Ki.dt multiplie). Mesure : Kp 0,03 / Ki 0,04
    # regles pour 1 s, simules au pas de 10 s -> la vanne claque entre 0 et 1,
    # le debit oscille entre 1 et 11 m3/h. Refus explicite.
    for lp in loops:
        if dt_s > lp.controller.dt * (1.0 + 1e-9):
            raise ValueError(
                "PID %r : le pas de simulation (%g s) depasse le pas du regulateur "
                "(« Pas PID » = %g s) ; ses gains n'ont de sens qu'a ce pas. Choisir "
                "un pas de simulation <= %g s." % (lp.title, dt_s, lp.controller.dt,
                                                   lp.controller.dt))
    level, _ = level_controls(model, tr)
    pid = pid_controls(tr, loops)

    def controls(t, net):
        level(t, net)
        pid(t, net)

    steps = []

    def observer(t, net, res):
        steps.append((t, regime_values(model, tr, res)[0]))

    sim = tr.network.simulate(duration_s, dt_s, method=method, controls=controls,
                              initial_flow="sections", observer=observer)
    sim.component_history = component_history(steps, loops)
    # Mesure dans le DERNIER regime resolu (apres la derniere action) : la
    # trace, elle, enregistre ce que le regulateur a lu, un pas plus tot.
    final = getattr(tr.network, "last_result", None)
    for lp in loops:
        lp.final_measurement = (_measure(tr, final, lp.sensor_port, lp.sensor_attr)
                                if final is not None and final.converged else None)
    sim.pid_loops = loops
    return sim, tr


# ---------------------------------------------------------------------------
# Coup de belier sur une scene (fermeture d'une vanne), 2026-09-24
# ---------------------------------------------------------------------------

def simulate_water_hammer(model, valve_title, T_close, wave_speed, duration_s,
                          dt=None, lump_shorter_than=20.0):
    """Coup de belier provoque par la fermeture d'une vanne de la scene.

    Regime initial : le regime PERMANENT nodal de la scene. Conversion :
    `transient.from_hydraulic_network` ; fermeture selon la loi de Frelin
    (§4.5) en `T_close` s ; celerite `wave_speed` (m/s, donnee de
    l'utilisateur -- Frelin p.9 : 1 000 a 1 300 m/s pour l'acier) ; tuyaux
    plus courts que `lump_shorter_than` (m) traites en pertes concentrees.
    Rend un dict : result (TransientResult), report, upstream / downstream
    (noeuds de part et d'autre de la vanne), events (cavitation, reflux par
    un clapet), steady (NetworkResult permanent).
    """
    from ThermodynamicCycles.Hydraulic.transient import (
        check_valve_reversals, from_hydraulic_network,
    )
    tr = build_network(model)
    steady = tr.network.solve()
    if not steady.converged:
        raise ValueError("regime permanent initial non converge : %s" % steady.message)
    ids = [c.id for c in model.components
           if str(dict(c.metadata or {}).get("title", "")).strip() == str(valve_title).strip()]
    if len(ids) != 1:
        raise ValueError("vanne %r introuvable ou ambigue (%d noeuds portent ce titre)"
                         % (valve_title, len(ids)))
    if ids[0] not in tr.element_of:
        raise ValueError("%r n'est pas un organe de branche du reseau" % valve_title)
    element = tr.element_of[ids[0]][1]
    tn, report = from_hydraulic_network(tr.network, steady, wave_speed, closing=element,
                                        T_close=float(T_close),
                                        lump_shorter_than=float(lump_shorter_than))
    result = tn.run(float(duration_s), dt=dt)
    link = tn.valves[report.closing_link]
    events = list(result.events) + check_valve_reversals(result, report)
    return {"result": result, "report": report, "network": tn, "steady": steady,
            "upstream": link.a, "downstream": link.b, "events": events}
