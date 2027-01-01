# -*- coding: utf-8 -*-
"""Nœud « Ventilateur (puissance, SFP) » (op 713, autonome, sans port).

Frontend de ``ThermodynamicCycles.Aeraulic.FanPower`` : puissance à l'arbre
``Qv ΔP_total / η_v``, puissance électrique (transmission, moteur), SFP et
énergie annuelle, à débit constant ou à débit réduit par variation de vitesse
(loi cubique, hypothèse déclarée). Pré-rempli : exemple général de Mérigoux,
TI BM 4 500 (1999), § 3.4 p. 28-29 -- 2,78 m³/s, 800 Pa, η 0,73, transmission
+5 % (η_t = 1/1,05). Voir la section VALIDATION du modèle.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_FAN_POWER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.Aeraulic.FanPower import FanPower


@register_node(OP_NODE_FAN_POWER)
class CalcNode_FanPower(CalcNode):
    icon = "icons/iso_ventilateur_puissance.svg"
    op_code = OP_NODE_FAN_POWER
    op_title = "Ventilateur (puissance, SFP)"
    content_label_objname = "calc_node_fan_power"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 500
    WIDTH = 270
    FIELDS = [
        ("qv", "Débit volumique (m³/s)", 2.78),
        ("dp", "Pression TOTALE du réseau (Pa)", 800.0),
        ("eta", "Rendement du ventilateur (-)", 0.73),
        ("eta_t", "Rendement de transmission (-)", 0.9524),
        ("eta_m", "Rendement du moteur (-)", 1.0),
        ("heures", "Heures de fonctionnement (h/an)", 8760.0),
        ("charge", "Débit moyen / nominal, variateur (1 = constant)", 1.0),
    ]
    RESULTS = [
        ("p", "Puissance à l'arbre (kW)"),
        ("pe", "Puissance électrique (kW)"),
        ("sfp", "SFP (W/(m³/s))"),
        ("e", "Énergie (kWh/an)"),
    ]
    SIGNAL_LABELS = {
        "P_shaft_W": "Puissance à l'arbre (W)",
        "P_electric_W": "Puissance électrique (W)",
        "SFP_W_per_m3s": "SFP (W/(m³/s))",
        "energy_kWh_year": "Énergie (kWh/an)",
    }

    def evalImplementation(self):
        self._model = None
        try:
            m = FanPower()
            m.qv_m3_s = self.num("qv")
            m.delta_P_total = self.num("dp")
            m.eta_fan = self.num("eta")
            m.eta_transmission = self.num("eta_t")
            m.eta_motor = self.num("eta_m")
            m.hours_per_year = self.num("heures")
            m.calculate()
            charge = self.num("charge")
            if charge != 1.0:
                m.energy_kWh_variateur(charge)
            self._model = m
            self.show_result("p", fmt(m.P_shaft_W, "%.3f", 1e-3))
            self.show_result("pe", fmt(m.P_electric_W, "%.3f", 1e-3))
            self.show_result("sfp", fmt(m.SFP_W_per_m3s, "%.0f"))
            self.show_result("e", fmt(m.energy_kWh_year, "%.0f"))
            self.value = []
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("")
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
