# -*- coding: utf-8 -*-
"""Nœud Séparateur liquide/vapeur (Separator_Simple).

Sortie 1 = liquide saturé, Sortie 2 = vapeur saturée (à la pression d'entrée).

Ancien nœud, gardé pour ouvrir les scènes enregistrées. Hors palette
(`calc_conf.OPCODES_HORS_PALETTE`) depuis le 24/12/2026 (VB167) : le séparateur est le
nœud 380 « Ballon de flash / séparateur », réglé sur la pression d'entrée. Même modèle
(`Separator_Simple.Object` est `FlashTank.Object` sans détente) : mêmes valeurs."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SEPARATOR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Fittings import Separator_Simple
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_SEPARATOR)
class CalcNode_Separator(CalcNode):
    icon = "icons/iso_separateur.svg"
    op_code = OP_NODE_SEPARATOR
    op_title = "Séparateur liq/vap"
    content_label_objname = "calc_node_separator"

    INPUTS = [2]
    OUTPUTS = [1, 1]
    # Sortie 0 = liquide -> milieu / tout en bas ; sortie 1 = vapeur -> montée de 10 px.
    SOCKET_POS_OUTPUTS = [("center", 100), ("right", 50, 0, -10)]
    HEIGHT = 260
    FIELDS = []
    RESULTS = [
        ("x", "Titre vapeur entrée (-)"),
        ("tsat", "T° saturation (°C)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        M = Separator_Simple.Object()
        Fluid_connect(M.Inlet, a)
        M.calculate()
        self._signal_model = M
        self.show_result("x", fmt(M.x, "%.4f"))
        self.show_result("tsat", fmt(M.T_sat_degC, "%.2f"))
        self.value = [fluid_out(M.Outlet_liquid), fluid_out(M.Outlet_vapor)]
        return self.value
