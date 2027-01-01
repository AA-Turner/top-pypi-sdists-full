# -*- coding: utf-8 -*-
"""Nœud Lit de grains (Ergun).

Modèle : ``ThermodynamicCycles.Hydraulic.ErgunPackedBed``. Perte de charge d'un
lit de grains : la porosité et la taille de grain gouvernent, B' vaut 1,8 pour
des grains lisses et 4,0 pour des grains rugueux. Comme pour tous les nœuds
hydrauliques et aérauliques, la perte est affichée en Pa (unification du
2026-09-24) — un lit en vaut couramment plusieurs milliers.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_ERGUN_PACKED_BED
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import ErgunPackedBed
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_ERGUN_PACKED_BED)
class CalcNode_ErgunPackedBed(CalcNode):
    icon = "icons/iso_lit_fixe.svg"
    op_code = OP_NODE_ERGUN_PACKED_BED
    op_title = "Lit de grains (Ergun)"
    content_label_objname = "calc_node_ergun_packed_bed"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 450

    FIELDS = [
        ("dmm", "Diamètre de colonne (mm)", 100.0),
        ("poro", "Porosité (0 à 1)", 0.40),
        ("dgrmm", "Taille de grain (mm)", 10.0),
        ("bprime", "B prime (1,8 lisse / 4,0 rugueux)", 1.8),
        ("l0", "Hauteur de lit (m)", 1.0),
        ("phi1", "Facteur de forme des grains phi1 (-)", 1.0),
        ("alam", "Constante visqueuse A (360 Idel'chik / 300 Ergun)", 360.0),
    ]
    RESULTS = [
        ("w1", "Vitesse en fût vide (m/s)"),
        ("re1", "Reynolds de grain (-)"),
        ("lam", "lambda du lit (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = ErgunPackedBed.Object()
        Fluid_connect(m.Inlet, a)
        m.d_hyd = self.num("dmm") / 1000.0
        m.epsilon_prime = self.num("poro")
        m.dgr = self.num("dgrmm") / 1000.0
        m.Bprime = self.num("bprime")
        m.l0 = self.num("l0")
        m.phi1 = self.num("phi1")
        m.A_lam = self.num("alam")
        m.calculate()
        self._model = m

        self.show_result("w1", "%.4f" % (m.w1 or 0.0))
        self.show_result("re1", "%.1f" % (m.Re1 or 0.0))
        self.show_result("lam", "%.4f" % (m.lambda_bed or 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))
        self.value = fluid_out(m.Outlet)
        return self.value
