# -*- coding: utf-8 -*-
"""Nœud Capteur solaire thermique (SolarThermalCollector) : rendement selon la
norme EN ISO 9806 (η0, a1, a2).

Entrée = caloporteur entrant, Sortie = caloporteur réchauffé. Si le débit
d'entrée est nul, le capteur atteint sa température de stagnation."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SOLAR_COLLECTOR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.SolarThermalCollector.SolarThermalCollector import Object as Collector
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_SOLAR_COLLECTOR)
class CalcNode_SolarCollector(CalcNode):
    icon = "icons/iso_solar_collector.svg"
    op_code = OP_NODE_SOLAR_COLLECTOR
    op_title = "Capteur solaire thermique"
    content_label_objname = "calc_node_solar_collector"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 360
    FIELDS = [
        ("area", "Surface capteur (m²)", 2.0),
        ("eta0", "Rendement optique η0 (-)", 0.75),
        ("a1", "Coeff. a1 (W/m².K)", 3.5),
        ("a2", "Coeff. a2 (W/m².K²)", 0.015),
        ("g", "Éclairement G (W/m²)", 1000.0),
        ("ta", "T° ambiante (°C)", 20.0),
        ("ktheta", "Modificateur d'angle Kθ (-)", 1.0),
    ]
    CHOICES = [
        ("basis", "Température de référence",
         ["Moyenne Tm (EN 12975)", "Entrée Ti (ISO 9806-1)"], "Moyenne Tm (EN 12975)"),
    ]
    RESULTS = [
        ("q", "Puissance utile (kW)"),
        ("eta", "Rendement instantané (-)"),
        ("to", "T° sortie (°C)"),
        ("stag", "T° stagnation (°C)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        M = Collector()
        Fluid_connect(M.Inlet, a)
        M.area_m2 = self.num("area")
        M.eta0 = self.num("eta0")
        M.a1 = self.num("a1")
        M.a2 = self.num("a2")
        M.G = self.num("g")
        M.Ta_degC = self.num("ta")
        M.K_theta = self.num("ktheta")
        M.temperature_basis = ('inlet' if 'Ti' in self.choice("basis", "Moyenne Tm (EN 12975)")
                               else 'mean')
        M.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = M
        self.show_result("q", fmt(M.Q_flow, "%.3f", 1e-3))
        self.show_result("eta", fmt(M.eta, "%.3f"))
        self.show_result("to", fmt(M.To_degC, "%.2f"))
        self.show_result("stag", fmt(M.stagnation_degC, "%.1f"))
        self.value = fluid_out(M.Outlet)
        return self.value
