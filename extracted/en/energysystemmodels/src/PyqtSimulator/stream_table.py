# -*- coding: utf-8 -*-
"""Tableau des courants d'une scène PyqtSimulator.

Tout simulateur de flowsheet présente, à côté du schéma, la liste des courants
qui relient les équipements : d'où vient le courant, où il va, et son état
(fluide, débit, pression, enthalpie, température, titre). C'est la vue que
l'ingénieur relit, compare et exporte — le schéma seul oblige à ouvrir les
nœuds un par un.

Ce module est **sans widget** : `collect_streams(scene)` rend un
``pandas.DataFrame`` à partir de la scène, la fenêtre (`StreamTableDialog`)
se contente de l'afficher. Il est donc testable sans affichage.

Règles suivies :

* **Un courant = une sortie d'équipement**, pas une liaison. Une même sortie
  qui alimente un équipement et un capteur reste un seul courant ; les
  capteurs sont listés à part (colonne « Mesuré par ») et ne comptent pas
  comme destinations. Les liaisons de SIGNAL (régulation) ne sont pas des
  courants.
* **Lecture seule** : on lit la valeur déjà calculée de chaque sortie
  (`getOutputValue`), on ne relance aucun calcul. Un nœud invalide ou jamais
  calculé donne un courant « non calculé », avec des cases vides — jamais une
  valeur de constructeur prise pour un résultat.
* **Pas d'approximation silencieuse** (invariant n.2) : la température d'un
  fluide pur est demandée à CoolProp (P, h) ; celle d'un air humide à
  `air_humide.Air_T_db(h, w)` ; celle d'un mélange multi-constituants n'est
  affichée que si le courant la porte lui-même. Sinon la case reste vide et la
  colonne « État » dit pourquoi.
"""

from __future__ import annotations

import math

import pandas as pd

#: type des sockets de signal (liaisons de régulation, cf. calc_node_base)
SIGNAL_SOCKET_TYPE = 5

COLUMNS = [
    "Courant",
    "De",
    "Vers",
    "Mesuré par",
    "Fluide",
    "Débit (kg/s)",
    "P (bar)",
    "h (kJ/kg)",
    "T (°C)",
    "Titre vapeur (-)",
    "Phase",
    "État",
]

ETAT_OK = "calculé"

#: écart au titre 0 / 1 en deçà duquel un courant est dit saturé
SATURATION_TOL = 1e-6

#: libellés des phases rendues par `CoolProp.PhaseSI`
PHASES_FR = {
    "liquid": "liquide",
    "gas": "vapeur",
    "twophase": "diphasique",
    "supercritical": "supercritique",
    "supercritical_gas": "supercritique (gaz)",
    "supercritical_liquid": "supercritique (liquide)",
}
ETAT_NON_CALCULE = "non calculé"


def _is_sensor(node) -> bool:
    return bool(getattr(node, "SENSOR_TAP_PORT", False))


def _is_signal_edge(edge) -> bool:
    for sock in (getattr(edge, "start_socket", None), getattr(edge, "end_socket", None)):
        if sock is not None and getattr(sock, "socket_type", None) in (SIGNAL_SOCKET_TYPE, 7):
            return True                 # signal ou chaleur : pas un courant de fluide
    gr = getattr(edge, "grEdge", None)
    try:
        return bool(gr is not None and gr._is_signal_edge())
    except Exception:
        return False


def _oriented(edge):
    """(socket de sortie, socket d'entrée) d'une liaison, quel que soit le sens
    dans lequel elle a été tracée ; ``None`` si la liaison est incomplète."""
    a, b = getattr(edge, "start_socket", None), getattr(edge, "end_socket", None)
    if a is None or b is None:
        return None
    if getattr(a, "is_output", False) and not getattr(b, "is_output", False):
        return a, b
    if getattr(b, "is_output", False) and not getattr(a, "is_output", False):
        return b, a
    return None


def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _first_line(exc):
    """Première ligne non vide du message d'une exception (CoolProp lève
    parfois une ``ValueError`` au message VIDE)."""
    for line in str(exc).splitlines():
        if line.strip():
            return line.strip()[:120]
    return exc.__class__.__name__


def _fluid_label(head):
    if isinstance(head, dict):
        comp = head.get("composition") or {}
        if comp:
            parts = ", ".join("%s %.3g" % (k, v) for k, v in comp.items())
            return "Mélange (%s)" % parts
        return str(head.get("fluid") or "mélange")
    return str(head)


def stream_state(value):
    """Propriétés affichées d'un courant ``[fluide, F, P(bar), h(kJ/kg), ...]``.

    Rend un dictionnaire aux clés de `COLUMNS` (sauf Courant/De/Vers/Mesuré par).
    Les cases non déterminables valent ``None`` et « État » en donne la raison.
    """
    from PyqtSimulator.nodes.esm_node_helpers import is_air_payload

    out = {k: None for k in COLUMNS[4:]}
    if not value or not isinstance(value, (list, tuple)) or len(value) < 4:
        out["État"] = ETAT_NON_CALCULE
        return out

    head = value[0]
    F, P, h = _num(value[1]), _num(value[2]), _num(value[3])
    out["Débit (kg/s)"], out["P (bar)"], out["h (kJ/kg)"] = F, P, h
    if isinstance(head, dict) and head.get("backend") == "composition":
        out["Fluide"] = _fluid_label(head)
        out["h (kJ/kg)"] = None              # aucun modèle de propriétés sur ce courant
        T = _num(head.get("T"))
        if T is not None:
            out["T (°C)"] = T - 273.15
        out["État"] = ETAT_OK if T is not None else ETAT_OK + " ; T non portée par le courant (mélange)"
        return out
    if P is None or h is None:
        out["Fluide"] = _fluid_label(head)
        out["État"] = ETAT_NON_CALCULE
        return out

    notes = []
    if is_air_payload(value):
        w = _num(head)
        out["Fluide"] = "Air humide (w = %.2f g/kg as)" % w
        try:
            from AHU.air_humide import air_humide
            out["T (°C)"] = _num(air_humide.Air_T_db(h=h, w=w))
        except Exception as exc:  # pragma: no cover - dépend du modèle d'air
            notes.append("T non calculée : %s" % exc)
    elif isinstance(head, dict):
        out["Fluide"] = _fluid_label(head)
        t = _num(value[4]) if len(value) > 4 else None
        if t is not None:
            out["T (°C)"] = t
        else:
            notes.append("T non portée par le courant (mélange)")
    else:
        fluid = str(head)
        out["Fluide"] = fluid
        from CoolProp.CoolProp import PropsSI, PhaseSI
        Pa, Jkg = P * 1e5, h * 1e3
        try:
            out["T (°C)"] = PropsSI("T", "P", Pa, "H", Jkg, fluid) - 273.15
        except Exception as exc:
            notes.append("T non calculable (CoolProp : %s)" % _first_line(exc))
        # Titre et phase n'existent pas pour un fluide INCOMPRESSIBLE de
        # CoolProp (eau glycolée « INCOMP::MEG-30% ») : leur absence ne retire
        # pas la température, et ne se signale pas comme une erreur.
        if not fluid.upper().startswith("INCOMP::"):
            try:
                q = PropsSI("Q", "P", Pa, "H", Jkg, fluid)
                if 0.0 <= q <= 1.0:
                    out["Titre vapeur (-)"] = q
                phase = PhaseSI("P", Pa, "H", Jkg, fluid)
                out["Phase"] = PHASES_FR.get(phase, phase)
                # Aux bornes du dôme, CoolProp dit « twophase » : une sortie de
                # séparateur (titre 0 ou 1) est un liquide / une vapeur SATURÉS.
                if out["Titre vapeur (-)"] is not None:
                    if q >= 1.0 - SATURATION_TOL:
                        out["Phase"] = "vapeur saturée"
                    elif q <= SATURATION_TOL:
                        out["Phase"] = "liquide saturé"
            except Exception as exc:
                notes.append("phase non calculable (CoolProp : %s)" % _first_line(exc))
        else:
            out["Phase"] = "liquide (incompressible)"

    out["État"] = ETAT_OK if not notes else ETAT_OK + " ; " + " ; ".join(notes)
    return out


def _output_value(node, index):
    """Valeur DÉJÀ calculée d'une sortie, ou ``None`` (aucun recalcul)."""
    try:
        if node.isInvalid():
            return None
    except Exception:
        pass
    getter = getattr(node, "getOutputValue", None)
    if getter is None:
        return None
    try:
        return getter(index)
    except Exception:
        return None


def collect_streams(scene) -> pd.DataFrame:
    """Tableau des courants de `scene`, une ligne par sortie raccordée.

    Les courants sont numérotés S1, S2… dans l'ordre des nœuds de la scène puis
    des sockets de sortie : la numérotation est stable tant que la scène ne
    change pas. La colonne cachée ``_edges`` garde les liaisons du courant
    (pour les sélectionner sur le schéma) ; elle n'est pas exportée.
    """
    groups = {}
    order = []
    for edge in list(getattr(scene, "edges", []) or []):
        if _is_signal_edge(edge):
            continue
        pair = _oriented(edge)
        if pair is None:
            continue
        out_sock, in_sock = pair
        key = id(out_sock)
        if key not in groups:
            groups[key] = {"socket": out_sock, "to": [], "sensors": [], "edges": []}
            order.append(key)
        g = groups[key]
        g["edges"].append(edge)
        (g["sensors"] if _is_sensor(in_sock.node) else g["to"]).append(in_sock.node)

    node_rank = {id(n): i for i, n in enumerate(getattr(scene, "nodes", []) or [])}
    order.sort(key=lambda k: (node_rank.get(id(groups[k]["socket"].node), 1 << 30),
                              getattr(groups[k]["socket"], "index", 0)))

    rows = []
    for i, key in enumerate(order, start=1):
        g = groups[key]
        src = g["socket"].node
        n_out = len([s for s in getattr(src, "outputs", []) or []
                     if getattr(s, "socket_type", None) not in (SIGNAL_SOCKET_TYPE, 7)])
        de = src.title if n_out <= 1 else "%s [sortie %d]" % (src.title, g["socket"].index + 1)
        row = {
            "Courant": "S%d" % i,
            "De": de,
            "Vers": ", ".join(n.title for n in g["to"]) or "—",
            "Mesuré par": ", ".join(n.title for n in g["sensors"]),
        }
        row.update(stream_state(_output_value(src, g["socket"].index)))
        row["_edges"] = list(g["edges"])
        rows.append(row)
    return pd.DataFrame(rows, columns=COLUMNS + ["_edges"])


def export_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Le tableau tel qu'exporté (CSV, presse-papiers) : sans la colonne interne."""
    return df.drop(columns=["_edges"], errors="ignore")
