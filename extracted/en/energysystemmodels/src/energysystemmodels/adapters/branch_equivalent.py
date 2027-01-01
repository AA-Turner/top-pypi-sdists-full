# -*- coding: utf-8 -*-
"""Équivalent d'une branche hydraulique résolue (16/11/2026).

Une branche détaillée (tuyaux, coudes, vannes, batteries...) se réduit, vue
du réseau qui l'alimente, à deux grandeurs mesurées sur SA simulation :

* un **Kv équivalent**, Q / √Δp entre l'entrée et la sortie de la branche,
  dans la convention de `KvElement` (Δp en bar, densité relative Gf de
  `kv_density_factor`, qui vaut 1 pour l'eau) ;
* la **puissance** qu'elle prélève, ṁ·(h_entrée − h_sortie), et, si l'on
  donne la température ambiante, l'**UA** d'un émetteur qui céderait cette
  puissance à cette ambiance.

Ce sont les réglages du nœud « Charge thermique » (`HeatExchangeElement`) :
le nœud reproduit alors la branche dans une scène de réseau, sans en porter
tout le détail. Aucun modèle physique nouveau : la branche est résolue par
le solveur nodal existant, la charge par l'élément existant.

Branche munie de sa PROPRE pompe
--------------------------------
Une branche qui a sa pompe (circuit secondaire à pompe de tête) ne se réduit
PAS à une charge seule : la pompe fournit une hauteur qui dépend du débit,
une résistance fixe ne la reproduit qu'en un point. L'équivalent documenté
est alors **« Pompe existante (sa courbe, dans la branche) + Charge thermique
équivalente »** : le Kv rendu est celui des seuls éléments PASSIFS,

    Δp_passif = (P_entrée − P_sortie) + Σ élévations de pression des pompes,

et la scène agrégée garde le nœud Pompe tel quel, en série avec la charge.
Les pompes doivent être en série sur le chemin de la branche (même débit que
l'entrée) ; une pompe sur une dérivation interne est refusée explicitement
(`BranchEquivalentError`), jamais moyennée.

Entrée ou sortie sur un NŒUD DE JONCTION (16/11/2026)
------------------------------------------------------
Un té, un distributeur / collecteur, une vanne trois voies ou une bâche
n'est pas un élément à deux ports : c'est un nœud du solveur nodal, qui n'a
qu'UNE pression. Des circuits qui se rejoignent sur un collecteur de retour
commun (ou partent d'un distributeur commun) se calent donc entre ces nœuds :

* la pression de l'extrémité part de la **pression nodale** publiée par le
  solveur pour le port par lequel le chemin entre dans la jonction (ou en
  sort) -- sur un collecteur à piquages modélisés, celle du piquage. La
  perte singulière PROPRE de la jonction sur cette liaison (coefficient du
  té divergent ou convergent, voie de la vanne trois voies), que le solveur
  pose sur la branche, en est retranchée : la jonction reste dans la scène
  agrégée et l'y recalcule, la laisser dans le Kv la compterait deux fois.
  Les deux sont publiés : `dp_nodes_Pa` (entre pressions nodales) et
  `junction_loss_Pa` (la part des jonctions), avec
  `dp_branch_Pa = dp_nodes_Pa − junction_loss_Pa`. Mesuré sur la scène
  synthétique des tests (deux circuits DN50 entre un té divergent et un té
  convergent DN80) : caler sur le Δp nodal aurait décalé le débit de la
  scène agrégée de −0,11 % ;
* le débit est celui de la **liaison désignée** : celle qui part de la
  jonction d'entrée vers la sortie, ou qui arrive sur la jonction de sortie
  depuis l'entrée ;
* la température de sortie est celle du courant sur cette liaison, AVANT
  mélange dans le collecteur (après mélange, ce serait celle de tous les
  circuits).

Si plusieurs liaisons de la jonction sont sur le chemin (plusieurs départs
d'un distributeur menant à la sortie, plusieurs arrivées sur le collecteur
depuis l'entrée), le chemin n'est PAS unique : refus explicite
(`BranchEquivalentError`), sauf si `departure=` / `arrival=` désigne
l'élément qui suit la jonction d'entrée / précède la jonction de sortie.
Une liaison dont un port porte plusieurs liaisons est refusée : son débit
propre n'est pas publié par le solveur.

Limite — écart connu, déclaré (invariant n°4)
---------------------------------------------
Le Kv équivalent n'est **exact qu'au point de calage**. Une branche réelle
n'est pas une résistance quadratique pure : le frottement des tuyaux dépend
du nombre de Reynolds (Δp ∝ Q^1,75 à Q^2 en turbulent lisse à rugueux),
une vanne de régulation ou une soupape différentielle change de Kv avec le
débit, et les dérivations internes se redistribuent. Hors du point de
calage, l'équivalent s'écarte de la branche détaillée ; l'écart n'est pas
corrigé ici. De même, la puissance (ou l'UA) n'est celle de la branche
qu'aux températures du calage. Recaler dès que le point de fonctionnement
de la branche change (débit, température de départ, consigne).

Écart MESURÉ (test/PyqtSimulator/test_equivalent_de_branche.py) sur une
branche synthétique DN50 (2 × 40 m d'acier, un coude 90°, une batterie de
Kv 25, eau à 80 °C), calée à Δp = 1 bar puis rejouée à un autre Δp :
débit de l'équivalent / débit de la branche − 1 = +1,17 % à 0,25 bar,
+0,54 % à 0,5 bar, −0,41 % à 2 bar. DOCUMENTÉ, NON CORRIGÉ.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional, Tuple

from ThermodynamicCycles.References.registry import cite

#: ε = 1 − exp(−NUT), limite C* = 0 de la relation ε-NUT -- celle que
#: `HeatExchangeElement` applique en mode 'ua' ; inversée ici.
UA_REFERENCE = cite("shah_sekulic_2003", chapter=3, table="3.3", page=128,
                    note="limite C* = 0 : eps = 1 - exp(-NUT)")


class BranchEquivalentError(ValueError):
    """La branche ne se réduit pas à « pompe(s) en série + charge »."""


@dataclass(frozen=True)
class BranchEquivalent:
    """Grandeurs mesurées sur la branche résolue, au point de calage."""
    flow_m3h: float                 # débit volumique d'entrée (m³/h, rho du réseau)
    mass_flow: float                # kg/s
    dp_branch_Pa: float             # P_entrée − P_sortie (Pa)
    pump_rise_Pa: float             # Σ élévations de pression des pompes (Pa)
    dp_passive_Pa: float            # Δp des éléments passifs (Pa)
    kv: float                       # Kv équivalent des éléments passifs (m³/h)
    gf: float                       # densité relative appliquée au Kv (1 = eau)
    power_kW: Optional[float]       # puissance prélevée par les éléments PASSIFS (kW)
    t_in_C: Optional[float]
    t_out_C: Optional[float]
    ua_kW_K: Optional[float] = None  # UA équivalent (si T ambiante donnée)
    pump_heat_kW: float = 0.0       # ṁ·Δh imputé au fluide par les pompes (kW)
    t_ambient_C: Optional[float] = None
    pumps: Tuple[str, ...] = ()     # titres des pompes de la branche
    internal_pumps: Tuple[str, ...] = ()  # pompes de sous-circuit incluses dans le Kv
    inlet: str = ""                 # titre du premier élément
    outlet: str = ""                # titre du dernier élément
    dp_nodes_Pa: Optional[float] = None  # jonction(s) : Δp entre pressions NODALES (Pa)
    junction_loss_Pa: float = 0.0   # pertes singulières propres des jonctions, hors Kv (Pa)
    departure: str = ""             # entrée sur une jonction : élément qui la suit
    arrival: str = ""               # sortie sur une jonction : élément qui la précède
    note: str = field(default=(
        "Kv exact au seul point de calage (voir la docstring du module)."))

    @property
    def equivalent_kind(self) -> str:
        return ("Pompe existante (courbe de la branche) + Charge thermique "
                "équivalente" if self.pumps else "Charge thermique équivalente")


def _load_model(scene):
    from .legacy_pyqt import legacy_scene_to_model
    from ..domain import SystemModel
    if isinstance(scene, SystemModel):
        return scene
    if isinstance(scene, (str, bytes)) or hasattr(scene, "__fspath__"):
        with open(scene, encoding="utf-8") as fh:
            scene = json.load(fh)
    if not isinstance(scene, Mapping):
        raise TypeError("scène attendue : chemin JSON, dict de scène ou SystemModel")
    return legacy_scene_to_model(scene).model


def _title(c):
    return str(dict(c.metadata).get("title") or c.id)


def _find(model, ref):
    ref = str(ref)
    hits = [c for c in model.components if c.id == ref or _title(c) == ref]
    if len(hits) != 1:
        raise BranchEquivalentError(
            "élément %r : %d correspondance(s) dans la scène (titre ou id unique attendu)"
            % (ref, len(hits)))
    return hits[0]


def _edges(model):
    out = {}
    for cn in model.connections:
        out.setdefault(cn.source.component_id, []).append(cn.target.component_id)
    return out


def _single(model, ctype):
    hits = [c for c in model.components if c.type == ctype]
    if len(hits) != 1:
        raise BranchEquivalentError(
            "scène de branche : %d nœud(s) %s, un seul attendu -- préciser "
            "inlet= et outlet=" % (len(hits), ctype))
    return hits[0]


def _fluid_links(model):
    """Liaisons de FLUIDE {(composant, port): [(composant, port)]}, vers l'aval
    et vers l'amont ; les instruments piqués n'en sont pas (le solveur nodal
    les écarte aussi)."""
    instruments = {c.id for c in model.components if c.type.startswith("instrument")}
    succ, pred = {}, {}
    for cn in model.connections:
        a, b = cn.source, cn.target
        if a.component_id in instruments or b.component_id in instruments:
            continue
        succ.setdefault((a.component_id, a.port), []).append((b.component_id, b.port))
        pred.setdefault((b.component_id, b.port), []).append((a.component_id, a.port))
    return succ, pred


def _junction_link(model, junction, other, links, chosen, param):
    """La liaison unique ``(voisin, port de la jonction, port du voisin)`` du
    chemin, parmi `links` ; refus explicite si aucune ou plusieurs.
    `chosen` : titre ou id du voisin désigné par l'appelant, ou None."""
    quoi = "départ" if param == "departure" else "arrivée"
    if chosen is not None:
        cid = _find(model, chosen).id
        links = [k for k in links if k[0] == cid]
        if not links:
            raise BranchEquivalentError(
                "%s=%r : aucun %s de la jonction %r sur le chemin vers %r"
                % (param, chosen, quoi, _title(junction), _title(other)))
    if not links:
        raise BranchEquivalentError(
            "jonction %r : aucune liaison sur le chemin vers %r"
            % (_title(junction), _title(other)))
    if len(links) > 1:
        by_id = {c.id: c for c in model.components}
        raise BranchEquivalentError(
            "jonction %r : %d liaisons (%s) sur le chemin -- chemin non unique, "
            "désigner la branche par %s= (élément voisin de la jonction)"
            % (_title(junction), len(links),
               ", ".join(repr(_title(by_id[k[0]])) for k in links), param))
    return links[0]


def _junction_loss(tr, res, bname, at_start, junction):
    """Perte singulière PROPRE à la jonction sur la branche `bname` (Pa) : les
    éléments que le traducteur nodal pose sur la branche pour la jonction
    (té divergent / vanne 3 voies répartitrice en tête, té convergent /
    vanne 3 voies mélangeuse en queue). Ils n'ont pas de composant à deux
    ports (id None) ; la jonction RESTE dans la scène agrégée et les y
    recalcule : les compter aussi dans le Kv les compterait deux fois."""
    from ThermodynamicCycles.Hydraulic.network import TeeElement, ThreeWayValveElement
    from .nodal_network import _elements_with_ids
    net = tr.network
    els = _elements_with_ids(tr, bname)
    p = [res.pressures[net.branches[bname].from_node]]
    p += [q for _d, q in net.pressure_profile(res, bname)]   # p[i] : avant l'élément i
    if any(cid is not None for cid, _el in els):
        # [éléments de la jonction de tête] + [composants] + [jonction de queue]
        idx = [i for i, (cid, _el) in enumerate(els) if cid is not None]
        k = idx[0] if at_start else idx[-1] + 1
    else:
        # liaison directe jonction -> jonction : attribution par nature
        sens = "diverging" if at_start else "converging"
        own = [isinstance(el, TeeElement) and el.kind.startswith(sens) for _c, el in els]
        if any(isinstance(el, ThreeWayValveElement) for _c, el in els):
            raise BranchEquivalentError(
                "jonction %r : liaison directe vers une autre jonction portant un "
                "élément non attribuable (vanne trois voies) -- désigner un élément "
                "à deux ports comme extrémité" % junction)
        if at_start:
            k = next((i for i, w in enumerate(own) if not w), len(own))
        else:
            k = len(own) - next((i for i, w in enumerate(reversed(own)) if not w), len(own))
    return (p[0] - p[k]) if at_start else (p[k] - p[-1])


def branch_equivalent(scene, inlet=None, outlet=None, t_ambient_C=None,
                      gravity=False, rel_tol_series=1e-6,
                      internal_pumps="refuse", departure=None,
                      arrival=None) -> BranchEquivalent:
    """Résout la scène de branche et rend son équivalent au point de calage.

    `scene` : chemin d'une scène PyqtSimulator (.json), dict de scène, ou
    `SystemModel`. `inlet` / `outlet` : titre (ou id) du premier et du dernier
    élément de la branche ; par défaut, l'élément qui suit l'unique Source et
    celui qui précède l'unique Sortie. `t_ambient_C` : si donnée, l'UA
    équivalent est aussi rendu (même loi que la charge en mode émetteur).

    Lève `BranchEquivalentError` si la scène ne converge pas, si le débit est
    nul ou inverse, si la perte passive n'est pas positive, ou si une pompe
    n'est pas en série sur le chemin de la branche.

    `internal_pumps` : ``"refuse"`` (défaut) ou ``"include"``. Une pompe de
    SOUS-CIRCUIT (circulateur d'une boucle de mélange à vanne 3 voies, dont le
    débit n'est pas celui de l'entrée) est par défaut refusée. Avec
    ``"include"``, elle est laissée DANS la boîte noire : son effet est pris
    dans le Kv et la puissance mesurés aux bornes, au point de calage
    seulement (même limite que tout le reste), et elle est déclarée dans
    ``internal_pumps`` du résultat. Les pompes en série restent traitées à
    part (« Pompe existante + Charge »).

    `inlet` / `outlet` peuvent être un NŒUD DE JONCTION (té, distributeur /
    collecteur, vanne trois voies, bâche) : pression nodale publiée par le
    solveur, débit de la liaison qui part de (arrive sur) la jonction le long
    du chemin. Plusieurs liaisons possibles : refus, sauf désignation par
    `departure=` (élément qui suit la jonction d'entrée) ou `arrival=`
    (élément qui précède la jonction de sortie).
    """
    from ThermodynamicCycles.Hydraulic.network import FlowContext, kv_density_factor
    from .nodal_network import (NODE_TYPES, build_network, port_pressure_flow,
                                regime_values)
    junction_types = tuple(t for t in NODE_TYPES if not t.startswith("boundary."))

    model = _load_model(scene)
    edges = _edges(model)
    preds = {}
    for a, bs in edges.items():
        for b in bs:
            preds.setdefault(b, []).append(a)

    def _reach(start, graph):
        seen, pile = set(), list(start)
        while pile:
            x = pile.pop()
            if x not in seen:
                seen.add(x)
                pile.extend(graph.get(x, []))
        return seen

    if inlet is None or outlet is None:
        src = _single(model, "boundary.source")
        snk = _single(model, "boundary.sink")
        # chemin utile : en aval de la Source ET en amont de la Sortie -- un
        # instrument pique sur la nourrice (capteur de pression) n'en est pas
        chemin = _reach([src.id], edges) & _reach([snk.id], preds)
    if inlet is None:
        nxt = [x for x in edges.get(src.id, []) if x in chemin]
        if len(nxt) != 1:
            raise BranchEquivalentError(
                "la Source alimente %d élément(s) menant à la Sortie, un seul attendu "
                "-- préciser inlet=" % len(nxt))
        first = _find(model, nxt[0])
    else:
        first = _find(model, inlet)
    if outlet is None:
        prv = [x for x in preds.get(snk.id, []) if x in chemin]
        if len(prv) != 1:
            raise BranchEquivalentError(
                "la Sortie est alimentée par %d élément(s), un seul attendu "
                "-- préciser outlet=" % len(prv))
        last = _find(model, prv[0])
    else:
        last = _find(model, outlet)

    first_j = first.type in junction_types and first.id != last.id
    last_j = last.type in junction_types and first.id != last.id
    if departure is not None and not first_j:
        raise BranchEquivalentError(
            "departure= ne s'applique qu'à une entrée sur un nœud de jonction "
            "(%r n'en est pas un)" % _title(first))
    if arrival is not None and not last_j:
        raise BranchEquivalentError(
            "arrival= ne s'applique qu'à une sortie sur un nœud de jonction "
            "(%r n'en est pas un)" % _title(last))
    f_succ, f_pred = _fluid_links(model)

    # Entrée sur une jonction : la branche en part par UNE liaison -- celle
    # qui mène à la sortie, ou celle que désigne `departure`.
    dep = None
    if first_j:
        vers_sortie = _reach([last.id], preds)
        links = sorted({(t, port, tport)
                        for (cid, port), ts in f_succ.items() if cid == first.id
                        for (t, tport) in ts if t in vers_sortie})
        dep = _junction_link(model, first, last, links, departure, "departure")

    # éléments de la branche : atteignables depuis `first` sans dépasser `last`
    # (depuis une jonction d'entrée : par la seule liaison de départ)
    inside, pile = ({first.id}, [dep[0]]) if dep else (set(), [first.id])
    while pile:
        cid = pile.pop()
        if cid in inside:
            continue
        inside.add(cid)
        if cid != last.id:
            pile.extend(edges.get(cid, []))
    if last.id not in inside:
        raise BranchEquivalentError("%r n'est pas en aval de %r" % (_title(last), _title(first)))

    # Sortie sur une jonction : la branche y arrive par UNE liaison, depuis
    # l'intérieur de la branche, ou celle que désigne `arrival`.
    arr = None
    if last_j:
        links = sorted({(s, port, sport)
                        for (cid, port), ss in f_pred.items() if cid == last.id
                        for (s, sport) in ss if s in inside and s != last.id})
        arr = _junction_link(model, last, first, links, arrival, "arrival")
    # Une liaison dont un port en porte d'autres n'a pas de débit propre
    # publié (le solveur y crée un nœud de port) : refus, pas d'à-peu-près.
    for quoi, j, lien, j_links, v_links in (
            ("départ", first, dep, f_succ, f_pred),
            ("arrivée", last, arr, f_pred, f_succ)):
        if lien is not None and (len(j_links.get((j.id, lien[1]), [])) != 1
                                 or len(v_links.get((lien[0], lien[2]), [])) != 1):
            raise BranchEquivalentError(
                "%s %r <-> %r : port partagé par plusieurs liaisons, débit propre "
                "non publié par le solveur" % (quoi, _title(j), lien[0]))

    tr = build_network(model, gravity=gravity)
    net = tr.network
    res = net.solve(initial_flow=1.0, tol=1e-8)
    if not res.converged:
        raise BranchEquivalentError("scène de branche non convergée : %s" % res.message)
    values_of, port_states = regime_values(model, tr, res)

    v_in, v_out = values_of.get(first.id) or {}, values_of.get(last.id) or {}
    # jonction : (pression nodale, débit de la liaison) au port désigné, puis
    # pression côté circuit, après la perte singulière propre de la jonction
    nodal = port_pressure_flow(tr, res) if (dep or arr) else {}
    loss_in = loss_out = 0.0
    p_node_in = p_node_out = None
    try:
        if dep:
            p_node_in, m = nodal[(first.id, dep[1])]
            loss_in = _junction_loss(tr, res, tr.branch_of_port[(first.id, dep[1])],
                                     at_start=True, junction=_title(first))
            p_in = p_node_in - loss_in
        else:
            m, p_in = v_in["mass_flow"], v_in["pressure_in"]
        if arr:
            p_node_out, m_out = nodal[(last.id, arr[1])]
            loss_out = _junction_loss(tr, res, tr.branch_of_port[(last.id, arr[1])],
                                      at_start=False, junction=_title(last))
            p_out = p_node_out + loss_out
        else:
            p_out, m_out = v_out["pressure_out"], v_out.get("mass_flow", float("nan"))
        m, p_in, p_out, m_out = float(m), float(p_in), float(p_out), float(m_out)
    except (KeyError, TypeError, ValueError):
        raise BranchEquivalentError(
            "entrée %r ou sortie %r hors du réseau résolu" % (_title(first), _title(last)))
    dp_nodes = None
    if dep or arr:
        dp_nodes = ((p_node_in if dep else p_in) - (p_node_out if arr else p_out))
    if not m > 0.0:
        raise BranchEquivalentError("débit d'entrée nul ou inverse (%g kg/s)" % m)
    if not abs(m_out - m) <= rel_tol_series * m:
        # une partie du débit quitte la branche par une autre condition
        # limite (dérivation, vanne trois voies vers un autre réseau) : ce
        # n'est plus un dipôle, aucun Kv ne la résume
        raise BranchEquivalentError(
            "débit de sortie %.6g kg/s pour %.6g en entrée : la branche n'est pas "
            "un dipôle (dérivation vers une autre condition limite)" % (m_out, m))

    by_id = {c.id: c for c in model.components}
    if internal_pumps not in ("refuse", "include"):
        raise ValueError("internal_pumps : 'refuse' ou 'include', reçu %r" % (internal_pumps,))
    pumps, rise, internes, serie = [], 0.0, [], set()
    for cid in sorted(inside):
        c = by_id[cid]
        if c.type != "hydraulic.pump":
            continue
        v = values_of.get(cid) or {}
        mp = float(v.get("mass_flow", 0.0))
        if abs(mp - m) > rel_tol_series * max(abs(m), 1e-12):
            if internal_pumps == "include":
                internes.append(_title(c))
                continue
            raise BranchEquivalentError(
                "pompe %r hors du chemin série de la branche (%.6g kg/s pour %.6g) : "
                "équivalent « pompe + charge » non défini (internal_pumps='include' "
                "pour la garder dans la boîte noire)" % (_title(c), mp, m))
        rise += float(v["pressure_out"]) - float(v["pressure_in"])
        pumps.append(_title(c))
        serie.add(cid)

    dp_branch = p_in - p_out
    dp_passive = dp_branch + rise
    if not dp_passive > 0.0:
        raise BranchEquivalentError("perte de charge passive non positive (%g Pa)" % dp_passive)
    q_m3h = m / net.rho * 3600.0
    ctx = FlowContext(net.rho, net.mu, {}, kv_rho_ref=getattr(net, "kv_rho_ref", None))
    gf = kv_density_factor(ctx)
    # inverse exact de KvElement.dp : dp = Gf . (Q / Kv)^2 . 1e5
    kv = q_m3h / math.sqrt(dp_passive / (gf * 1.0e5))

    # thermique : enthalpies des ports d'entrée et de sortie de la branche
    # (sur une jonction de sortie : le courant de la liaison d'arrivée, AVANT
    # mélange ; sur une jonction d'entrée : l'état du nœud, que le départ porte)
    if arr:
        st_out = port_states.get("%s.%s" % (arr[0], arr[2])) or {}
    else:
        st_out = port_states.get("%s.output_0" % last.id) or {}
    if dep:
        st_in = port_states.get("%s.%s" % (first.id, dep[1])) or {}
    else:
        up = [p for p in preds.get(first.id, []) if p not in inside]
        st_in = (port_states.get("%s.output_0" % up[0]) or {}) if len(up) == 1 else {}
    h_in, h_out = st_in.get("enthalpy"), st_out.get("enthalpy")
    power_net = None if h_in is None or h_out is None else m * (h_in - h_out) / 1e3
    # Avec pompe(s) : l'eau sort de la pompe plus chaude de ṁ·Δh_pompe (le
    # solveur l'impute au fluide) ; la scène agrégée GARDE la pompe, la charge
    # équivalente doit donc prélever la puissance des seuls éléments passifs.
    pump_heat = 0.0
    for cid in sorted(inside):
        if cid not in serie or power_net is None:
            continue
        amont = preds.get(cid, [])
        h_a = (port_states.get("%s.output_0" % amont[0]) or {}).get("enthalpy")             if len(amont) == 1 else None
        h_b = (port_states.get("%s.output_0" % cid) or {}).get("enthalpy")
        if h_a is None or h_b is None:
            power_net = None                  # non mesurable : None, pas 0
            break
        pump_heat += m * (h_b - h_a) / 1e3
    power = None if power_net is None else power_net + pump_heat
    t_in = st_in.get("temperature")
    t_out = st_out.get("temperature")
    t_in_C = None if t_in is None else t_in - 273.15
    t_out_C = None if t_out is None else t_out - 273.15

    ua = None
    if t_ambient_C is not None and pumps:
        raise BranchEquivalentError(
            "UA équivalent non défini pour une branche à pompe : l'eau entre "
            "dans la charge à la température de refoulement, pas à celle de "
            "l'entrée de branche -- utiliser la puissance (power_kW)")
    if t_ambient_C is not None and power is not None and t_in is not None:
        from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI
        fluid = st_in.get("fluid")
        p_ref = st_in.get("pressure", p_in)
        h_amb = ThermoPropsSI("H", "T", float(t_ambient_C) + 273.15, "P", p_ref, fluid)
        q_max = m * (h_in - h_amb)                      # W
        eps = power * 1e3 / q_max if q_max else float("nan")
        if not 0.0 < eps < 1.0:
            raise BranchEquivalentError(
                "UA non défini : efficacité %.4g hors ]0 ; 1[ (T ambiante %g °C)"
                % (eps, t_ambient_C))
        cp = (h_in - h_amb) / (t_in - (float(t_ambient_C) + 273.15))
        ua = -m * cp * math.log(1.0 - eps) / 1e3        # kW/K

    return BranchEquivalent(
        flow_m3h=q_m3h, mass_flow=m, dp_branch_Pa=dp_branch, pump_rise_Pa=rise,
        pump_heat_kW=pump_heat,
        dp_passive_Pa=dp_passive, kv=kv, gf=gf, power_kW=power,
        t_in_C=t_in_C, t_out_C=t_out_C, ua_kW_K=ua,
        t_ambient_C=None if t_ambient_C is None else float(t_ambient_C),
        pumps=tuple(pumps), internal_pumps=tuple(internes),
        inlet=_title(first), outlet=_title(last),
        dp_nodes_Pa=dp_nodes, junction_loss_Pa=loss_in + loss_out,
        departure=_title(by_id[dep[0]]) if dep else "",
        arrival=_title(by_id[arr[0]]) if arr else "")
