# -*- coding: utf-8 -*-
"""Nœud Sonde géothermique (BoreholeHeatExchanger) : échange avec le sol par
source linéaire infinie (ILS).

Entrée = caloporteur entrant, Sortie = caloporteur sortant. En mode simulation,
la puissance échangée `Q_W` est déduite de la température d'entrée connectée."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_BOREHOLE_HEX
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.BoreholeHeatExchanger.BoreholeHeatExchanger import Object as BHE
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_BOREHOLE_HEX)
class CalcNode_BoreholeHEX(CalcNode):
    icon = "icons/iso_borehole_hex.svg"
    op_code = OP_NODE_BOREHOLE_HEX
    op_title = "Sonde géothermique"
    content_label_objname = "calc_node_borehole_hex"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 470
    CHOICES = [
        ("mode", "Mode", ["Simulation (T d'entrée)", "Dimensionnement (limite de T fluide)"],
         "Simulation (T d'entrée)"),
    ]
    FIELDS = [
        ("length", "Longueur sonde (m)", 100.0),
        ("alpha", "Diffusivité sol α (mm²/s)", 1.0),
        ("rbore", "Rayon de forage (mm)", 55.0),
        ("tlim", "Limite de T fluide moyenne (°C), dimensionnement", 0.0),
        ("qsize", "Puissance (kW, <0 extraction), dimensionnement", -5.0),
        ("tground", "T° sol non perturbé (°C)", 10.0),
        ("lambda", "Conductivité sol λ (W/m.K)", 2.0),
        ("rb", "Résistance de forage Rb (m.K/W)", 0.10),
        ("years", "Durée fonctionnement (années)", 10.0),
        ("n", "Nombre de sondes (-)", 1.0),
    ]
    RESULTS = [
        ("lres", "Longueur (m)"),
        ("qlin", "Charge linéique (W/m)"),
        ("qw", "Puissance échangée (kW)"),
        ("to", "T° sortie (°C)"),
        ("tmean", "T° fluide moyenne (°C)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        M = BHE()
        Fluid_connect(M.Inlet, a)
        M.length_m = self.num("length")
        M.T_ground_degC = self.num("tground")
        M.lambda_ground = self.num("lambda")
        M.Rb = self.num("rb")
        M.operating_time_s = self.num("years") * 365.0 * 24.0 * 3600.0
        M.n_boreholes = max(1, int(round(self.num("n"))))
        M.alpha_ground = self.num("alpha") * 1e-6
        M.borehole_radius_m = self.num("rbore") * 1e-3
        if self.choice("mode", "Simulation (T d'entrée)").startswith("Dimensionnement"):
            M.T_fluid_limit_degC = self.num("tlim")
            M.Q_W = self.num("qsize") * 1e3
        M.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = M
        self.show_result("lres", fmt(M.length_m, "%.1f"))
        self.show_result("qlin", fmt(M.q_lin, "%.1f"))
        self.show_result("qw", fmt(M.Q_W, "%.3f", 1e-3))
        self.show_result("to", fmt(M.To_degC, "%.2f"))
        self.show_result("tmean", fmt(M.T_fluid_mean_degC, "%.2f"))
        self.value = fluid_out(M.Outlet)
        return self.value
