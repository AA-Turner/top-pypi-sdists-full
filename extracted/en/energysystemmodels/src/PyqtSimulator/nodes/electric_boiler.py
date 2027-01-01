# -*- coding: utf-8 -*-
"""Nœud « Chaudière électrique » (op 511) : 1 entrée / 1 sortie d'eau.

Frontend de ``ThermodynamicCycles.ElectricBoiler.Object`` (résistances ou
électrodes) : consigne de température de sortie ou puissance utile imposée,
puissance électrique appelée, taux de charge ; refus explicite au-delà de P_max
ou sous le minimum de modulation.

Valeurs par défaut des champs = **cas du handbook** (§2.4.2 : 1 MW électrique,
rendement 0,99). Ce sont des données de scénario (constructeur), pas des
constantes du modèle : la classe backend n'a aucun défaut. Le nœud publie
``P_max_kW``, ``efficiency``, ``P_min_kW`` et ``response_time_s``, que lit
l'optimiseur « Appoint électrique : dispatch » (op 986) relié par une arête de
signal.
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_ELECTRIC_BOILER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.ElectricBoiler.ElectricBoiler import Object as ElectricBoiler, TECHNOLOGIES
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_ELECTRIC_BOILER)
class CalcNode_ElectricBoiler(CalcNode):
    MODEL_DEPENDENCIES = ['ThermodynamicCycles/ElectricBoiler/ElectricBoiler.py',
                          'ThermodynamicCycles/HEX/SingleStreamBalanceSetpointHEX.py']
    icon = "icons/electric_boiler.svg"
    op_code = OP_NODE_ELECTRIC_BOILER
    op_title = "Chaudière électrique"
    content_label_objname = "calc_node_electric_boiler"
    SOCKET_POS_INPUTS = [("left", 70, 0, 0)]
    SOCKET_POS_OUTPUTS = [("right", 30, 0, 0)]
    SIGNAL_SOCKET_POS = ("center", 100, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 420
    CHOICES = [
        ("mode", "Consigne", ["Température cible", "Puissance imposée"], "Température cible"),
        ("tech", "Technologie", list(TECHNOLOGIES), TECHNOLOGIES[1]),
    ]
    FIELDS = [
        ("ttarget", "Temp. cible (°C)", 90.0),
        ("qtarget", "Puissance utile imposée (kW)", 500.0),
        ("pmax", "Puissance électrique max (kW, constructeur)", 1000.0),
        ("eff", "Rendement (-, constructeur)", 0.99),
        ("pmin", "Puissance électrique min (kW ; 0 = modulation complète)", 0.0),
        ("tresp", "Temps de réponse 0 → P_max (s, constructeur)", 30.0),
        ("pdrop", "Perte de pression (bar)", 0.0),
    ]
    FIELD_VISIBILITY = {
        "ttarget": ("mode", "Température cible"),
        "qtarget": ("mode", "Puissance imposée"),
    }
    FIELD_SIGNAL_ATTR = {"ttarget": "To", "qtarget": "Q_flow_W"}
    SIGNAL_INPUT_ALIASES = {"heat_duty_kW": ("Q_flow_W", 1000.0)}
    RESULTS = [
        ("q", "Chaleur utile (kW)"),
        ("pel", "Puissance électrique (kW)"),
        ("load", "Taux de charge (%)"),
        ("tout", "Temp. sortie (°C)"),
    ]
    SIGNAL_LABELS = {
        "Q_useful_kW": "Chaleur utile (kW)",
        "P_elec_kW": "Puissance électrique (kW)",
        "load_ratio": "Taux de charge (-)",
        "To_out_degC": "Température de sortie (°C)",
        "P_max_kW": "Puissance électrique max (kW)",
        "efficiency": "Rendement (-)",
        "P_min_kW": "Puissance électrique min (kW)",
        "response_time_s": "Temps de réponse (s)",
        "heat_duty_kW": "Chaleur utile (kW)",
    }

    def initSettings(self):
        super().initSettings()
        self._model = None

    def _configured(self):
        """Modèle rempli des données constructeur, sans calcul côté eau : lu par
        l'optimiseur (op 986). Mêmes affectations que ``evalOperation``."""
        B = ElectricBoiler()
        B.technology = self.choice("tech", TECHNOLOGIES[1])
        B.P_max_kW = self.num("pmax", 1000.0)
        B.efficiency = self.num("eff", 0.99)
        B.P_min_kW = self.num("pmin", 0.0)
        B.response_time_s = self.num("tresp", 30.0)
        B.P_drop = 1e5 * self.num("pdrop", 0.0)
        return B

    def evalOperation(self, input1, input2):
        from PyqtSimulator.nodes.signal_bus import inject_incoming
        self._model = None
        B = ElectricBoiler()
        B.technology = self.choice("tech", TECHNOLOGIES[1])
        B.P_max_kW = self.num("pmax", 1000.0)
        B.efficiency = self.num("eff", 0.99)
        B.P_min_kW = self.num("pmin", 0.0)
        B.response_time_s = self.num("tresp", 30.0)
        B.P_drop = 1e5 * self.num("pdrop", 0.0)
        Fluid_connect(B.Inlet, make_fluid_port(input1))
        if self.choice("mode", "Température cible") == "Puissance imposée":
            B.Q_flow_W = self.num("qtarget", 500.0) * 1000.0
        else:
            B.To = self.num("ttarget", 90.0)
        inject_incoming(self, B)
        if B.Q_flow_W is not None and B.To is not None:
            B.To = None          # une puissance reçue par signal prime sur la consigne de T
        B.calculate()
        B.heat_duty_kW = B.Q_useful_kW
        self._model = B
        self.df = B.df
        self.show_result("q", fmt(B.Q_useful_kW, "%.1f"))
        self.show_result("pel", fmt(B.P_elec_kW, "%.1f"))
        self.show_result("load", fmt(B.load_ratio, "%.1f", 100.0))
        self.show_result("tout", fmt(B.To_out_degC, "%.2f"))
        self.value = fluid_out(B.Outlet)
        return self.value
