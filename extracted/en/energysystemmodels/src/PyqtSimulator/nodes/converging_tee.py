# -*- coding: utf-8 -*-
"""Nœud Té convergent hydraulique (2 entrées, 1 sortie)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_CONVERGING_TEE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import ConvergingTee
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_CONVERGING_TEE)
class CalcNode_ConvergingTee(CalcNode):
    icon = "icons/cta_tee_convergent.svg"
    op_code = OP_NODE_CONVERGING_TEE
    op_title = "Té convergent"
    content_label_objname = "calc_node_converging_tee"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Cales sur les ouvertures du symbole (icons/cta_tee_convergent.svg, viewBox
    # 100 -> SYMBOL_SIZE 72, soit dx = (x - 50) * 0.72) :
    #   entree straight = bout gauche du conduit principal (x=10,   y=34.4)
    #   entree side     = bout de la branche diagonale     (x=81.4, y=74.4)
    #   sortie combinee = bout droit du conduit principal  (x=89.5, y=34.4)
    SOCKET_POS_INPUTS = [("center", 50, -29, -11), ("center", 50, 23, 18)]
    SOCKET_POS_OUTPUTS = [("center", 50, 28, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    HEIGHT = 360

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 40.0),
        ("angle", "Angle branche (deg)", 90.0),
        ("dsmm", "Diamètre branche side (mm, 0 = collecteur)", 0.0),
    ]
    # 2026-09 : Idel'chik Diag. 7.1-7.4 par defaut ; 'legacy' = polynomes
    # historiques (non sources).
    CHOICES = [
        ("correlation", "Corrélation", ["idelchik", "legacy"], "idelchik"),
    ]
    RESULTS = [
        ("fc", "Débit combiné (kg/s)"),
        ("qratio", "Ratio F_S/F_C (-)"),
        ("v", "Vitesse combinée (m/s)"),
        ("ksi_st", "Ksi St->C (-)"),
        ("ksi_s", "Ksi S->C (-)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        st = make_fluid_port(input1)
        side = make_fluid_port(input2)

        m = ConvergingTee.Object()
        Fluid_connect(m.Inlet_St, st)
        Fluid_connect(m.Inlet_S, side)

        m.d_hyd = self.num("dmm") / 1000.0
        m.alpha = self.num("angle") * 3.141592653589793 / 180.0
        dsmm = self.num("dsmm")
        m.d_hyd_side = dsmm / 1000.0 if dsmm > 0 else None
        m.correlation = self.choice("correlation", "idelchik")
        m.calculate()
        self._model = m      # expose le modele (courbe de reseau embarquee, menu Resultats)

        self.show_result("fc", "%.4f" % (m.Outlet.F if m.Outlet.F is not None else 0.0))
        self.show_result("qratio", "%.4f" % (m.q_ratio if m.q_ratio is not None else 0.0))
        self.show_result("v", "%.4f" % (m.V_C if m.V_C is not None else 0.0))
        self.show_result("ksi_st", "%.4f" % (m.ksi_St if m.ksi_St is not None else 0.0))
        self.show_result("ksi_s", "%.4f" % (m.ksi_S if m.ksi_S is not None else 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value
