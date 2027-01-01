# -*- coding: utf-8 -*-
"""Types de sockets qui ne portent PAS de courant de procédé.

* 5 : signal (bus de signaux, liaison bidirectionnelle, menu de mapping) ;
* 7 : chaleur (port de chaleur : température de surface + flux), reliée
  seulement à une autre socket de chaleur et résolue en réseau thermique
  (``HeatTransfer.ThermalNetwork``), jamais propagée de nœud en nœud.

Les deux sont exclus du graphe de procédé (évaluation aval, analyse de scène,
tableau des courants) ; seul le type 5 a le comportement « signal ».
"""
SIGNAL_SOCKET_TYPE = 5
HEAT_SOCKET_TYPE = 7
NON_PROCESS_SOCKET_TYPES = (SIGNAL_SOCKET_TYPE, HEAT_SOCKET_TYPE)


def is_non_process(socket) -> bool:
    """Vrai pour une socket de signal ou de chaleur (hors graphe de procédé)."""
    return getattr(socket, "socket_type", None) in NON_PROCESS_SOCKET_TYPES


def is_heat(socket) -> bool:
    return getattr(socket, "socket_type", None) == HEAT_SOCKET_TYPE
