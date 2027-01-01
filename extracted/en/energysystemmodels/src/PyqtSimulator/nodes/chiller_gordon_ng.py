# -*- coding: utf-8 -*-
"""Nœud Groupe froid (Gordon & Ng) : COP et puissance électrique d'un groupe
à pistons selon sa charge et les températures d'eau, à trois paramètres.

Modèle : ``ThermodynamicCycles.ChillerPerf.gordon_ng`` (voir sa section
VALIDATION : Gordon & Ng 1994, J. Appl. Phys. 75, Tables I-II). La puissance
frigorifique peut arriver par SIGNAL (attribut ``Q_evap_kW``), par exemple
depuis une série chronologique ou un besoin de bâtiment. Valeurs pré-remplies
= Carrier 30HK100 de la Table II au point nominal (315 kW, eau glacée 10 °C,
condenseur 35 °C).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_CHILLER_GORDON_NG
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.ChillerPerf import gordon_ng as GN

SAISIE = "Paramètres saisis (A0, A1, A2)"
GROUPES = [m for m in GN.TABLE_II if m not in GN.TABLE_II_INCOHERENT] + [SAISIE]


@register_node(OP_NODE_CHILLER_GORDON_NG)
class CalcNode_ChillerGordonNg(CalcNode):
    icon = "icons/iso_groupe_froid_carte_cop.svg"
    op_code = OP_NODE_CHILLER_GORDON_NG
    op_title = "Groupe froid (Gordon & Ng)"
    content_label_objname = "calc_node_chiller_gordon_ng"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 470
    WIDTH = 280
    CHOICES = [
        ("groupe", "Groupe (Table II de l'article)", GROUPES, "Carrier 30HK100"),
        ("strict", "Refuser hors domaine de l'article", ["Oui", "Non"], "Oui"),
    ]
    FIELDS = [
        ("q", "Puissance frigorifique (kW)", 315.0),
        ("te", "T sortie eau glacée (°C)", 10.0),
        ("tc", "T entrée eau condenseur (°C)", 35.0),
        ("a0", "A0, mode saisi (kW)", 56.12),
        ("a1", "A1, mode saisi (kW/K)", 1.437),
        ("a2", "A2, mode saisi (kW)", 310.2),
    ]
    RESULTS = [
        ("cop", "COP (-)"),
        ("pel", "Puissance électrique (kW)"),
        ("load", "Charge / nominal (%)"),
        ("tstar", "T* (K)"),
    ]
    SIGNAL_LABELS = {
        "Q_evap_kW": "Puissance frigorifique (kW)",
        "COP": "COP (-)",
        "W_elec_kW": "Puissance électrique (kW)",
        "load": "Charge / nominal (-)",
    }

    def evalImplementation(self):
        from PyqtSimulator.nodes.signal_bus import inject_incoming
        self._model = None
        try:
            g = GN.Object()
            groupe = self.choice("groupe", "Carrier 30HK100")
            if groupe == SAISIE:
                g.A0, g.A1, g.A2 = self.num("a0"), self.num("a1"), self.num("a2")
            else:
                g.model = groupe
            g.Q_evap_kW = self.num("q")
            g.T_evap_out_C = self.num("te")
            g.T_cond_in_C = self.num("tc")
            g.strict = self.choice("strict", "Oui") == "Oui"
            inject_incoming(self, g)
            g.calculate()
            self._model = g
            self.show_result("cop", fmt(g.COP, "%.3f"))
            self.show_result("pel", fmt(g.W_elec_kW, "%.2f"))
            self.show_result("load", "-" if g.load is None else "%.1f" % (100.0 * g.load))
            self.show_result("tstar", fmt(g.T_star, "%.1f"))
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
