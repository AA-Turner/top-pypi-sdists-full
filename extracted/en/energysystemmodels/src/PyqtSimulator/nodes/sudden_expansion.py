# -*- coding: utf-8 -*-
"""Nœud Elargissement brusque hydraulique."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SUDDEN_EXPANSION
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Hydraulic import SuddenExpansion
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_SUDDEN_EXPANSION)
class CalcNode_SuddenExpansion(CalcNode):
    icon = "icons/iso_elargissement_brusque.svg"  # ISO 14617-3 réf 516 inversé (petit->grand)
    op_code = OP_NODE_SUDDEN_EXPANSION
    op_title = "Elargissement"
    content_label_objname = "calc_node_sudden_expansion"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -35, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 35, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 450

    FIELDS = [
        ("dsmall", "Diamètre amont (mm)", 40.0),
        ("dlarge", "Diamètre aval (mm)", 100.0),
        ("rough", "Rugosité (mm)", 0.0015),
        ("hbcorr", "Corrections handbook (0 = non, 1 = oui)", 0.0),
        ("hbrough", "Multiplicateur de rugosité (0 = auto)", 0.0),
        ("hbaspect", "Rapport de section a/b (0 = sans objet)", 0.0),
    ]
    CHOICES = [
        (
            "correlation",
            "Corrélation",
            ["Borda-Carnot", "Hooper 1988"],
            "Borda-Carnot",
        ),
    ]
    RESULTS = [
        ("vsmall", "Vitesse amont (m/s)"),
        ("vlarge", "Vitesse aval (m/s)"),
        ("ksi", "Ksi local (-)"),
        ("dpf", "Perte de charge par frottement (Pa)"),
        ("dps", "Variation de pression statique (Pa)"),
        ("pout", "Pression sortie (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = SuddenExpansion.Object()
        Fluid_connect(m.Inlet, a)

        m.d_hyd_small = self.num("dsmall") / 1000.0
        m.d_hyd_large = self.num("dlarge") / 1000.0
        m.roughness = self.num("rough") / 1000.0
        m.correlation = self.choice("correlation", "Borda-Carnot")
        # Ajustements optionnels Idel'chik (meme saisie que Grille / Volet)
        m.apply_handbook_corrections = self.num("hbcorr", 0.0) >= 0.5
        hb_rough = self.num("hbrough", 0.0)
        m.handbook_roughness_multiplier = hb_rough if hb_rough > 0 else None
        hb_aspect = self.num("hbaspect", 0.0)
        m.handbook_aspect_ratio = hb_aspect if hb_aspect > 0 else None
        m.calculate()
        self._model = m      # expose le modele (courbe de reseau embarquee, menu Resultats)

        self.show_result("vsmall", "%.4f" % (m.V_small if m.V_small is not None else 0.0))
        self.show_result("vlarge", "%.4f" % (m.V_large if m.V_large is not None else 0.0))
        self.show_result("ksi", "%.4f" % (m.ksi_loc if m.ksi_loc is not None else 0.0))
        self.show_result("dpf", "%.2f" % (m.delta_P_friction or 0.0))
        self.show_result("dps", "%.2f" % (m.delta_P_static or 0.0))
        self.show_result("pout", "%.5f" % ((m.Outlet.P or 0.0) / 1e5))

        self.value = fluid_out(m.Outlet)
        return self.value
