# -*- coding: utf-8 -*-
"""Nœud Turbine à aubes (TurbineBlade) : détente reliée au débit par Stodola.

Se distingue du nœud « Turbine » (détente volumétrique à pression de refoulement
imposée) : ici le débit n'est PAS celui du flux entrant, il est *calculé* par
l'équation de Stodola à partir des pressions amont/aval et du coefficient K
(`m_flow² = K·(P_a² − P_b²)/T_a`). Le modèle réécrit d'ailleurs `Inlet.F`.
Le débit de la source amont ne sert donc qu'à définir le fluide et l'état amont.

Deux modes (`purpose`, comme dans le modèle) :
  - « design »     : la détente ΔP est imposée -> P_b = P_a − ΔP ;
  - « simulation » : la pression aval est imposée et K fixe le débit.
En « simulation » le modèle lit `Outlet.P`, que le flux de nœuds ne connaît pas
(la pression aval vient de l'aval) : on l'expose donc en paramètre.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_TURBINE_BLADE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.Turbine import TurbineBlade
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_TURBINE_BLADE)
class CalcNode_TurbineBlade(CalcNode):
    icon = "icons/iso_turbine_aubes.svg"
    op_code = OP_NODE_TURBINE_BLADE
    op_title = "Turbine à aubes"
    content_label_objname = "calc_node_turbine_blade"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 390

    CHOICES = [
        ("purpose", "Mode", ["design", "simulation"], "design"),
    ]
    FIELDS = [
        ("eta_is", "Rendement isentropique (-)", 0.7),
        ("dp", "Détente ΔP (bar) [design]", 1.0),
        ("mdes", "Débit nominal (kg/s) [design, 0 = débit amont]", 0.0),
        ("p_out", "Pression aval (bar) [simulation]", 1.0),
        ("k", "Coefficient Stodola K [simulation]", 1.0),
    ]
    RESULTS = [
        ("m", "Débit Stodola (kg/s)"),
        ("p", "Puissance produite (kW)"),
        ("tout", "Température sortie (°C)"),
        ("tis", "Température isentropique (°C)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        m = TurbineBlade.Object()
        Fluid_connect(m.Inlet, a)

        purpose = self.choice("purpose", "design")
        m.purpose = purpose
        m.epsilon_s = self.num("eta_is", 0.7)
        m.K = self.num("k", 1.0)
        m.dp_design = self.num("dp", 1.0) * 1e5
        mdes = self.num("mdes", 0.0)
        m.m_flow_design = mdes if mdes > 0 else None     # None : Inlet.F (débit amont)
        if purpose == "simulation":
            # Le modèle exige Outlet.P dans ce mode et lève sinon.
            m.Outlet.P = self.num("p_out", 1.0) * 1e5

        m.calculate()
        self._signal_model = m

        self.show_result("m", fmt(m.m_flow, "%.4f"))
        self.show_result("p", fmt(m.P_ext, "%.3f", 1e-3))
        self.show_result("tout", fmt(m.T_out_K and m.T_out_K - 273.15, "%.2f"))
        self.show_result("tis", fmt(m.T_iso_K and m.T_iso_K - 273.15, "%.2f"))

        self.value = fluid_out(m.Outlet)
        return self.value
