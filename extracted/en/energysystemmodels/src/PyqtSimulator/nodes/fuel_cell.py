# -*- coding: utf-8 -*-
"""Nœud Pile à combustible (FuelCell) : production d'électricité à partir
d'hydrogène.

Bloc autonome : piloté par le débit d'hydrogène `mdot_H2` (kg/h). Le nœud
n'expose que des paramètres et affiche la puissance électrique produite, l'eau
formée et la chaleur fatale (cogénération)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_FUEL_CELL
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.FuelCell.FuelCell import Object as FuelCell


@register_node(OP_NODE_FUEL_CELL)
class CalcNode_FuelCell(CalcNode):
    icon = "icons/iso_fuel_cell.svg"
    op_code = OP_NODE_FUEL_CELL
    op_title = "Pile à combustible"
    content_label_objname = "calc_node_fuel_cell"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 450
    WIDTH = 250
    CHOICES = [
        ("donnee", "Donnée", ["Débit H2 imposé", "Puissance électrique visée"], "Débit H2 imposé"),
        ("op", "Point de fonctionnement", ["Rendement HHV imposé", "Tension de cellule"],
         "Rendement HHV imposé"),
    ]
    FIELDS = [
        ("mh2", "Débit H2 (kg/h)", 3.6),
        ("ptarget", "Puissance électrique visée (kW)", 50.0),
        ("eta", "Rendement HHV (-)", 0.50),
        ("vcell", "Tension de cellule (V)", 0.7),
        ("tout", "T° sortie eau (°C)", 60.0),
        ("pout", "Pression sortie (bar)", 1.5),
    ]
    RESULTS = [
        ("pel", "Puissance électrique (kW)"),
        ("mh2c", "Débit H2 consommé (kg/h)"),
        ("etahhv", "Rendement HHV effectif (-)"),
        ("mh2o", "Débit eau produite (kg/h)"),
        ("qwaste", "Chaleur fatale (kW)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "P_el_W": "Puissance électrique (W)",
        "eta_HHV_out": "Rendement HHV effectif",
        "mdot_H2_in": "Débit H2 (kg/s)",
        "mdot_H2O": "Débit eau produite (kg/s)",
        "Q_waste": "Chaleur fatale (W)",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        try:
            M = FuelCell()
            if self.choice("donnee", "Débit H2 imposé") == "Débit H2 imposé":
                M.mdot_H2_in = self.num("mh2") / 3600.0
            else:
                M.mdot_H2_in = None
                M.P_el_target_W = self.num("ptarget") * 1000.0
            M.eta_HHV = self.num("eta")
            if self.choice("op", "Rendement HHV imposé") == "Tension de cellule":
                M.V_cell = self.num("vcell")          # rendement = V_cell / V_tn
            M.T_out_degC = self.num("tout")
            M.P_out_bar = self.num("pout")
            M.calculate()
            self._model = M          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("pel", fmt(M.P_el_W, "%.3f", 1e-3))
            self.show_result("mh2c", fmt(M.mdot_H2, "%.4f", 3600.0))
            self.show_result("etahhv", fmt(M.eta_HHV_out, "%.3f"))
            self.show_result("mh2o", fmt(M.mdot_H2O, "%.3f", 3600.0))
            self.show_result("qwaste", fmt(M.Q_waste, "%.3f", 1e-3))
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
