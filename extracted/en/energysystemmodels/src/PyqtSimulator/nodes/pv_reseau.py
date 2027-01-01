# -*- coding: utf-8 -*-
"""Nœud « Réseau » (op 994) : injection ou soutirage au réseau public.

Frontend de ``PV.Electrique.Reseau``. Le port reçu donne la puissance
échangée : positive = injectée au réseau, négative = soutirée. Le nœud ne
fixe **aucun tarif** : le prix évité et le tarif d'injection relèvent de
``SolarSystem.summary()`` / de la facture d'énergie, pas du bilan électrique.
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_PV_RESEAU
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.electrical_port import (PortElectrique, amonts_sur,
                                                 kva, lire_entree,
                                                 make_port_electrique)

from PV.Electrique import Reseau


@register_node(OP_NODE_PV_RESEAU)
class CalcNode_PVReseau(CalcNode):
    MODEL_DEPENDENCIES = ['PV/Electrique.py']
    icon = "icons/iso_pv_reseau.svg"
    op_code = OP_NODE_PV_RESEAU
    op_title = "Réseau"
    content_label_objname = "calc_node_pv_reseau"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    INPUTS = [2]
    OUTPUTS = [1]
    FIELDS = [
        ("echange", "Échange si l'entrée est libre (kVA, + injecté)", 0.0),
    ]
    RESULTS = [
        ("echange", "Puissance échangée (kVA, + injectée)"),
        ("injection", "Injection (kVA)"),
        ("soutirage", "Soutirage (kVA)"),
        ("sens", "Sens"),
    ]

    def evalImplementation(self):
        """Entrée branchée → elle impose l'échange ; libre → champ."""
        self._model = None
        node0, out_idx0 = self.getInputWithSocketIndex(0)
        try:
            port = lire_entree(amonts_sur(node0, out_idx0))
            self.value = self.evalOperation(port, None)
        except Exception as erreur:          # refus explicite du modèle
            self.value = None
            self.markInvalid(True)
            self.grNode.setToolTip(str(erreur))
            return None
        self.markDirty(False)
        self.markInvalid(False)
        self.markDescendantsDirty()
        self.grNode.setToolTip("")
        self.evalChildren()
        return self.value

    def evalOperation(self, port_amont, input_signal):
        if port_amont is None:                 # entrée libre : échange saisi
            port = PortElectrique(kva(self.num("echange")), 0.0, amont="champ")
        else:
            port = make_port_electrique(port_amont)
        reseau = Reseau()
        reseau.calculate(port.S_kVA)
        self._model = reseau
        self.show_result("echange", fmt(port.S_kVA, "%.3f"))
        self.show_result("injection", fmt(reseau.injection_kVA, "%.3f"))
        self.show_result("soutirage", fmt(reseau.soutirage_kVA, "%.3f"))
        self.show_result("sens", "injection" if port.S_kVA > 0 else
                         ("soutirage" if port.S_kVA < 0 else "à l'équilibre"))
        self.value = port.copy()
        return self.value
