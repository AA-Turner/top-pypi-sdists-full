# -*- coding: utf-8 -*-
"""Nœud Té divergent hydraulique (1 entrée, 2 sorties)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_DIVERGING_TEE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import DivergingTee
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_DIVERGING_TEE)
class CalcNode_DivergingTee(CalcNode):
    icon = "icons/cta_tee_divergent.svg"
    op_code = OP_NODE_DIVERGING_TEE
    op_title = "Té divergent"
    content_label_objname = "calc_node_diverging_tee"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Cales sur les ouvertures du symbole (icons/cta_tee_divergent.svg, viewBox
    # 100 -> SYMBOL_SIZE 72, soit dx = (x - 50) * 0.72) :
    #   entree          = bout gauche du conduit principal (x=10,   y=66.4)
    #   sortie straight = bout droit du conduit principal  (x=89.5, y=66.4)
    #   sortie side     = bout de la branche diagonale     (x=80.9, y=27.5)
    SOCKET_POS_INPUTS = [("center", 50, -29, 12)]
    SOCKET_POS_OUTPUTS = [("center", 50, 28, 12), ("center", 50, 22, -16)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1, 1]
    HEIGHT = 380

    FIELDS = [
        ("dmm", "Diamètre hydraulique (mm)", 40.0),
        ("angle", "Angle branche (deg)", 90.0),
        ("fs", "Débit branche side F_S (kg/s)", 0.1),
        ("dsmm", "Diamètre branche side (mm, 0 = collecteur)", 0.0),
    ]
    # 2026-09 : Idel'chik Diag. 7.18 / 7.20 par defaut ; 'legacy' = polynomes
    # historiques (non sources).
    CHOICES = [
        ("correlation", "Corrélation", ["idelchik", "legacy"], "idelchik"),
    ]
    RESULTS = [
        ("fst", "Débit sortie straight (kg/s)"),
        ("qratio", "Ratio F_S/F_C (-)"),
        ("v", "Vitesse entrée (m/s)"),
        ("ksi_st", "Ksi C->St (-)"),
        ("ksi_s", "Ksi C->S (-)"),
        ("pst", "Pression sortie straight (bar)"),
        ("ps", "Pression sortie side (bar)"),
    ]

    #: calcul sans mémoire ni lecture d'un autre nœud : épargné à lectures identiques (CalcNode.MEMO_EVAL)
    MEMO_EVAL = True

    def evalOperation(self, input1, input2):
        inlet = make_fluid_port(input1)

        m = DivergingTee.Object()
        Fluid_connect(m.Inlet, inlet)

        m.d_hyd = self.num("dmm") / 1000.0
        m.alpha = self.num("angle") * 3.141592653589793 / 180.0
        m.Outlet_S.F = self.num("fs")
        dsmm = self.num("dsmm")
        m.d_hyd_side = dsmm / 1000.0 if dsmm > 0 else None
        m.correlation = self.choice("correlation", "idelchik")
        m.calculate()
        self._model = m      # expose le modele (courbe de reseau embarquee, menu Resultats)

        self.show_result("fst", "%.4f" % (m.Outlet_St.F if m.Outlet_St.F is not None else 0.0))
        self.show_result("qratio", "%.4f" % (m.q_ratio if m.q_ratio is not None else 0.0))
        self.show_result("v", "%.4f" % (m.V_C if m.V_C is not None else 0.0))
        self.show_result("ksi_st", "%.4f" % (m.ksi_St if m.ksi_St is not None else 0.0))
        self.show_result("ksi_s", "%.4f" % (m.ksi_S if m.ksi_S is not None else 0.0))
        self.show_result("pst", "%.5f" % ((m.Outlet_St.P or 0.0) / 1e5))
        self.show_result("ps", "%.5f" % ((m.Outlet_S.P or 0.0) / 1e5))

        self.value = [fluid_out(m.Outlet_St), fluid_out(m.Outlet_S)]
        return self.value
