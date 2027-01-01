# -*- coding: utf-8 -*-
"""Nœud « Charges du site » (op 993) : utilisation de l'électricité produite.

Frontend de ``PV.Electrique.Utilisation``. La consommation est une **entrée**
du modèle : soit un champ (puissance active et facteur de puissance), soit le
port électrique reçu (une courbe de charge agrégée, par exemple la sortie
d'un nœud de bilan). Le nœud absorbe ce qu'on lui donne : il ne décide rien
et ne produit jamais.
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_PV_UTILISATION
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.electrical_port import (PortElectrique, amonts_sur,
                                                 electrique_out, lire_entree,
                                                 make_port_electrique)

from PV.Electrique import Utilisation


@register_node(OP_NODE_PV_UTILISATION)
class CalcNode_PVUtilisation(CalcNode):
    MODEL_DEPENDENCIES = ['PV/Electrique.py']
    icon = "icons/iso_pv_utilisation.svg"
    op_code = OP_NODE_PV_UTILISATION
    op_title = "Charges du site"
    content_label_objname = "calc_node_pv_utilisation"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = []
    INPUTS = [2]
    OUTPUTS = []
    FIELDS = [
        ("puissance", "Puissance active appelée (kW)", 0.0),
        ("cosphi", "Facteur de puissance (-)", 1.0),
    ]
    RESULTS = [
        ("s", "Puissance apparente absorbée (kVA)"),
        ("source", "Origine de la charge"),
    ]

    def evalImplementation(self):
        """Entrée branchée → elle impose la puissance ; libre → champ."""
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
        from PyqtSimulator.nodes.signal_bus import inject_incoming
        u = Utilisation(puissance_kW=self.num("puissance"),
                        facteur_puissance=self.num("cosphi", 1.0))
        # bus de signaux (2026-12-02) : ``puissance_kW`` pilotable, par exemple
        # par une courbe de charge du nœud « Séries chronologiques » ; sans lien
        # de signal, rien ne change
        inject_incoming(self, u)
        if port_amont is None:
            s = u.calculate()
            origine = "champ"
        else:
            port = make_port_electrique(port_amont)
            s = u.calculate(port.S_kVA)
            origine = "port %s" % (port.amont or "?")
        self._model = u
        self.show_result("s", fmt(s, "%.3f"))
        self.show_result("source", origine)
        # port reçu avec du réactif : ses P et Q ; sinon ceux du facteur de
        # puissance saisi (charge au champ) ou cos φ = 1 (port sans réactif)
        if port_amont is None:
            p, q = u.P_kW, u.Q_kvar
        else:
            p, q = (port.P_kW, port.Q_kvar) if s else (0.0, 0.0)
        if not q:                          # cos φ = 1 : P = S exactement
            p = s
        self.value = electrique_out(
            PortElectrique(s, 0.0, amont=self.title, P_kW=p, Q_kvar=q))
        return self.value
