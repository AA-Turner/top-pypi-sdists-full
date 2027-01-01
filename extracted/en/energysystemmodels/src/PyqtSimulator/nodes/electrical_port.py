# -*- coding: utf-8 -*-
"""Port **électrique** d'une scène : puissance apparente, en kVA.

Un port électrique transporte une puissance apparente ``S`` (kVA) dans le sens
d'écoulement (source → charge). Il n'est ni un port fluide (``FluidPort``) ni un
port de chaleur : il ne transporte pas d'état thermodynamique, seulement une
puissance et éventuellement la tension à laquelle elle est échangée.

``PortElectrique`` est le contrat échangé entre deux nœuds :

* ``S_kVA`` — puissance apparente, signe = sens d'écoulement (``> 0`` entre
  dans le nœud aval) ;
* ``P_kW``, ``Q_kvar`` — puissances active et réactive, dans le même sens. Sans
  réactif donné, ``Q = 0`` et ``P = S`` (cos φ = 1) ;
* ``U_V`` — tension à laquelle elle est échangée (0 = non précisée) ;
* ``amont`` — nom du nœud qui alimente, pour l'affichage.

Un nœud publie ``electrique_out(port)`` vers sa sortie et lit
``make_port_electrique(...)`` sur son entrée. Aucun modèle n'est calculé ici.
"""

import math

__all__ = ["PortElectrique", "PortElectriqueError", "make_port_electrique",
           "amonts_sur", "lire_entree", "electrique_out",
           "est_port_electrique", "kva"]


class PortElectriqueError(ValueError):
    """Entrée qui n'est pas un port électrique exploitable."""


class PortElectrique:
    """Puissance apparente échangée à travers une liaison électrique."""

    __slots__ = ("S_kVA", "U_V", "amont", "aval", "P_kW", "Q_kvar")

    def __init__(self, S_kVA=0.0, U_V=0.0, amont=None, aval=None, P_kW=None,
                 Q_kvar=0.0):
        self.S_kVA = float(S_kVA)
        self.P_kW = self.S_kVA if P_kW is None else float(P_kW)
        self.Q_kvar = float(Q_kvar)
        self.U_V = float(U_V)
        self.amont = amont
        self.aval = aval

    def copy(self):
        return PortElectrique(self.S_kVA, self.U_V, self.amont, self.aval,
                              self.P_kW, self.Q_kvar)

    def __repr__(self):
        return "PortElectrique(S = %.4g kVA, U = %.4g V, amont = %r)" % (
            self.S_kVA, self.U_V, self.amont)


def make_port_electrique(valeur, U_V=0.0, amont=None):
    """Construit un port depuis ce qu'un nœud amont a publié.

    Accepte : ``PortElectrique`` (copié), un nombre (kVA), ou ``None`` (= 0).
    Toute autre entrée lève ``PortElectriqueError`` avec le type reçu : une
    liaison fluide ou de chaleur branchée là est donc refusée explicitement.
    """
    if isinstance(valeur, PortElectrique):
        return valeur.copy()
    if valeur is None:
        return PortElectrique(0.0, U_V, amont)
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        raise PortElectriqueError(
            "port électrique attendu (PortElectrique ou puissance en kVA) ; "
            "reçu %s. Relier une sortie de type fluide ou chaleur à une entrée "
            "électrique n'a pas de sens." % type(valeur).__name__)
    return PortElectrique(float(valeur), U_V, amont)


def amonts_sur(node, sortie=0):
    """Valeurs publiées par les nœuds branchés sur la socket de sortie ``sortie``.

    ``node.eval(sortie)`` n'évalue que le **premier** lien ; les autres
    (socket multi-liens) sont lus à part : leurs puissances s'additionnent.
    """
    if node is None:
        return []
    valeurs = [node.eval(sortie)]
    socket = node.outputs[sortie] if sortie < len(node.outputs) else None
    for edge in list(getattr(socket, "edges", []) or []):
        if edge is None:
            continue
        autre = edge.end_socket if edge.start_socket is socket else edge.start_socket
        amont = getattr(autre, "node", None)
        if amont is None or autre not in amont.outputs:
            continue
        # Une arête qui porte un LIEN DE SIGNAL (ex. série chronologique ->
        # puissance des charges) n'est pas une branche électrique : sur un nœud
        # dont l'unique socket de sortie sert aussi aux signaux, sa valeur était
        # additionnée à la puissance (2026-12-02, +46,5 kVA sur l'exemple PV).
        from PyqtSimulator.nodes.signal_bus import links_between
        if links_between(getattr(node, "scene", None), node, amont):
            continue
        valeurs.append(amont.eval(amont.outputs.index(autre)))
    return valeurs


def lire_entree(sources):
    """Port électrique lu sur une entrée, ou ``None`` si l'entrée n'apporte rien.

    ``sources`` : valeurs publiées par les nœuds amont branchés sur l'entrée
    (aucune si la socket est libre). Rend ``None`` quand l'entrée est libre ou
    quand tous ses amonts publient ``None`` : le nœud applique alors ses
    propres champs. Une sortie scalaire (``0,0`` d'une source de séries, par
    exemple) n'est **pas** interprétée comme « 0 kVA imposé » — c'est un nœud
    qui ne publie pas de puissance électrique.
    """
    ports = [make_port_electrique(v) for v in sources if v is not None]
    if not ports:
        return None
    if len(ports) == 1:
        return ports[0]
    # plusieurs amonts sur la même entrée : leurs puissances s'additionnent
    noms = " + ".join(p.amont or "?" for p in ports)
    if any(p.Q_kvar for p in ports):       # cos φ différents : P et Q à part
        p_tot, q_tot = sum(p.P_kW for p in ports), sum(p.Q_kvar for p in ports)
        s = math.copysign(math.hypot(p_tot, q_tot), p_tot if p_tot else q_tot)
        return PortElectrique(s, ports[0].U_V, amont=noms, P_kW=p_tot, Q_kvar=q_tot)
    total = sum(p.S_kVA for p in ports)
    return PortElectrique(total, ports[0].U_V, amont=noms)


def electrique_out(port):
    """Valeur publiée par un nœud sur sa sortie électrique."""
    if not isinstance(port, PortElectrique):
        raise PortElectriqueError("electrique_out : PortElectrique attendu, reçu %s."
                                  % type(port).__name__)
    return port.copy()


def est_port_electrique(valeur):
    """Vrai si la valeur peut alimenter une entrée électrique."""
    return isinstance(valeur, (PortElectrique, int, float)) and not isinstance(
        valeur, bool)


def kva(valeur, mine=0.0):
    """Lecture défensive d'une consigne en kVA saisie dans un champ.

    Renvoie une valeur signée (le signe porte le sens d'écoulement) : c'est au
    modèle, pas à la lecture, de plafonner.
    """
    try:
        s = float(str(valeur).replace(",", "."))
    except (TypeError, ValueError):
        raise PortElectriqueError("valeur en kVA illisible : %r" % (valeur,))
    if s < 0.0 < mine:
        raise PortElectriqueError("valeur en kVA négative là où elle doit être "
                                  "positive : %r" % (valeur,))
    return s
