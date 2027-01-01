# -*- coding: utf-8 -*-
"""Nœud Condenseur : condensation avec sous-refroidissement imposé."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_COND
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Condenser import Condenser
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_COND)
class CalcNode_Cond(CalcNode):
    LAYOUT_ROLE = "condenseur"   # « Arranger » : voir scene_cycle_frigo
    icon = "icons/iso_condenseur.svg"
    op_code = OP_NODE_COND
    op_title = "Condenseur"
    content_label_objname = "calc_node_cond"
    SOCKET_POS_INPUTS = [("center", 50, 0, 30)]
    SOCKET_POS_OUTPUTS = [("center", 50, 0, -30)]

    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 210
    FIELDS = [
        ("subcooling", "subcooling", 0.01),
    ]
    RESULTS = [
        ("tcond", "Tcond(°C)"),
        ("qcond", "Q_cond (kW)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        COND = Condenser.Object()
        Fluid_connect(COND.Inlet, a)
        COND.subcooling = self.num("subcooling")
        COND.calculate()
        # Le modele est CONSERVE sur le noeud : l'etude de pincement releve les
        # flux thermiques de la scene en lisant `_model` de chaque noeud
        # (`PinchAnalysis.stream_inventory`). Un modele jete apres calcul est
        # un flux invisible pour l'integration energetique.
        self._model = COND

        self.show_result("qcond", "%.3f" % (COND.Q_cond / 1000))
        self.show_result("tcond", "%.2f" % (COND.Tl_sat - 273.15))
        self.value = fluid_out(COND.Outlet)
        return self.value


