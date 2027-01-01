# -*- coding: utf-8 -*-
"""Nœud Turbine à gaz (GasTurbine) : cycle de Brayton (compresseur+combustion+turbine).

Entrée = air admission, Sortie = fumées d'échappement."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_GASTURBINE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.GasTurbine import GasTurbine
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_GASTURBINE)
class CalcNode_GasTurbine(CalcNode):
    icon = "icons/iso_turbine_gaz.svg"
    op_code = OP_NODE_GASTURBINE
    op_title = "Turbine à gaz"
    content_label_objname = "calc_node_gas_turbine"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 540
    FIELDS = [
        ("pexh", "Pression échappement (bar)", 1.013),
        ("pcomb", "Pression combustion (bar)", 8.0),
        ("mfuel", "Débit combustible (kg/s)", 0.07),
        ("lhv", "PCI combustible (MJ/kg)", 43.0),
        ("esc", "Rdt isentr. compresseur", 0.7),
        ("est", "Rdt isentr. turbine", 0.7),
        ("f", "Fréquence rotor (Hz)", 50.0),
        ("vsc", "Cylindrée compresseur V_s (m³/tour)", 0.06),
        ("evc", "Rendement volumétrique compresseur (-)", 1.0),
        ("etac", "Rendement de combustion (-)", 1.0),
    ]
    RESULTS = [
        ("pnet", "Puissance nette (kW)"),
        ("eta", "Rendement thermique (-)"),
        ("tcomb", "T° sortie combustion (°C)"),
        ("mair", "Débit d'air aspiré (kg/s)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        M = GasTurbine.Object()
        Fluid_connect(M.Inlet, a)
        M.P_combustor = self.num("pcomb") * 1e5
        M.m_fuel = self.num("mfuel")
        M.LHV = self.num("lhv") * 1e6
        M.epsilon_s_comp = self.num("esc")
        M.epsilon_s_tur = self.num("est")
        M.f_rotor = self.num("f")
        M.V_s_comp = self.num("vsc")
        M.epsilon_v_comp = self.num("evc")
        M.eta_combustion = self.num("etac")
        # Contre-pression turbine imposée sur Outlet.P (avant calcul).
        M.Outlet.P = self.num("pexh") * 1e5
        M.calculate()
        self._signal_model = M
        self.show_result("pnet", fmt(M.P_ext, "%.3f", 1e-3))
        self.show_result("eta", fmt(M.eta_thermal, "%.3f"))
        self.show_result("tcomb", fmt(M.combustor.To_degC, "%.1f"))
        self.show_result("mair", fmt(M.compressor.Outlet.F, "%.4f"))
        self.value = fluid_out(M.Outlet)
        return self.value
