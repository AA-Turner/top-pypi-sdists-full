# -*- coding: utf-8 -*-
"""Nœud Turbine : détente jusqu'à une basse pression avec rendement isentropique."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_TURB
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Turbine import Turbine
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_TURB)
class CalcNode_Turb(CalcNode):
    # Symbole a UN trapeze (2026-11-10). L'ancien, « iso_turbine_vapeur », montrait
    # deux trapezes face a face relies par un arbre : il se lisait comme un groupe
    # turbine-compresseur.
    icon = "icons/iso_turbine_detente.svg"
    op_code = OP_NODE_TURB
    op_title = "Turbine"
    content_label_objname = "calc_node_turb"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Sur les RACCORDS du symbole, a mi-hauteur (2026-11-10). Elles etaient a
    # -11 et -22 px au-dessus de l'axe, hors des raccords : les liaisons
    # n'arrivaient pas sur le symbole. Raccords du pictogramme en x = 8 et 92
    # (sur 100), soit +/-30 px a l'echelle des noeuds (0,714 px par unite).
    SOCKET_POS_INPUTS = [("center", 50, -30, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 30, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 380
    CHOICES = [
        ("rendement", "Rendement", ["Isentropique", "Polytropique"], "Isentropique"),
    ]
    FIELDS = [
        ("lp", "pression de ref (bar)", 1),
        ("eta", "Rendement isentropique", 0.7),
        ("etap", "Rendement polytropique (si choisi)", 0.85),
        ("nst", "Étages d'intégration polytropique", 100),
    ]
    RESULTS = [
        ("qturb", "Q_turb(kW)"),
        ("tis", "Temp. isentrop. (°C)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        TURB = Turbine.Object()
        Fluid_connect(TURB.Inlet, a)
        TURB.LP = 1e5 * self.num("lp")
        TURB.IsenEff = self.num("eta")
        if self.choice("rendement", "Isentropique") == "Polytropique":
            TURB.eta_poly = self.num("etap")
            TURB.n_stages_poly = int(round(self.num("nst", 100)))
        TURB.calculate()
        self._signal_model = TURB
        self.show_result("qturb", "%.3f" % (TURB.Q_turb / 1000))
        self.show_result("tis", "%.2f" % (TURB.To_is - 273.15))
        self.value = fluid_out(TURB.Outlet)
        return self.value
