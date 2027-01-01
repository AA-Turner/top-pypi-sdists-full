# -*- coding: utf-8 -*-
"""Inventaire des flux thermiques d'une scene simulee, pour l'etude de pincement.

POURQUOI CE MODULE
------------------
`PinchAnalysis.Object` attend une table de flux (`name`, `Ti`, `To`, `mCp`,
`dTmin2`, `integration`) que l'utilisateur saisissait a la main. Or les flux
existent deja : chaque modele simule connait ses temperatures d'entree et de
sortie et son debit. Ce module les RELEVE sur les modeles, l'utilisateur n'ayant
plus qu'a choisir ceux qu'il integre -- comme on desactive un flux dans ProSim.

Il est HEADLESS (invariant #5 du depot) : aucun import Qt. Le noeud
PyqtSimulator n'en est qu'une surcouche d'affichage et de selection.

UNITES -- la convention de `PinchAnalysis` et non celle des modeles :
    Ti, To     en DEGRES CELSIUS     (les modeles portent des kelvins)
    mCp        en kW/K               (les modeles portent des W)
    dTmin2     en K, DEMI-approche   (dTmin2 = dTmin / 2, decalage de chaque flux)

CE QUI EST MESURE, CE QUI EST APPROCHE
--------------------------------------
`mCp` est un mCp EQUIVALENT : mCp = |m.(h_in - h_out)| / |T_in - T_out|. Il
restitue EXACTEMENT l'enthalpie du flux (donc les besoins en utilites et la
recuperation, qui sont les resultats de l'etude), mais il LINEARISE la courbe du
flux entre ses deux extremites. L'ecart est reel des que cp varie fortement ou
qu'il y a un changement d'etat : le flux est alors marque `linearized=True`
(et `phase_change=True`), il n'est pas corrige en silence. Segmenter un tel flux
en plusieurs tronçons reste a la charge de l'appelant.
"""

from dataclasses import dataclass, field, replace
from typing import Any, Dict, List, Optional, Sequence

import pandas as pd

#: Au-dela de cet ecart relatif entre les cp des deux extremites, le mCp
#: equivalent ne represente plus une droite : le flux est marque linearise.
LINEARIZATION_CP_TOLERANCE = 0.05

#: Une difference de temperature plus petite que ceci est traitee comme nulle :
#: un flux isotherme (condensation, vaporisation) n'a PAS de mCp fini.
ISOTHERMAL_TOLERANCE_K = 1e-6


class IsothermalStreamError(ValueError):
    """Flux a temperature constante : son mCp est infini, pas grand.

    Un palier de condensation ou de vaporisation echange une enthalpie a
    temperature fixe. La methode du pincement le represente par un tronçon
    horizontal de la courbe composite, pas par un mCp -- et aucune valeur de
    mCp ne peut en tenir lieu. L'appelant doit le declarer explicitement
    (tronçon a enthalpie imposee) plutot que de recevoir un nombre invente.
    """


@dataclass
class ThermalStream:
    """Un flux thermique candidat a l'integration energetique."""

    name: str
    Ti: float                      # degC
    To: float                      # degC
    mCp: float                     # kW/K, toujours POSITIF
    dTmin2: float = 5.0            # K (demi-approche)
    integration: bool = True       # decoche => exclu de l'etude (comme ProSim)
    kind: str = "process"          # 'process' | 'utility' | 'ambient'
    source: str = ""               # noeud/modele d'ou vient le flux
    fluid: Optional[str] = None
    mass_flow: Optional[float] = None   # kg/s
    duty_kW: Optional[float] = None     # |Q| echange sur le flux
    linearized: bool = False
    phase_change: bool = False
    note: str = ""
    id: Optional[int] = None

    @property
    def stream_type(self) -> str:
        """'HS' (chaud, a refroidir) ou 'CS' (froid, a rechauffer)."""
        return "HS" if self.Ti > self.To else "CS"


def _celsius(value_K):
    return None if value_K is None else float(value_K) - 273.15


class UnknownPortUnitError(ValueError):
    """Type de port dont l'unite de temperature n'est pas connue.

    Deviner l'unite serait pire que refuser : un flux releve 273 K trop froid
    passe inapercu dans une table, et fausse toute l'etude de pincement.
    """


#: Ports dont `T` est en KELVIN (convention de `ThermodynamicCycles`).
PORTS_EN_KELVIN = ('FluidPort',)

#: Ports dont `T` est en DEGRES CELSIUS (convention de `AHU`, air humide).
#: Decouvert a l'it. 44 en branchant l'inventaire sur une scene reelle : une
#: batterie chaude 5 degC -> 35 degC etait relevee a -268 / -238 degC.
PORTS_EN_CELSIUS = ('AirPort',)

#: Meme histoire pour l'ENTHALPIE, et elle se voyait encore moins : les ports
#: de `ThermodynamicCycles` la portent en J/kg, ceux de `AHU` en kJ/kg. Le mCp
#: d'une batterie sortait 1 000 fois trop petit -- un flux qui ne pese rien
#: dans une etude de pincement, donc une conclusion fausse sans message
#: d'erreur.
PORTS_ENTHALPIE_JOULE = ('FluidPort',)
PORTS_ENTHALPIE_KILOJOULE = ('AirPort',)


def _enthalpie_J_par_kg(port):
    """Enthalpie specifique du port, ramenee en J/kg.

    Refuse un type de port dont l'unite n'est pas declaree : un facteur 1 000
    sur un mCp ne se voit pas dans une table, il fausse l'etude en silence.
    """
    h = getattr(port, "h", None)
    if h is None:
        return None
    famille = type(port).__name__
    if famille in PORTS_ENTHALPIE_JOULE:
        return float(h)
    if famille in PORTS_ENTHALPIE_KILOJOULE:
        return float(h) * 1.0e3
    raise UnknownPortUnitError(
        "Port de type %r : l'unite de son enthalpie n'est pas declaree. "
        "Les ports de ThermodynamicCycles la portent en J/kg, ceux de AHU en "
        "kJ/kg ; deviner ferait un facteur 1 000 sur le mCp du flux. Inscrire "
        "le type dans `stream_inventory.PORTS_ENTHALPIE_JOULE` ou "
        "`PORTS_ENTHALPIE_KILOJOULE`." % famille)


def _temperature_degC(port):
    """Temperature du port en degC, recalculee si le port ne la porte pas.

    Cas courant et non pathologique : l'appelant ecrit `.P` PUIS `.h`. Le flash
    declenche par le setter de P a eu lieu AVANT que h ne soit connu, et `T`
    reste a None sur les entrees -- c'est ce qui arrive a tout echangeur dont on
    pose l'etat d'entree a la main. On redemande la temperature AU PORT, qui
    seul sait quel backend l'evalue (coolprop, melange, solution, gaz humide) :
    la recalculer ici en ThermoPropsSI ferait un contresens sur un melange.
    """
    T = getattr(port, "T", None)
    if T is None:
        try:
            port.calculate_properties()
        except Exception:
            return None
        T = getattr(port, "T", None)
    if T is None:
        return None

    famille = type(port).__name__
    if famille in PORTS_EN_CELSIUS:
        return float(T)
    if famille in PORTS_EN_KELVIN:
        return _celsius(T)
    raise UnknownPortUnitError(
        "Port de type %r : l'unite de sa temperature n'est pas declaree. "
        "Les ports de ThermodynamicCycles portent des KELVINS, ceux de AHU "
        "des DEGRES CELSIUS ; deviner ferait un ecart de 273 K sur le flux, "
        "invisible dans une table. Inscrire le type dans "
        "`stream_inventory.PORTS_EN_KELVIN` ou `PORTS_EN_CELSIUS`."
        % famille)


def _port_cp(port):
    cp = getattr(port, "cp", None)
    try:
        return float(cp) if cp else None
    except (TypeError, ValueError):
        return None


def _port_quality(port):
    q = getattr(port, "Q", None)
    try:
        q = float(q)
    except (TypeError, ValueError):
        return None
    return q if 0.0 <= q <= 1.0 else None


def stream_from_ports(name, inlet, outlet, dTmin2=5.0, kind="process",
                      source="", mass_flow=None):
    """Releve un flux thermique sur un couple de ports (entree, sortie).

    Rend ``None`` quand le couple ne porte pas de flux exploitable (port non
    renseigne, debit nul, ou enthalpie identique : rien n'est echange). Rendre
    un flux a duty nul encombrerait la liste sans rien apporter a l'etude.
    """
    if inlet is None or outlet is None:
        return None
    T_in, T_out = _temperature_degC(inlet), _temperature_degC(outlet)
    h_in, h_out = _enthalpie_J_par_kg(inlet), _enthalpie_J_par_kg(outlet)
    m = mass_flow if mass_flow is not None else getattr(inlet, "F", None)
    if None in (T_in, T_out, h_in, h_out) or m in (None, 0):
        return None
    m = float(m)
    duty_W = abs(m * (float(h_in) - float(h_out)))
    if duty_W == 0.0:
        return None

    delta_T = abs(T_in - T_out)
    if delta_T <= ISOTHERMAL_TOLERANCE_K:
        raise IsothermalStreamError(
            "flux isotherme %r a %.2f degC (%.3f kW echanges) : un palier de "
            "changement d'etat n'a pas de mCp fini, il se declare comme un "
            "tronçon a enthalpie imposee." % (name, T_in, duty_W / 1e3))

    cp_in, cp_out = _port_cp(inlet), _port_cp(outlet)
    linearise = False
    if cp_in and cp_out:
        moyen = 0.5 * (cp_in + cp_out)
        linearise = abs(cp_in - cp_out) / moyen > LINEARIZATION_CP_TOLERANCE
    q_in, q_out = _port_quality(inlet), _port_quality(outlet)
    diphasique = any(q is not None and 0.0 < q < 1.0 for q in (q_in, q_out))

    note = ""
    if diphasique:
        note = "changement d'etat : mCp equivalent, courbe du flux linearisee"
    elif linearise:
        note = "cp variable entre les extremites : courbe du flux linearisee"

    return ThermalStream(
        name=name, Ti=T_in, To=T_out,
        mCp=duty_W / delta_T / 1e3,
        dTmin2=float(dTmin2), kind=kind, source=source,
        fluid=getattr(inlet, "fluid", None), mass_flow=m,
        duty_kW=duty_W / 1e3,
        linearized=bool(linearise or diphasique),
        phase_change=bool(diphasique), note=note,
    )


# ---------------------------------------------------------------------------
# Ce qui est un flux integrable, et ce qui n'en est pas un
#
# Tout couple (entree, sortie) dont la temperature varie n'est PAS un flux de
# l'etude de pincement. Un compresseur porte son air de 20 a 288 degC : le
# prendre pour un flux froid ferait dimensionner 186 kW de chauffage qui
# n'existent pas -- la temperature y monte par le TRAVAIL, pas par un echange.
# Ce qui se recupere en aval d'un compresseur, c'est le flux de son
# REFROIDISSEUR, qui est un echangeur et sera releve comme tel.
#
# D'ou trois familles, et aucune devinette pour la troisieme.
# ---------------------------------------------------------------------------

#: Temperature pilotee par un travail (ou une detente) : AUCUN flux integrable.
WORK_MODELS = frozenset({
    "Compressor", "Pump", "Turbine", "Expansion_Valve", "Ejector",
    "GasTurbine", "ReciprocatingEngine", "Fan", "Valve3Way",
    "DirectionalControl", "Mixer", "Source", "Sink", "Sensor",
})

#: Modeles dont la raison d'etre EST l'echange de chaleur : flux integrable,
#: coche par defaut.
HEAT_EXCHANGE_MODELS = frozenset({
    "HEX", "TwoStreamSteadyHEX", "SingleStreamBalanceSetpointHEX",
    "SingleStreamSurfaceDesignHEX", "TwoStreamDiscretizedCounterflowHEX",
    "AirCoolerDesignHEX", "SolutionHEX", "BoreholeHeatExchanger",
    "Condenser", "Evaporator", "Desuperheater", "CoolingTower",
    "HeatingCoil", "CoolingCoil", "Absorber", "Desorber",
    "MultiEffectEvaporator", "SolarThermalCollector", "Frost",
})


def classify(model) -> str:
    """'work' (aucun flux), 'process' (flux coche) ou 'unclassified'.

    Un modele inconnu n'est ni ecarte ni integre d'office : son flux est releve
    mais DECOCHE, et c'est l'utilisateur qui tranche -- comme il desactive un
    flux dans ProSim. Deviner a sa place serait fabriquer un besoin d'utilite."""
    noms = {type(model).__name__, type(model).__module__.rsplit(".", 1)[-1]}
    if noms & WORK_MODELS:
        return "work"
    if noms & HEAT_EXCHANGE_MODELS:
        return "process"
    return "unclassified"


#: Couples (entree, sortie) reconnus sur un modele, dans l'ordre d'essai. Un
#: echangeur porte DEUX flux ; un composant a deux ports n'en porte qu'un.
PORT_PAIRS = (
    ("Inlet", "Outlet", ""),
    ("Inlet_hot", "Outlet_hot", " (chaud)"),
    ("Inlet_cold", "Outlet_cold", " (froid)"),
    ("hot_Inlet", "hot_Outlet", " (chaud)"),
    ("cold_Inlet", "cold_Outlet", " (froid)"),
    ("Inlet1", "Outlet1", " (1)"),
    ("Inlet2", "Outlet2", " (2)"),
    ("Solution_Inlet", "Outlet", " (solution)"),
    ("port_hot_a", "port_cold_b", " (production)"),
    ("port_cold_a", "port_hot_b", " (distribution)"),
)


def streams_of_model(model, name=None, dTmin2=5.0, skip_isothermal=True):
    """Tous les flux thermiques que porte un modele, par ses couples de ports.

    `skip_isothermal` ecarte les paliers de changement d'etat au lieu de lever :
    un inventaire de scene ne doit pas echouer parce qu'un condenseur s'y
    trouve. Le flux ecarte est rendu visible par `isothermal_streams()`.
    """
    base = name or type(model).__module__.rsplit(".", 1)[-1]
    famille = classify(model)
    if famille == "work":
        return []          # la temperature y vient du travail : rien a integrer
    flux = []
    for entree, sortie, suffixe in PORT_PAIRS:
        inlet, outlet = getattr(model, entree, None), getattr(model, sortie, None)
        if inlet is None or outlet is None:
            continue
        try:
            s = stream_from_ports(base + suffixe, inlet, outlet, dTmin2=dTmin2,
                                  source=base, kind=famille)
        except IsothermalStreamError:
            if skip_isothermal:
                continue
            raise
        if s is not None:
            if famille == "unclassified":
                s.integration = False
                s.note = ("modele non classe : a cocher si ce flux echange "
                          "vraiment de la chaleur" + (" ; " + s.note if s.note else ""))
            flux.append(s)
    return flux


def isothermal_streams(model, name=None):
    """Paliers isothermes d'un modele : ce que `streams_of_model` a ecarte.

    Ils ne sont pas negligeables -- un condenseur peut porter l'essentiel de la
    chaleur disponible d'un site. Les rendre visibles evite qu'ils disparaissent
    de l'etude sans que personne ne le sache."""
    base = name or type(model).__module__.rsplit(".", 1)[-1]
    paliers = []
    for entree, sortie, suffixe in PORT_PAIRS:
        inlet, outlet = getattr(model, entree, None), getattr(model, sortie, None)
        if inlet is None or outlet is None:
            continue
        try:
            stream_from_ports(base + suffixe, inlet, outlet, source=base)
        except IsothermalStreamError as exc:
            paliers.append((base + suffixe, str(exc)))
    return paliers


def ambient_cooling_stream(name, T_from_degC, T_ambient_degC, mCp_kW_K,
                           dTmin2=5.0):
    """Flux de refroidissement vers l'AMBIANCE (aerorefrigerant, tour, air).

    C'est une UTILITE froide, pas un flux de procede : elle ne se recupere pas,
    elle absorbe ce que l'integration n'a pas pu placer. `kind='ambient'` la
    distingue pour que l'etude ne la compte pas comme une source de chaleur
    valorisable."""
    if T_from_degC <= T_ambient_degC:
        raise ValueError(
            "refroidissement vers l'ambiance impossible : depart %.2f degC "
            "sous l'ambiance %.2f degC" % (T_from_degC, T_ambient_degC))
    return ThermalStream(
        name=name, Ti=float(T_from_degC), To=float(T_ambient_degC),
        mCp=float(mCp_kW_K), dTmin2=float(dTmin2), kind="ambient",
        source="ambiance",
        duty_kW=float(mCp_kW_K) * (T_from_degC - T_ambient_degC),
        note="utilite froide : absorbe la chaleur non integree",
    )


def inventory(models, dTmin2=5.0, names=None):
    """Releve les flux de plusieurs modeles, numerotes dans l'ordre de decouverte.

    `models` : iterable de modeles, ou de couples (nom, modele)."""
    flux: List[ThermalStream] = []
    for indice, entree in enumerate(models):
        if isinstance(entree, (tuple, list)) and len(entree) == 2:
            nom, modele = entree
        else:
            nom, modele = (names[indice] if names else None), entree
        flux.extend(streams_of_model(modele, name=nom, dTmin2=dTmin2))
    for numero, s in enumerate(flux, start=1):
        s.id = numero
    return flux


def to_dataframe(streams: Sequence[ThermalStream]) -> pd.DataFrame:
    """Table attendue par `PinchAnalysis.Object` (colonnes `id`, `name`, `mCp`,
    `Ti`, `To`, `dTmin2`, `integration`), enrichie des colonnes de tracabilite
    que le solveur ignore mais que l'interface affiche."""
    lignes = []
    for numero, s in enumerate(streams, start=1):
        lignes.append({
            "id": s.id if s.id is not None else numero,
            "name": s.name, "mCp": s.mCp, "Ti": s.Ti, "To": s.To,
            "dTmin2": s.dTmin2, "integration": bool(s.integration),
            "StreamType": s.stream_type, "kind": s.kind, "source": s.source,
            "fluid": s.fluid, "mass_flow_kgs": s.mass_flow,
            "duty_kW": s.duty_kW, "linearized": s.linearized,
            "phase_change": s.phase_change, "note": s.note,
        })
    return pd.DataFrame(lignes, columns=[
        "id", "name", "mCp", "Ti", "To", "dTmin2", "integration", "StreamType",
        "kind", "source", "fluid", "mass_flow_kgs", "duty_kW", "linearized",
        "phase_change", "note"])


def select(streams: Sequence[ThermalStream], names_integrated) -> List[ThermalStream]:
    """Applique le choix de l'utilisateur : seuls les noms listes sont integres."""
    retenus = set(names_integrated or ())
    return [replace(s, integration=s.name in retenus) for s in streams]
