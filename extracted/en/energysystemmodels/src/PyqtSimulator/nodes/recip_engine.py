# -*- coding: utf-8 -*-
"""Nœud Moteur alternatif (ReciprocatingEngine) : cycle Otto ou Diesel idéalisé.

Bloc autonome (cycle fermé) : l'état d'admission est fixé par les paramètres
`T1`/`P1`. Le nœud n'expose que des paramètres et affiche le rendement et les
travaux/chaleurs spécifiques."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_RECIP_ENGINE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.ReciprocatingEngine.ReciprocatingEngine import Object as Engine


@register_node(OP_NODE_RECIP_ENGINE)
class CalcNode_ReciprocatingEngine(CalcNode):
    icon = "icons/iso_recip_engine.svg"
    op_code = OP_NODE_RECIP_ENGINE
    op_title = "Moteur alternatif"
    content_label_objname = "calc_node_recip_engine"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 400
    WIDTH = 240
    FIELDS = [
        ("r", "Taux de compression r (-)", 9.0),
        ("t3", "T° max fin combustion (°C)", 1800.0),
        ("t1", "T° admission (°C)", 25.0),
        ("p1", "Pression admission (bar)", 1.0),
    ]
    CHOICES = [
        ("cycle", "Cycle", ["otto", "diesel"], "otto"),
    ]
    RESULTS = [
        ("eta", "Rendement (-)"),
        ("wnet", "Travail net (kJ/kg)"),
        ("qin", "Chaleur admise (kJ/kg)"),
        ("cutoff", "Rapport de coupure (-)"),
        ("t2", "T° fin compression (°C)"),
        ("eta_ideal", "Rendement idéal gaz parfait (-)"),
        ("t4", "T° fin détente (°C)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux.
    SIGNAL_LABELS = {
        "eta": "Rendement",
        "eta_ideal": "Rendement idéal (gaz parfait)",
        "T2_degC": "T° fin compression",
        "T4_degC": "T° fin détente",
        "W_net_spec": "Travail net spécifique",
        "Q_in_spec": "Chaleur admise spécifique",
        "cutoff_ratio": "Rapport de coupure",
    }

    def evalImplementation(self):
        try:
            M = Engine()
            M.compression_ratio = self.num("r")
            M.cycle = self.choice("cycle", "otto")
            M.T3_degC = self.num("t3")
            M.T1_degC = self.num("t1")
            M.P1_bar = self.num("p1")
            M.calculate()
            self._model = M          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("eta", fmt(M.eta, "%.3f"))
            self.show_result("wnet", fmt(M.W_net_spec, "%.2f", 1e-3))
            self.show_result("qin", fmt(M.Q_in_spec, "%.2f", 1e-3))
            self.show_result("cutoff", fmt(M.cutoff_ratio, "%.3f"))
            self.show_result("t2", fmt(M.T2_degC, "%.2f"))
            self.show_result("eta_ideal", fmt(M.eta_ideal, "%.3f"))
            self.show_result("t4", fmt(M.T4_degC, "%.2f"))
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
