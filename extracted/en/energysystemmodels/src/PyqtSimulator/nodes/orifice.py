# -*- coding: utf-8 -*-
"""Nœud Orifice — Orifice mince ou épais (mince<1mm ou épais>1mm)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_ORIFICE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import Orifice
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_ORIFICE)
class CalcNode_Orifice(CalcNode):
    icon = "icons/iso_diaphragme.svg"
    op_code = OP_NODE_ORIFICE
    op_title = "Orifice"
    content_label_objname = "calc_node_orifice"

    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 400

    FIELDS = [
        ("d1", "Diamètre amont (mm)", 50.0),
        ("d", "Diamètre orifice (mm)", 25.0),
        ("l", "Épaisseur/longueur (mm)", 2.0),
        ("cd", "Cd (option Crane seulement)", 0.6094),
    ]
    CHOICES = [
        ("orifice_type", "Type d'orifice",
         ["Mince (L/d<1)", "Épais (1<L/d<5)", "Mince, perte Crane (Cd imposé)",
          "Mince, historique (contraction seule)"], "Mince (L/d<1)"),
    ]
    RESULTS = [
        ("v", "Vitesse (m/s)"),
        ("re", "Reynolds (-)"),
        ("zeta", "ζ (-)"),
        ("dp", "Perte de charge (Pa)"),
        ("pout", "Pression sortie (bar)"),
        ("kpipe", "K rapporté à la conduite (orifice mince)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = Orifice.Object()
        m.Inlet.callback = None
        m.Outlet.callback = None
        Fluid_connect(m.Inlet, a)
        m.Outlet.P = None

        m.D1 = self.num("d1") / 1000.0
        m.d = self.num("d") / 1000.0
        m.L = self.num("l") / 1000.0
        orifice_type_choice = self.choice("orifice_type", "Mince (L/d<1)")
        if 'Crane' in orifice_type_choice:
            m.orifice_type = 'crane'
        else:
            m.orifice_type = 'thin' if 'Mince' in orifice_type_choice else 'thick'
            m.zeta_model = 'legacy' if 'historique' in orifice_type_choice else 'idelchik'
        m.Cd = self.num("cd")
        self._model = m

        try:
            m.calculate()
        except Exception:
            self.markInvalid()
            self.grNode.setToolTip("Erreur calcul orifice")
            self.show_result("v", "-")
            self.show_result("re", "-")
            self.show_result("zeta", "-")
            self.show_result("dp", "erreur")
            self.show_result("pout", "-")
            self.value = fluid_out(a)
            return self.value

        self.show_result("v", "%.4f" % (m.V if m.V is not None else 0.0))
        self.show_result("re", "%.0f" % (m.Re if m.Re is not None else 0.0))
        self.show_result("zeta", "%.5f" % (m.zeta_total if m.zeta_total is not None else 0.0))
        self.show_result("dp", "%.2f" % (m.delta_P or 0.0))
        self.show_result("pout", "%.4f" % ((m.Outlet.P or 0.0) / 1e5))
        k_pipe = getattr(m, "K_pipe", None)
        self.show_result("kpipe", "%.3f" % k_pipe if k_pipe is not None else "-")

        self.value = fluid_out(m.Outlet)
        return self.value
