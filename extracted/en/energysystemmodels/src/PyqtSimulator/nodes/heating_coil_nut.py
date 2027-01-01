# -*- coding: utf-8 -*-
"""Nœud Batterie chaude à eau (HeatingCoilNUT) - échangeur air/eau (ε-NUT).

Entrée 1 = air humide, Entrée 2 = eau chaude (fluide thermo).
Sortie 1 = air réchauffé, Sortie 2 = eau refroidie."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_HEATING_COIL_NUT
from PyqtSimulator.nodes.esm_node_helpers import (CalcNode, make_air_port, air_out,
    make_fluid_port, fluid_out, fmt)

from AHU.Coil import HeatingCoilNUT
from AHU.Connect import Air_connect
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_HEATING_COIL_NUT)
class CalcNode_HeatingCoilNUT(CalcNode):
    icon = "icons/cta_batterie_chaude_eau.svg"
    op_code = OP_NODE_HEATING_COIL_NUT
    op_title = "Batterie chaude à eau"
    content_label_objname = "calc_node_heating_coil_nut"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]   # entrée 1 = air, entrée 2 = eau
    OUTPUTS = [1, 1]  # sortie 1 = air, sortie 2 = eau
    HEIGHT = 380
    FIELDS = [
        ("ttarget", "T° consigne air sortie (°C)", 20.0),
        ("s", "Surface d'échange (m²)", 10.0),
        ("u", "Coeff global U (W/m²K)", 50.0),
        ("pdrop", "Perte de charge air (bar)", 0.0),
    ]
    # « historique » = calcul d'avant le 23/12/2026 (défaut jusque-là).
    _ARR = {"historique": None, "croisés, deux non brassés": "crossflow_both_unmixed",
            "croisés, Cmin brassé": "crossflow_cmin_mixed",
            "croisés, Cmax brassé": "crossflow_cmax_mixed",
            "contre-courant": "counterflow"}
    _CPW = {"historique (gaz parfait)": "cp0_legacy", "eau liquide": "liquid"}
    CHOICES = [
        ("arr", "Arrangement (efficacité)", list(_ARR), "croisés, deux non brassés"),
        ("cpw", "cp de l'eau", list(_CPW), "eau liquide"),
        ("limite", "Borner la sortie à la consigne", ["Non", "Oui"], "Non"),
    ]
    RESULTS = [
        ("q", "Puissance (kW)"),
        ("eff", "Efficacité ε (-)"),
        ("nut", "NUT (-)"),
        ("twout", "T° sortie eau (°C)"),
        ("taout", "T° sortie air (°C)"),
    ]

    def evalOperation(self, input1, input2):
        air = make_air_port(input1)
        try:
            air.F_dry = air.F / (1.0 + air.w / 1000.0)
        except (TypeError, ZeroDivisionError):
            air.F_dry = air.F
        water = make_fluid_port(input2)
        M = HeatingCoilNUT.HeatingCoilNUT()   # ⚠ la classe s'appelle HeatingCoilNUT, pas Object
        Air_connect(M.Inlet, air)
        Fluid_connect(M.Water_Inlet, water)
        M.To_target = self.num("ttarget")
        M.S = self.num("s")
        M.U = self.num("u")
        M.P_drop = self.num("pdrop") * 1e5
        M.arrangement = self._ARR.get(self.choice("arr", "croisés, deux non brassés"))
        M.cp_water_model = self._CPW.get(self.choice("cpw", "eau liquide"), "liquid")
        M.limiter_a_la_consigne = self.choice("limite", "Non") == "Oui"
        M.calculate()
        # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
        self._model = M
        self.show_result("q", fmt(M.Q_th, "%.3f"))
        self.show_result("eff", fmt(M.effectiveness, "%.3f"))
        self.show_result("nut", fmt(M.NUT, "%.3f"))
        self.show_result("twout", fmt(M.T_water_out, "%.2f"))
        self.show_result("taout", fmt(M.Outlet.T, "%.2f"))
        self.value = [air_out(M.Outlet), fluid_out(M.Water_Outlet)]
        return self.value
