# -*- coding: utf-8 -*-
"""Nœud « Nœud électrique » (op 992) : jonction à somme de courants.

Frontend de ``PV.Electrique.NoeudElectrique``. Il réunit ce qui doit
s'échanger à la même tension : la production de l'onduleur (entrée 0) et,
si elle existe, une puissance imposée (entrée 1). Ce qui **sort** du nœud se
répartit entre les branches aval (charges, réseau, stockage), lues sur leurs
sockets.

P et Q s'additionnent séparément dès qu'une branche porte du réactif (cos φ
différents) ; le bilan S prend alors le signe de P. Sans réactif, les kVA
s'ajoutent comme avant.

Le bilan publié est ``entrées − sorties`` :

* ``reste > 0`` — excédent : le stockage le charge, puis le réseau l'injecte ;
* ``reste < 0`` — déficit : le stockage le couvre, puis le réseau le fournit.

Depuis le 2026-12-02, chaque entrée accepte **plusieurs liens** : toutes les
sources branchées sur l'entrée 0 s'additionnent, toutes les consommations
branchées sur l'entrée 1 aussi (avant : un seul lien par entrée, le second
remplaçait le premier). Les branches aval raccordées à la **sortie** restent
lues comme avant. Un nœud à un lien par entrée calcule exactement la même chose.

Les entrées sont lues **une fois** ; les notations déduites de leurs socles
électriques ne transportent pas d'état entre deux calculs (une batterie
neuve à chaque évaluation, cf. ``pv_stockage``).
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_PV_NOEUD
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.electrical_port import (PortElectrique,
                                                 PortElectriqueError, amonts_sur,
                                                 electrique_out, lire_entree)

from PV.Electrique import NoeudElectrique


@register_node(OP_NODE_PV_NOEUD)
class CalcNode_PVNoeud(CalcNode):
    MODEL_DEPENDENCIES = ['PV/Electrique.py']
    icon = "icons/iso_pv_noeud.svg"
    op_code = OP_NODE_PV_NOEUD
    op_title = "Nœud électrique"
    content_label_objname = "calc_node_pv_noeud"

    SOCKET_POS_INPUTS = [("center", 25, -37, -11), ("center", 75, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    INPUTS = [2, 2]
    OUTPUTS = [1]
    FIELDS = []
    RESULTS = [
        ("s_entree", "Puissance entrante (kVA)"),
        ("s_sortie", "Puissance appelée à l'aval (kVA)"),
        ("reste", "Bilan (kVA, + excédent)"),
        ("sens", "Régime"),
        ("p", "Bilan actif (kW)"),
        ("q", "Bilan réactif (kvar)"),
        ("cosphi", "Facteur de puissance du bilan (-)"),
    ]

    def initSettings(self):
        super().initSettings()
        self.input_multi_edged = True        # plusieurs sources / consommations

    def deserialize(self, data, hashmap={}, restore_id=True, *args, **kwargs):
        res = super().deserialize(data, hashmap, restore_id, *args, **kwargs)
        for socket in self.inputs:           # scènes anciennes : sockets « SE » sauvés
            socket.is_multi_edges = True
        return res

    def _amonts(self, index):
        """(nœud, socket de sortie) de CHAQUE lien branché sur l'entrée ``index``."""
        liens = []
        for edge in list(self.inputs[index].edges) if index < len(self.inputs) else []:
            autre = edge.getOtherSocket(self.inputs[index])
            if autre is not None and autre.node is not None:
                liens.append((autre.node, autre.index))
        return liens

    def evalImplementation(self):
        """Entrée 0 : production ; entrée 1 : consommation ; sortie : bilan.

        Ce qui **entre** dans le nœud vient de l'amont (onduleur) ; ce qui en
        **sort** va aux branches aval (charges, réseau, stockage), lues sur
        leurs sockets. Une socket d'entrée ne peut pas porter une
        consommation : elle est lue comme une source.
        """
        self._model = None
        entrees, sorties = [], []
        for index, destination in ((0, entrees), (1, sorties)):
            for node, out_idx in self._amonts(index):
                port = lire_entree(amonts_sur(node, out_idx))
                if port is not None:
                    destination.append((port.amont or "entrée %d" % index, port.S_kVA)
                                       + ((port.P_kW, port.Q_kvar) if port.Q_kvar else ()))
        self.value = self.evalOperation((entrees, sorties), None)
        self.markDirty(False)
        self.markInvalid(False)
        self.markDescendantsDirty()
        self.grNode.setToolTip("")
        self.evalChildren()
        return self.value

    def evalOperation(self, branches, input_signal):
        """``branches`` : (entrées, sorties), couples (nom, S kVA) dans le sens du
        flux, ou (nom, S, P, Q) pour une branche avec du réactif."""
        if isinstance(branches, (PortElectrique, int, float)) or (
                branches is not None and not hasattr(branches, "__len__")):
            raise PortElectriqueError(
                "Nœud électrique : entrée non électrique reçue (%s). Relier une "
                "sortie fluide ou de chaleur à ce nœud n'a pas de sens."
                % type(branches).__name__)
        entrees, sorties = branches or ((), ())
        noeud = NoeudElectrique()
        reactif = any(len(b) > 2 for b in list(entrees) + list(sorties))
        for liste, aval in ((entrees, False), (sorties, True)):
            for nom, s, *pq in liste:
                if reactif:                # un port sans réactif est à cos φ = 1
                    p, q = pq or (s, 0.0)
                    noeud.brancher(nom, aval=aval, p_kW=p, q_kvar=q)
                else:
                    noeud.brancher(nom, s, aval=aval)
        bilan = noeud.calculate()
        p_bilan, q_bilan = (noeud.P_kW, noeud.Q_kvar) if reactif else (bilan, 0.0)
        self._model = noeud
        self.show_result("s_entree", fmt(noeud.S_entree_kVA, "%.3f"))
        self.show_result("s_sortie", fmt(noeud.S_sortie_kVA, "%.3f"))
        self.show_result("reste", fmt(bilan, "%.3f"))
        self.show_result("sens", "excédent" if bilan > 1e-9 else
                         ("déficit" if bilan < -1e-9 else "équilibré"))
        self.show_result("p", fmt(p_bilan, "%.3f"))
        self.show_result("q", fmt(q_bilan, "%.3f"))
        self.show_result("cosphi", fmt(abs(p_bilan / bilan), "%.3f") if bilan else "-")
        self.value = electrique_out(PortElectrique(bilan, 0.0, amont=self.title,
                                                   P_kW=p_bilan, Q_kvar=q_bilan))
        return self.value
