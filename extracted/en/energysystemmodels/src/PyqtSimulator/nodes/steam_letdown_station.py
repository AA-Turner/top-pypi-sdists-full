# -*- coding: utf-8 -*-
"""Nœud Station de détente vapeur (avec ou sans désurchauffe par injection).

Modèle : ``ThermodynamicCycles.Desuperheater.SteamLetdownStation`` (composé
Expansion_Valve + Mixer ; bilans de Varbanov, Doyle & Smith 2004, éq. 58-61).
Entrée 0 : vapeur HP ; entrée 1 : eau d'injection (bas). Pré-rempli avec la
détente HP 42 bara -> MP 9,6 bara de leur étude de cas (Fig. 24) et une
cible de 200 °C.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_STEAM_LETDOWN
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Desuperheater import SteamLetdownStation
from ThermodynamicCycles.Connect import Fluid_connect


# Option du 2026-12-12 (Turton 2018 Ex. 8.6) : vapeur saturee seche en sortie.
DSH_SATURATION = "Oui, jusqu'à saturation"


@register_node(OP_NODE_STEAM_LETDOWN)
class CalcNode_SteamLetdown(CalcNode):
    icon = "icons/iso_pulverisateur.svg"
    op_code = OP_NODE_STEAM_LETDOWN
    op_title = "Station de détente vapeur"
    content_label_objname = "calc_node_steam_letdown"

    SOCKET_POS_INPUTS = [("center", 50, -37, 0), ("center", 50, 0, 30)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    HEIGHT = 380
    CHOICES = [
        ("dsh", "Désurchauffe par injection",
         ["Oui", "Non", DSH_SATURATION], "Oui"),
    ]
    FIELDS = [
        ("pout", "Pression de sortie (bar)", 9.6),
        ("tout", "Température visée (°C)", 200.0),
    ]
    RESULTS = [
        ("mspray", "Eau injectée (kg/s)"),
        ("tvalve", "T après détente (°C)"),
        ("tout", "T de sortie (°C)"),
    ]
    SIGNAL_LABELS = {
        "m_spray": "Débit d'eau injectée (kg/s)",
        "T_after_valve_K": "Température après détente (K)",
        "T_out": "Température de sortie (K)",
    }

    def evalOperation(self, input1, input2):
        self._model = None
        s = SteamLetdownStation.Object()
        Fluid_connect(s.Inlet, make_fluid_port(input1))
        s.P_out = 1e5 * self.num("pout")
        dsh = self.choice("dsh", "Oui")
        if dsh in ("Oui", DSH_SATURATION):
            water_node, _idx = self.getInputWithSocketIndex(1)
            if water_node is not None:
                Fluid_connect(s.Water_Inlet, make_fluid_port(input2))
            s.T_out_K = ('saturation' if dsh == DSH_SATURATION
                         else self.num("tout") + 273.15)
        s.calculate()
        self._model = s
        self.show_result("mspray", fmt(s.m_spray, "%.4f"))
        self.show_result("tvalve", "%.2f" % (s.T_after_valve_K - 273.15))
        self.show_result("tout", "%.2f" % (s.T_out - 273.15))
        self.value = fluid_out(s.Outlet)
        return self.value
