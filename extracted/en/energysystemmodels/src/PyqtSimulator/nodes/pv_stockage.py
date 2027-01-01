# -*- coding: utf-8 -*-
"""Nœud « Stockage électrique » (op 991) : batterie vue d'un nœud.

Frontend de ``PV.Electrique.StockageBatterie`` : un réservoir d'énergie avec
rendement aller-retour et plage d'état de charge, dont la puissance
s'échange avec le nœud électrique. Capacité, puissances et rendement sont
**saisis** (fiche constructeur) : aucune valeur par défaut physique.

Deux régimes :

* **Entrée reliée** au nœud électrique : la batterie suit le **bilan** du
  nœud — elle absorbe l'excédent (charge) et couvre le déficit (décharge).
  Le nœud aval la voit donc *avant* la résolution : la scène doit être
  évaluée une fois par le nœud électrique (voir ``pv_noeud``), qui appelle
  cette entrée en dernier.
* **Entrée libre** : la puissance de charge (``> 0``) ou de décharge
  (``< 0``) vient du champ « consigne ».

Sous le nœud « Séries chronologiques » (980), depuis le 2026-12-02 (item 19 c),
la batterie suit le protocole d'équipement à mémoire (``reset_time_state`` /
``arm_time_step`` / ``time_step_pending``, comme la bâche 963) : l'état de
charge se propage d'un pas au suivant avec le pas RÉEL du fichier, et chaque
simulation repart de l'état initial saisi. Une réévaluation sans pas armé
(affichage) rejoue le dernier pas depuis son état de départ. Hors simulation
temporelle : batterie neuve à chaque calcul, comme avant (bit pour bit).
"""
from PyqtSimulator.calc_conf import register_node, OP_NODE_PV_STOCKAGE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.nodes.electrical_port import (PortElectrique, amonts_sur,
                                                 electrique_out, kva, lire_entree,
                                                 make_port_electrique)

from PV.Electrique import StockageBatterie


@register_node(OP_NODE_PV_STOCKAGE)
class CalcNode_PVStockage(CalcNode):
    MODEL_DEPENDENCIES = ['PV/Electrique.py']
    icon = "icons/iso_pv_stockage.svg"
    op_code = OP_NODE_PV_STOCKAGE
    op_title = "Stockage électrique"
    content_label_objname = "calc_node_pv_stockage"

    SOCKET_POS_INPUTS = [("center", 50, -37, -11)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -22)]
    INPUTS = [2]
    OUTPUTS = [1]
    FIELDS = [
        ("capacite", "Capacité (kWh)", 10.0),
        ("soc", "État de charge initial (-)", 0.5),
        ("soc_min", "État de charge mini (-)", 0.1),
        ("soc_max", "État de charge maxi (-)", 0.9),
        ("p_charge", "Puissance de charge max (kW)", 5.0),
        ("p_decharge", "Puissance de décharge max (kW, 0 = idem charge)", 0.0),
        ("eta", "Rendement aller-retour (-)", 0.9),
        ("dt", "Pas de temps (h)", 1.0),
        ("consigne", "Consigne si l'entrée est libre (kVA, + charge)", 0.0),
    ]
    RESULTS = [
        ("s_noeud", "Puissance au nœud (kVA, + décharge)"),
        ("soc", "État de charge (-)"),
        ("energie", "Énergie stockée (kWh)"),
        ("sature", "Limite atteinte"),
        ("consigne", "Consigne appliquée (kVA)"),
    ]

    # --- protocole d'équipement à mémoire (nœud « Séries chronologiques ») ---
    _sim_driven = False
    _sim_dt_s = None
    _sim_pending = False
    _sim_soc_start = None
    _sim_soc_now = None

    def reset_time_state(self):
        self._sim_driven = True
        self._sim_dt_s = None
        self._sim_pending = False
        self._sim_soc_start = self._sim_soc_now = self.num("soc")

    def arm_time_step(self, dt_s):
        self._sim_soc_start = self._sim_soc_now       # le pas précédent est acquis
        self._sim_dt_s = max(1e-6, float(dt_s))
        self._sim_pending = True

    def time_step_pending(self):
        return bool(self._sim_pending)

    def _batterie(self, soc=None):
        """Instance neuve ; ``soc`` : état de départ (simulation temporelle)."""
        p_dec = self.num("p_decharge")
        return StockageBatterie(
            capacite_kWh=self.num("capacite"),
            soc=self.num("soc") if soc is None else soc,
            soc_min=self.num("soc_min"),
            soc_max=self.num("soc_max"),
            puissance_charge_kW=self.num("p_charge"),
            puissance_decharge_kW=(p_dec if p_dec > 0.0 else None),
            rendement_aller_retour=self.num("eta"))

    def evalImplementation(self):
        """Entrée branchée au nœud → la batterie suit son bilan ; libre → consigne."""
        self._model = None
        node0, out_idx0 = self.getInputWithSocketIndex(0)
        port = lire_entree(amonts_sur(node0, out_idx0))
        self.value = self.evalOperation(port, None)
        self.markDirty(False)
        self.markInvalid(False)
        self.markDescendantsDirty()
        self.grNode.setToolTip("")
        self.evalChildren()
        return self.value

    def evalOperation(self, port_amont, input_signal):
        """``port_amont`` : bilan du nœud (kVA à absorber) ou None si libre."""
        if port_amont is None:
            consigne = kva(self.num("consigne"))
        else:
            port = make_port_electrique(port_amont)
            # > 0 : le nœud laisse un excédent. La batterie échange de l'ACTIF :
            # le réactif du bilan n'est pas une énergie à stocker (P = S sans Q)
            consigne = port.P_kW
        if self._sim_driven:
            b = self._batterie(soc=self._sim_soc_start)
            dt_h = (self._sim_dt_s / 3600.0 if self._sim_dt_s
                    else max(1e-6, self.num("dt", 1.0)))
            b.calculate(consigne, dt_h=dt_h)
            self._sim_soc_now = b.soc
            self._sim_pending = False
        else:
            b = self._batterie()
            b.calculate(consigne, dt_h=max(1e-6, self.num("dt", 1.0)))
        self._model = b
        self.show_result("s_noeud", fmt(b.S_sortie_kVA, "%.3f"))
        self.show_result("soc", fmt(b.soc, "%.4f"))
        self.show_result("energie", fmt(b.energie_kWh, "%.3f"))
        self.show_result("sature", b.sature or "-")
        self.show_result("consigne", fmt(consigne, "%.3f"))
        self.value = electrique_out(
            PortElectrique(b.S_sortie_kVA, 0.0, amont=self.title))
        return self.value
