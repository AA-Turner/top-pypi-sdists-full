# -*- coding: utf-8 -*-
"""Nœud Tour de refroidissement (CoolingTower) : rejet de chaleur de l'eau vers
l'air par évaporation (méthode de Merkel).

Entrée = eau chaude, Sortie = eau froide. L'air est décrit par paramètres
(bulbe humide). Mode « demande » (défaut) : la température d'eau froide visée
`To` fixe le KaV/L requis. Mode « rating » (2026-12-02) : la caractéristique de
la tour KaV/L = C·(L/G)^n est imposée et la température d'eau froide est
calculée (modèle validé en rating contre Jaber & Webb 1989 p. 842 : 25,05 °C
pour 25 °C)."""

MODES = ["Demande (T eau froide visée)", "Rating (caractéristique C·(L/G)^n)"]

from PyqtSimulator.calc_conf import register_node, OP_NODE_COOLING_TOWER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.CoolingTower.CoolingTower import Object as CoolingTower
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_COOLING_TOWER)
class CalcNode_CoolingTower(CalcNode):
    icon = "icons/iso_cooling_tower.svg"
    op_code = OP_NODE_COOLING_TOWER
    op_title = "Tour de refroidissement"
    content_label_objname = "calc_node_cooling_tower"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 420
    CHOICES = [
        ("mode", "Mode", MODES, MODES[0]),
    ]
    FIELDS = [
        ("to", "T° eau froide visée (°C)", 29.0),
        ("twb", "T° bulbe humide air (°C)", 21.0),
        ("lg", "Rapport L/G (-)", 1.0),
        ("tc", "Caractéristique C (rating) (-)", 1.3),
        ("tn", "Exposant n (rating, ASHRAE -0,55..-0,65)", -0.6),
    ]
    RESULTS = [
        ("kavl", "KaV/L requis / disponible (-)"),
        ("tout", "T° eau froide (°C)"),
        ("range", "Range (K)"),
        ("approach", "Approche (K)"),
        ("q", "Puissance rejetée (kW)"),
        ("evap", "Évaporation (kg/s)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        M = CoolingTower()
        Fluid_connect(M.Inlet, a)
        if self.choice("mode", MODES[0]) == MODES[0]:
            M.To_degC = self.num("to")
        else:
            M.To_degC = None
            M.tower_C = self.num("tc")
            M.tower_n = self.num("tn")
        M.wet_bulb_degC = self.num("twb")
        M.LG = self.num("lg")
        M.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = M
        self.show_result("kavl", fmt(M.KaV_L, "%.3f"))
        self.show_result("tout", fmt(M.wet_bulb_degC + M.approach_K, "%.2f"))
        self.show_result("range", fmt(M.range_K, "%.2f"))
        self.show_result("approach", fmt(M.approach_K, "%.2f"))
        self.show_result("q", fmt(M.Q_flow, "%.3f", 1e-3))
        self.show_result("evap", fmt(M.evaporation_kgs, "%.4f"))
        self.value = fluid_out(M.Outlet)
        return self.value
