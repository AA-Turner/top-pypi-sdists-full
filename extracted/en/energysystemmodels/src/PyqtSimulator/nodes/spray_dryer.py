# -*- coding: utf-8 -*-
"""Nœud Séchage par atomisation — tour de séchage air chaud / produit pulvérisé.

Le produit liquide est pulvérisé dans un courant d'air chaud : l'eau s'évapore,
la poudre est récupérée en pied de tour. Le bilan couple air humide et matière
sèche, et donne la consommation spécifique — l'indicateur qui pilote la facture
énergétique d'une tour de séchage (lait, café, détergents).

Le modèle `ThermodynamicCycles.SprayDryer` était livré et testé sans nœud
correspondant. Référence : Gicquel, ch.17."""

import math

from PyqtSimulator.calc_conf import register_node, OP_NODE_SPRAY_DRYER
from PyqtSimulator.nodes.esm_node_helpers import (CalcNode, air_out, courant_relie, fmt,
                                                  is_air_payload, make_air_port, port_relie)
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.SprayDryer.SprayDryer import Object as SprayDryer


@register_node(OP_NODE_SPRAY_DRYER)
class CalcNode_SprayDryer(CalcNode):
    icon = "icons/iso_sechoir_atomisation.svg"
    op_code = OP_NODE_SPRAY_DRYER
    op_title = "Séchage par atomisation"
    content_label_objname = "calc_node_spray_dryer"

    #: entrées : air chaud, produit liquide ; sortie : air humide (la poudre se lit par signal)
    SOCKET_POS_INPUTS = [('center', 50, -37, -11), ('center', 50, 0, -37)]
    SOCKET_POS_OUTPUTS = [('center', 50, 37, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1]
    #: sans liaison, le nœud calcule avec ses champs (comportement d'origine)
    OPTIONAL_INPUT_INDICES = (0, 1)
    HEIGHT = 430
    WIDTH = 260
    # Valeurs par défaut = tour de sechage de lait ecreme (Gicquel ch.17),
    # celle du golden test. Le rapport air sec / produit n'est pas libre : trop
    # peu d'air et l'air de sortie sort du domaine de validite de CoolProp
    # (humidite relative > 100 %), le nœud s'ouvrant alors sur une exception.
    FIELDS = [
        ("mprod", "Produit liquide entrant (kg/s)", 0.1211),
        ("xin", "Matière sèche entrée (-)", 0.3942),
        ("xout", "Matière sèche poudre (-)", 0.942),
        ("tprod", "T° produit entrée (°C)", 25.0),
        ("mair", "Air sec (kg/s)", 2.471),
        ("win", "Humidité absolue entrée (kg/kg)", 0.008),
        ("tair", "T° air entrée (°C)", 160.0),
        ("pbar", "Pression (bar)", 1.01325),
        ("loss", "Pertes thermiques (-)", 0.0),
        ("tavant", "T° air avant réchauffeur (°C, vide = règle 2 × chaleur de séchage)", ""),
    ]
    RESULTS = [
        ("mevap", "Eau évaporée (kg/s)"),
        ("mpowder", "Poudre produite (kg/s)"),
        ("tout", "T° air sortie (°C)"),
        ("wout", "Humidité absolue sortie (kg/kg)"),
        ("dq", "Puissance thermique (kW)"),
        ("spec", "Consommation spécifique (kJ/kg)"),
        ("rh", "Humidité relative sortie (%)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "mdot_evaporated": "Eau évaporée (kg/s)",
        "mdot_powder": "Poudre produite (kg/s)",
        "T_air_out_degC": "T° air sortie (°C)",
        "w_out": "Humidité absolue sortie (kg/kg)",
        "dQ_kW": "Puissance thermique (kW)",
        "specific_consumption_kJ_kg": "Consommation spécifique (kJ/kg)",
        "RH_out_pct": "Humidité relative sortie (%)",
        "combustion_heat_kW": "Apport de chauffage de l'air (kW)",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        try:
            S = SprayDryer()
            S.mdot_product_in = self.num("mprod")
            S.x_in = self.num("xin")
            S.x_out = self.num("xout")
            S.T_product_in_degC = self.num("tprod")
            S.mdot_dry_air = self.num("mair")
            S.w_in = self.num("win")
            S.T_air_in_degC = self.num("tair")
            S.P_bar = self.num("pbar")
            S.loss_fraction = self.num("loss")
            # Facultatif (Gicquel 2021, ch. 17, fig. 17.22 p. 490) : vide = règle historique.
            t_avant = self.num("tavant", float("nan"))
            S.T_air_before_heater_degC = None if math.isnan(t_avant) else t_avant
            air = courant_relie(self, 0)
            if air is not None and not is_air_payload(air):
                raise ValueError("Entrée 1 : air humide attendu (nœud « Air neuf » ou CTA), un fluide arrive.")
            S.alimenter(None if air is None else make_air_port(air), port_relie(self, 1))
            S.calculate()
            self._model = S          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("mevap", fmt(S.mdot_evaporated, "%.4f"))
            self.show_result("mpowder", fmt(S.mdot_powder, "%.4f"))
            self.show_result("tout", fmt(S.T_air_out_degC, "%.1f"))
            self.show_result("wout", fmt(S.w_out, "%.5f"))
            self.show_result("dq", fmt(S.dQ_kW, "%.2f"))
            self.show_result("spec", fmt(S.specific_consumption_kJ_kg, "%.0f"))
            self.show_result("rh", fmt(S.RH_out_pct, "%.1f"))
            self.value = air_out(S.air_sortant())
            self.markDirty(False)
            self.markInvalid(False)
            self.grNode.setToolTip("")
            return self.value
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None
