# -*- coding: utf-8 -*-
"""Nœud « Compensation d'un moteur » (op 701, autonome, sans port).

Frontend de ``Electrical.MotorPFCompensation`` : à partir du courant, du
cos φ et de la tension, calcule le réactif à compenser, la valeur normalisée
retenue dans la gamme de condensateurs, le nouveau cos φ et les gains de
courant et de pertes Joule. ⚠️ La limite par défaut ``tan φ ≤ 0,5`` est la
règle ALGÉRIENNE du module ; un cos φ cible la remplace (pénalités France :
TURPE / ATRD, hors de ce nœud). Pré-rempli : moteur de 56 A, cos φ 0,83,
400 V (exemple du test du module).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_MOTOR_PF_COMPENSATION
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from Electrical.MotorPFCompensation import MotorPFCompensation, GAMMES_KVAR


@register_node(OP_NODE_MOTOR_PF_COMPENSATION)
class CalcNode_MotorPFCompensation(CalcNode):
    icon = "icons/iec_moteur_condensateur.svg"
    op_code = OP_NODE_MOTOR_PF_COMPENSATION
    op_title = "Compensation d'un moteur"
    content_label_objname = "calc_node_motor_pf"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 530
    WIDTH = 270
    CHOICES = [
        ("gamme", "Gamme de condensateurs", list(GAMMES_KVAR), "complete"),
        ("triphase", "Réseau", ["Triphasé", "Monophasé"], "Triphasé"),
    ]
    FIELDS = [
        ("i", "Courant nominal (A)", 56.0),
        ("cosphi", "cos φ nominal (-)", 0.83),
        ("u", "Tension (V)", 400.0),
        ("cible", "cos φ visé (0 = limite tan φ ≤ 0,5)", 0.0),
        ("qc", "Qc imposé (kVAr, 0 = valeur normalisée)", 0.0),
    ]
    RESULTS = [
        ("p", "Puissance active (kW)"),
        ("q", "Réactif initial (kVAr)"),
        ("qc_th", "Qc théorique (kVAr)"),
        ("qc", "Qc retenu (kVAr)"),
        ("i_new", "Courant après compensation (A)"),
        ("cosphi_new", "cos φ après compensation (-)"),
        ("gain_i", "Gain de courant (%)"),
        ("gain_p", "Gain de pertes Joule (%)"),
        ("conforme", "Q ≤ 0,5 P"),
    ]
    SIGNAL_LABELS = {
        "P": "Puissance active (kW)",
        "Qc": "Compensation retenue (kVAr)",
        "cos_phi_new": "cos φ après compensation (-)",
        "I_new": "Courant après compensation (A)",
    }

    def evalImplementation(self):
        self._model = None
        try:
            cible = self.num("cible")
            qc = self.num("qc")
            m = MotorPFCompensation(
                I=self.num("i"), cos_phi=self.num("cosphi"), U=self.num("u"),
                cos_phi_cible=cible if cible > 0 else None,
                Qc_impose=qc if qc > 0 else None,
                gamme=self.choice("gamme", "complete"),
                three_phase=self.choice("triphase", "Triphasé") == "Triphasé")
            m.calculate()
            self._model = m
            self.show_result("p", fmt(m.P, "%.3f"))
            self.show_result("q", fmt(m.Q, "%.3f"))
            self.show_result("qc_th", fmt(m.Qc_th, "%.2f"))
            self.show_result("qc", fmt(m.Qc, "%.2f"))
            self.show_result("i_new", fmt(m.I_new, "%.1f"))
            self.show_result("cosphi_new", fmt(m.cos_phi_new, "%.4f"))
            self.show_result("gain_i", fmt(m.gain_I, "%.2f"))
            self.show_result("gain_p", fmt(m.gain_pertes, "%.2f"))
            self.show_result("conforme", "oui" if m.conforme else "non")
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
