# -*- coding: utf-8 -*-
"""Études tarifaires Sonelgaz (Algérie) : électricité HTA sur 12 mois et gaz T21 contre T22, construites depuis l'``INTERFACE``.

Pré-remplies avec le site anonyme de 12 mois de la formation « Auditeur énergétique DZ » (électricité) et avec des
consommations d'essai (gaz : la formation n'a pas de corrigé). Autonomes, sans raccord.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_SONELGAZ_GAS_TARIFF_STUDY, OP_NODE_SONELGAZ_TARIFF_STUDY)
from PyqtSimulator.interface_node import InterfaceNode
from PyqtSimulator.nodes.esm_node_helpers import fmt

from Facture import SonalgazGasTariffStudy, SonalgazTariffStudy


class _EtudeNode(InterfaceNode):
    """Montants en dinars affichés au centime (l'affichage commun garde cinq chiffres)."""

    def _publier(self, m):
        super()._publier(m)
        for r in m.INTERFACE['resultats']:
            v = getattr(m, r['k'])
            if r['u'].startswith('DA') and v is not None:
                self.show_result(r['k'], fmt(v, "%.2f"))


@register_node(OP_NODE_SONELGAZ_TARIFF_STUDY)
class CalcNode_SonalgazTariffStudy(_EtudeNode):
    MODELE = SonalgazTariffStudy.Object
    icon = "icons/etude_tarif_sonelgaz.svg"
    op_code = OP_NODE_SONELGAZ_TARIFF_STUDY
    op_title = "Étude tarifaire Sonelgaz (Algérie)"
    content_label_objname = "calc_node_sonalgaz_tariff_study"
    INPUTS = []
    OUTPUTS = []
    # site anonyme de la formation ; cos phi 0,894427 = seuil de facturation (tan phi 0,5)
    EXEMPLE = dict(
        annee=2024, PMD_kW=5000, cos_phi_vise=0.894427191, part_pointe_deplacee=0.1,
        nuit_kWh=[202804, 217993, 201167, 115193, 286333, 146835, 247031, 369583, 305021, 281545, 275533, 297475],
        pointe_kWh=[141759, 145327, 118498, 97162, 133493, 137673, 173535, 217986, 218291, 193899, 167396, 183022],
        pleines_kWh=[428565, 458237, 405548, 327567, 480865, 454277, 536368, 666547, 663819, 574883, 571505, 548635],
        reactif_kvarh=[485430, 582356, 507710, 390895, 595144, 516419, 636086, 818822, 798883, 726059, 679923, 689292],
        PMA_kW=[2726, 2520, 2862, 2322, 2877, 2974, 3023, 3165, 3322, 3028, 3059, 2847])


@register_node(OP_NODE_SONELGAZ_GAS_TARIFF_STUDY)
class CalcNode_SonalgazGasTariffStudy(_EtudeNode):
    MODELE = SonalgazGasTariffStudy.Object
    icon = "icons/etude_tarif_gaz_sonelgaz.svg"
    op_code = OP_NODE_SONELGAZ_GAS_TARIFF_STUDY
    op_title = "Gaz Sonelgaz (Algérie) : T21 / T22"
    content_label_objname = "calc_node_sonalgaz_gas_tariff_study"
    INPUTS = []
    OUTPUTS = []
    # consommation d'essai, au-dessus du seuil de 74 703 th/mois
    EXEMPLE = dict(annee=2024, DMD_th_h=1000, code_tarif='22', gaz_th=[100000] * 12)
