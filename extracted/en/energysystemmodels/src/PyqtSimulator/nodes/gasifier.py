# -*- coding: utf-8 -*-
"""Nœud Gazéifieur — gazéification de biomasse en lit fixe (downdraft).

À partir de la composition atomique de la biomasse (CxHyOz), de son humidité et
du rapport d'équivalence, calcule la composition du syngas (H2, CO, CH4, CO2),
son pouvoir calorifique et le rendement gaz froid.

Le modèle `ThermodynamicCycles.Gasifier` existait et était couvert par ses
golden tests, mais aucun nœud ne l'exposait : il n'était atteignable qu'en
écrivant du code. Référence : Gicquel, ch.16."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_GASIFIER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.Gasifier.Gasifier import Object as Gasifier


@register_node(OP_NODE_GASIFIER)
class CalcNode_Gasifier(CalcNode):
    icon = "icons/iso_gazeifieur.svg"
    op_code = OP_NODE_GASIFIER
    op_title = "Gazéifieur biomasse"
    content_label_objname = "calc_node_gasifier"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 500
    WIDTH = 260
    FIELDS = [
        ("catoms", "Atomes C (par motif)", 6.0),
        ("hatoms", "Atomes H (par motif)", 10.0),
        ("oatoms", "Atomes O (par motif)", 5.0),
        ("natoms", "Atomes N (par motif)", 0.0),
        ("nc", "Flux de carbone (mol/s, 0 = déduit de la biomasse)", 0.0),
        ("patm", "Pression (atm)", 1.0),
        ("mdry", "Biomasse sèche (kg/s)", 1.0),
        ("moisture", "Humidité massique (-)", 0.5),
        ("moistreac", "Part d'humidité réactive (-)", 0.5),
        ("er", "Rapport d'équivalence ER (-)", 0.33),
        ("xch4", "Rendement CH4 (mol/mol C)", 0.09),
        ("tgasif", "T° de gazéification (°C)", 900.0),
    ]
    RESULTS = [
        ("lhvsyn", "PCI syngas brut (MJ/kg)"),
        ("lhvdry", "PCI syngas sec (MJ/Nm³)"),
        ("cge", "Rendement gaz froid (-)"),
        ("nh2", "H2 (mol/s)"),
        ("nco", "CO (mol/s)"),
        ("nch4", "CH4 (mol/s)"),
        ("voldry", "Débit syngas sec (Nm³/s)"),
        ("lhvbio", "PCI biomasse (MJ/kg)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "LHV_syngas_raw_MJkg": "PCI syngas brut (MJ/kg)",
        "LHV_syngas_dry_MJNm3": "PCI syngas sec (MJ/Nm³)",
        "cold_gas_efficiency": "Rendement gaz froid",
        "n_H2": "H2 (mol/s)",
        "n_CO": "CO (mol/s)",
        "n_CH4": "CH4 (mol/s)",
        "syngas_flow_dry_Nm3s": "Débit syngas sec (Nm³/s)",
        "LHV_biomass_MJkg": "PCI biomasse (MJ/kg)",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        try:
            G = Gasifier()
            G.C_atoms = self.num("catoms")
            G.H_atoms = self.num("hatoms")
            G.O_atoms = self.num("oatoms")
            G.N_atoms = self.num("natoms")
            nc = self.num("nc", 0.0)
            G.n_C_in = nc if nc > 0 else None          # prioritaire si saisi
            G.P_atm = self.num("patm")
            G.mdot_biomass_dry = self.num("mdry")
            G.moisture = self.num("moisture")
            G.moisture_reactive_frac = self.num("moistreac")
            G.equivalence_ratio = self.num("er")
            G.x_CH4_per_C = self.num("xch4")
            G.T_gasif_degC = self.num("tgasif")
            G.calculate()
            self._model = G          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("lhvsyn", fmt(G.LHV_syngas_raw_MJkg, "%.3f"))
            self.show_result("lhvdry", fmt(G.LHV_syngas_dry_MJNm3, "%.3f"))
            self.show_result("cge", fmt(G.cold_gas_efficiency, "%.3f"))
            self.show_result("nh2", fmt(G.n_H2, "%.4f"))
            self.show_result("nco", fmt(G.n_CO, "%.4f"))
            self.show_result("nch4", fmt(G.n_CH4, "%.4f"))
            self.show_result("voldry", fmt(G.syngas_flow_dry_Nm3s, "%.4f"))
            self.show_result("lhvbio", fmt(G.LHV_biomass_MJkg, "%.3f"))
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
