# -*- coding: utf-8 -*-
"""Nœud « Onduleur » (op 990) : conversion continu → alternatif.

Frontend de ``PV.Electrique.Onduleur``. Entrée : port électrique continu
(typiquement la sortie d'un générateur) ; sortie : port électrique
alternatif. Le rendement est **saisi** : celui du cas (fiche constructeur,
ou une hypothèse déclarée). La puissance alternative maximale (``Paco``) est
facultative : saisie, elle écrête la sortie. Les autres limites (``Vdcmax``,
``Idcmax``, plage MPPT) ne sont pas vérifiées ici — c'est le rôle de
``SolarSystem.dimensionner_chaines()``, dont les valeurs se lisent dans
:doc:`/009-pv-solaire/index`.
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_PV_ONDULEUR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.electrical_port import (PortElectrique, amonts_sur,
                                                 electrique_out, lire_entree,
                                                 make_port_electrique)

from PV.Electrique import Onduleur


@register_node(OP_NODE_PV_ONDULEUR)
class CalcNode_PVOnduleur(CalcNode):
    MODEL_DEPENDENCIES = ['PV/Electrique.py']
    icon = "icons/iso_pv_onduleur.svg"
    op_code = OP_NODE_PV_ONDULEUR
    op_title = "Onduleur"
    content_label_objname = "calc_node_pv_onduleur"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    INPUTS = [2]
    OUTPUTS = [1]
    FIELDS = [
        ("rendement", "Rendement continu → alternatif (-)", 0.96),
        ("p_max", "Puissance alternative max (kW, 0 = non limitée)", 0.0),
    ]
    RESULTS = [
        ("s_entree", "Puissance reçue (kVA)"),
        ("s_out", "Puissance fournie (kVA)"),
        ("pertes", "Pertes (kW)"),
        ("u_dc", "Tension continue (V)"),
        ("ecretee", "Puissance écrêtée (kW)"),
    ]

    def evalImplementation(self):
        """Entrée branchée → elle impose la puissance continue ; libre → 0 kVA."""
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

    def evalOperation(self, port_dc, input_signal):
        port = PortElectrique(0.0) if port_dc is None else make_port_electrique(port_dc)
        p_max = self.num("p_max", 0.0)
        onduleur = Onduleur(rendement=self.num("rendement"),
                            puissance_max_kW=p_max if p_max != 0.0 else None)
        onduleur.calculate(port.S_kVA, port.U_V)
        self._model = onduleur
        self.show_result("s_entree", fmt(onduleur.S_entree_kVA, "%.3f"))
        self.show_result("s_out", fmt(onduleur.S_sortie_kVA, "%.3f"))
        self.show_result("pertes", fmt(onduleur.pertes_kW, "%.3f"))
        self.show_result("u_dc", fmt(onduleur.U_V, "%.2f"))
        self.show_result("ecretee", fmt(onduleur.P_ecretee_kW, "%.3f"))
        self.value = electrique_out(
            PortElectrique(onduleur.S_sortie_kVA, 0.0, amont=self.title))
        return self.value
