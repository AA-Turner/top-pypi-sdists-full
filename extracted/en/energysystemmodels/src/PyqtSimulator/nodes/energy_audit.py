# -*- coding: utf-8 -*-
"""Audit énergétique : droite énergie-production, remplacement d'équipement, rentabilité, synthèse des actions.

Quatre nœuds autonomes (sans prise) construits depuis l'``INTERFACE`` des classes. Une série ou un tableau se
saisit en littéral Python dans son champ, comme les listes des autres nœuds construits ainsi : décimales au
point, valeurs séparées par des virgules. L'onglet « Configuration » montre le tableau calculé et, pour la
droite, la consommation comparée au modèle et le CUSUM.
"""
from PyqtSimulator.calc_conf import (
    register_node, OP_NODE_ACTION_PLAN_SUMMARY, OP_NODE_ENERGY_PRODUCTION_LINE, OP_NODE_EQUIPMENT_REPLACEMENT,
    OP_NODE_PROJECT_PROFITABILITY)
from PyqtSimulator.interface_node import InterfaceNode

from Facture import ActionPlanSummary
from Facture import EquipmentReplacement
from Facture import ProjectProfitability
from IPMVP import EnergyProductionLine

#: Beggs 2002, Example 4.4, p. 68-69 : gaz (kWh) et degrés-jours de chauffage, août 1989 à mars 1993
BEGGS_GAZ = [
    15490, 23700, 55673, 94382, 106683,
    110745, 96458, 95903, 93265, 60045, 32267, 18849, 12435, 32775, 43924, 95012, 129505,
    140022, 180034, 118524, 112045, 64045, 37724, 18490, 17045, 22483, 66275, 101040, 120500,
    144240, 123140, 91500, 78041, 41004, 20549, 13461, 16062, 28740, 44467, 77206, 112442,
    98950, 98399, 97760]
BEGGS_DJ = [
    18, 36, 109, 199, 239,
    247, 210, 207, 195, 117, 58, 24, 12, 60, 95, 201, 280,
    308, 338, 214, 201, 108, 67, 24, 21, 35, 140, 219, 262,
    323, 271, 232, 195, 96, 39, 18, 26, 61, 103, 197, 290,
    260, 253, 250]


def _tableau(df):
    return "-" if df is None else df.to_string(float_format=lambda v: "%.6g" % v, na_rep="-")


@register_node(OP_NODE_ENERGY_PRODUCTION_LINE)
class CalcNode_EnergyProductionLine(InterfaceNode):
    MODELE = EnergyProductionLine.Object
    icon = "icons/droite_energie_production.svg"
    op_code = OP_NODE_ENERGY_PRODUCTION_LINE
    op_title = "Droite énergie-production"
    content_label_objname = "calc_node_energy_production_line"
    PREVIEW_TITLE = "Réel, modèle et CUSUM par période"
    INPUTS = []
    OUTPUTS = []
    # Beggs 2002, Example 4.4 p. 68-70 : référence août 1989 à décembre 1990 (17 mois), suivi jusqu'à mars 1993
    EXEMPLE = dict(energy=BEGGS_GAZ, variables={'DJ': BEGGS_DJ}, baseline_count=17, energy_unit='kWh')

    def get_config_preview_text(self, overrides=None):
        m = getattr(self, '_model', None)
        return "Simuler pour afficher les périodes." if m is None else _tableau(m.series)

    def get_config_preview_plot_data(self, overrides=None):
        m = getattr(self, '_model', None)
        if m is None:
            return None
        s = m.series
        courbe = lambda nom, cle, couleur: {
            "name": nom, "color": couleur, "points": [(float(i), float(v)) for i, v in s[cle].items()]}
        return {
            "x_ref": None if m.baseline_count is None else float(m.baseline_count),   # fin de la référence
            "x_label": "Période", "x_name": "Période",
            "panels": [
                {"title": "Consommation", "curves": [courbe("Réel", 'reel', "#FF6B35"),
                                                      courbe("Modèle", 'modele', "#2f7fd7")]},
                {"title": "CUSUM (réel − modèle)", "curves": [courbe("CUSUM", 'cusum', "#1B9C85")]}]}


@register_node(OP_NODE_EQUIPMENT_REPLACEMENT)
class CalcNode_EquipmentReplacement(InterfaceNode):
    MODELE = EquipmentReplacement.Object
    icon = "icons/remplacement_equipement.svg"
    op_code = OP_NODE_EQUIPMENT_REPLACEMENT
    op_title = "Remplacement d'équipement (économie)"
    content_label_objname = "calc_node_equipment_replacement"
    INPUTS = []
    OUTPUTS = []
    # Krarti 2011, ex. 9.2 p. 229 : groupe froid de 800 kW, 50 800 kWh/an, retour 4,2 ans
    EXEMPLE = dict(useful_power=800.0, hours=1000.0, efficiency_before=3.5, efficiency_after=4.5, energy_price=0.07,
                   investment=15000.0, currency='$')


@register_node(OP_NODE_PROJECT_PROFITABILITY)
class CalcNode_ProjectProfitability(InterfaceNode):
    MODELE = ProjectProfitability.Object
    icon = "icons/rentabilite_action.svg"
    op_code = OP_NODE_PROJECT_PROFITABILITY
    op_title = "Rentabilité (retour, VAN, TRI)"
    content_label_objname = "calc_node_project_profitability"
    PREVIEW_TITLE = "Flux par année"
    INPUTS = []
    OUTPUTS = []
    # BREF efficacité énergétique 2009, Table 3.26 p. 225 : VAN 536, retour 7,0 ans publiés (TRI publié 6,7 % : faux, 7,16 %)
    EXEMPLE = dict(investment=5000.0, annual_savings=717.0, years=10, discount_rate=0.05, currency='EUR')

    def get_config_preview_text(self, overrides=None):
        m = getattr(self, '_model', None)
        if m is None:
            return "Simuler pour afficher les flux."
        return "\n".join("Année %d : %.6g" % (n, c) for n, c in enumerate(m.flows))


@register_node(OP_NODE_ACTION_PLAN_SUMMARY)
class CalcNode_ActionPlanSummary(InterfaceNode):
    MODELE = ActionPlanSummary.Object
    icon = "icons/synthese_actions.svg"
    op_code = OP_NODE_ACTION_PLAN_SUMMARY
    op_title = "Synthèse des actions d'audit"
    content_label_objname = "calc_node_action_plan_summary"
    PREVIEW_TITLE = "Actions"
    INPUTS = []
    OUTPUTS = []
    # chiffres ronds de démonstration, sans unité ni pays : à remplacer par les actions de l'audit
    EXEMPLE = dict(actions=[('Action 1', 100, 1000, 500), ('Action 2', 200, 2000, 3000),
                            ('Action 3', 50, 500, 250), ('Action 4', 100, 900, 75)], site_consumption=1500.0)

    def get_config_preview_text(self, overrides=None):
        m = getattr(self, '_model', None)
        return "Simuler pour afficher les actions." if m is None else _tableau(m.table)
