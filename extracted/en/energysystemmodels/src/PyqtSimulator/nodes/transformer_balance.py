# -*- coding: utf-8 -*-
"""Nœud « Pertes de transformateur » (op 702, autonome, sans port).

Frontend de ``Electrical.TransformerEnergyBalance`` (modèle de pertes CEI :
pertes à vide, pertes en charge au carré du taux de charge, réactif à vide et
de fuite), sur ``n`` transformateurs identiques en parallèle. Les coûts sont
optionnels (0 = non calculés), dans la devise saisie. Pré-rempli : exercice 1
de l'APRUE (1 000 kVA, P0 2,7 kW, Pcc 78,8 kW, Ucc 5,8 %, I0 2,7 %, charge
777,75 kVA, 5 280 h en charge, 8 760 h à vide), repris dans les tests du module.

CHAÎNAGE (2026-12-02, item 20 (2)) : l'entrée électrique, si elle est
branchée (charges du site, nœud électrique PV…), fournit la charge S_ch
(son MODULE : puissance fournie par le réseau à travers le transformateur ;
l'injection vers le réseau n'est pas modélisée). La sortie publie la
puissance appelée au réseau :
    P_amont = S_ch cos φ + ΔP0 + ΔPch ;  Q_amont = S_ch sin φ + ΔQ0 + ΔQch ;
    S_amont = √(P_amont² + Q_amont²)
avec le cos φ de la charge saisi (champ « chaînage »). Entrée libre : S_ch
saisie, calcul inchangé.

NOMBRE ÉCONOMIQUE (2026-12-24) : « Transformateurs installés » > 0 donne le nombre à laisser
sous tension, les charges de couplage et le gain. L'exercice pré-rempli a une plaque impossible
(100·Pcc/S_n = 7,88 % > Ucc = 5,8 %) : l'infobulle le signale, le calcul n'est pas bloqué.
"""
import warnings

from PyqtSimulator.calc_conf import register_node, OP_NODE_TRANSFORMER_BALANCE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException
from PyqtSimulator.nodes.electrical_port import (PortElectrique, amonts_sur,
                                                 electrique_out, lire_entree,
                                                 make_port_electrique)
import math

from Electrical.TransformerEnergyBalance import TransformerEnergyBalance, TransformerImpedanceWarning


@register_node(OP_NODE_TRANSFORMER_BALANCE)
class CalcNode_TransformerBalance(CalcNode):
    icon = "icons/iec_transformateur.svg"
    op_code = OP_NODE_TRANSFORMER_BALANCE
    op_title = "Pertes de transformateur"
    content_label_objname = "calc_node_transformer_balance"

    SOCKET_POS_INPUTS = [("center", 50, 0, 44)]
    SOCKET_POS_OUTPUTS = [("center", 50, 0, -44)]
    SIGNAL_SOCKET_POS = ("center", 50, 30, 0)
    INPUTS = [2]
    OUTPUTS = [1]
    HEIGHT = 700
    WIDTH = 280
    FIELDS = [
        ("sn", "Puissance nominale S_n (kVA)", 1000.0),
        ("p0", "Pertes à vide P0 (kW)", 2.7),
        ("pcc", "Pertes en charge Pcc (kW)", 78.8),
        ("ucc", "Tension de court-circuit Ucc (%)", 5.8),
        ("i0", "Courant à vide I0 (%)", 2.7),
        ("sch", "Charge totale S_ch (kVA)", 777.75),
        ("n", "Transformateurs en parallèle (-)", 1),
        ("hch", "Heures en charge par an (h)", 5280.0),
        ("h0", "Heures sous tension par an (h)", 8760.0),
        ("ca", "Prix de l'énergie active (/kWh, 0 = sans coût)", 0.0),
        ("cr", "Prix de l'énergie réactive (/kVArh, 0 = sans coût)", 0.0),
        ("cosphi", "cos φ de la charge (chaînage par l'entrée)", 1.0),
        ("ninst", "Transformateurs installés (0 = sans étude du nombre)", 0),
    ]
    RESULTS = [
        ("taux", "Taux de charge (%)"),
        ("dp0", "Pertes actives à vide (kW)"),
        ("dpch", "Pertes actives en charge (kW)"),
        ("dq", "Pertes réactives (kVAr)"),
        ("ea", "Énergie active perdue (kWh/an)"),
        ("er", "Énergie réactive (kVArh/an)"),
        ("cout", "Coût des pertes (/an)"),
        ("s_amont", "Puissance appelée au réseau (kVA)"),
        ("neco", "Nombre économique en service (-)"),
        ("seuils", "Charges de couplage (kVA)"),
        ("gain", "Gain au nombre économique (kWh/an ou /an)"),
    ]
    SIGNAL_LABELS = {
        "taux_charge": "Taux de charge (%)",
        "dP_energy_active": "Énergie active perdue (kWh/an)",
        "dQ_energy_reactive": "Énergie réactive perdue (kVArh/an)",
        "Cet": "Coût total des pertes (/an)",
        "n_economic": "Nombre économique en service (-)",
        "dP_energy_saving": "Énergie active gagnée au nombre économique (kWh/an)",
        "cost_saving": "Coût gagné au nombre économique (/an)",
        "u_R": "Chute ohmique à pleine charge (%)",
    }

    def evalImplementation(self):
        self._model = None
        try:
            ca, cr = self.num("ca"), self.num("cr")
            node0, out0 = self.getInputWithSocketIndex(0)
            port = lire_entree(amonts_sur(node0, out0)) if node0 is not None else None
            s_ch = (abs(make_port_electrique(port).S_kVA) if port is not None
                    else self.num("sch"))
            t = TransformerEnergyBalance(
                S_n=self.num("sn"), P0=self.num("p0"), Pcc=self.num("pcc"),
                Ucc=self.num("ucc"), I0=self.num("i0"), S_ch=s_ch,
                n=max(1, int(round(self.num("n", 1)))),
                hours_load=self.num("hch"), hours_noload=self.num("h0"),
                cost_active=ca if ca > 0 else None,
                cost_reactive=cr if cr > 0 else None,
                n_installed=self.num("ninst", 0) or None)
            with warnings.catch_warnings():         # message repris dans l'infobulle
                warnings.simplefilter("ignore", TransformerImpedanceWarning)
                t.calculate()
            self._model = t
            self.show_result("taux", fmt(t.taux_charge, "%.2f"))
            self.show_result("dp0", fmt(t.dP0_tot, "%.3f"))
            self.show_result("dpch", fmt(t.dPch_tot, "%.3f"))
            self.show_result("dq", fmt(t.dQ0_tot + t.dQch_tot, "%.3f"))
            self.show_result("ea", fmt(t.dP_energy_active, "%.1f"))
            self.show_result("er", fmt(t.dQ_energy_reactive, "%.1f"))
            self.show_result("cout", "-" if t.Cet is None else fmt(t.Cet, "%.2f"))
            gain = t.dP_energy_saving if t.cost_saving is None else t.cost_saving
            self.show_result("neco", "-" if t.n_economic is None else str(t.n_economic))
            self.show_result("seuils", " ; ".join(fmt(s, "%.0f") for s in t.switching_loads or []) or "-")
            self.show_result("gain", "-" if gain is None else fmt(gain, "%.0f"))
            cphi = self.num("cosphi", 1.0)
            if not 0.0 < cphi <= 1.0:
                raise ValueError("cos φ de la charge hors de ]0 ; 1] : %r" % cphi)
            if port is not None and port.Q_kvar:     # charge reçue avec son réactif
                cphi = abs(port.P_kW) / s_ch
            p_up = t.S_ch * cphi + t.dP0_tot + t.dPch_tot
            q_up = t.S_ch * math.sqrt(1.0 - cphi * cphi) + t.dQ0_tot + t.dQch_tot
            self.S_amont_kVA = math.hypot(p_up, q_up)
            self.show_result("s_amont", fmt(self.S_amont_kVA, "%.3f"))
            self.value = electrique_out(PortElectrique(
                self.S_amont_kVA, 0.0, amont=self.title, P_kW=p_up, Q_kvar=q_up))
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip(" ".join(filter(None, (
                "Surcharge : %.1f %% de S_n" % t.taux_charge if t.surcharge else "", t.message))))
            self.markDescendantsDirty()
            self.evalChildren()
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
