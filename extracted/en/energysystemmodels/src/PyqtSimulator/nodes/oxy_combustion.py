# -*- coding: utf-8 -*-
"""Nœud Oxy-combustion — combustion sous oxygène pur avec recyclage de fumées.

Brûler sous O2 pur plutôt que sous air supprime l'azote : les fumées sont
essentiellement du CO2 et de l'eau, donc captables par simple condensation.
Le recyclage de CO2 (ou d'H2O) sert à tempérer une flamme sinon trop chaude.

Le modèle `ThermodynamicCycles.OxyCombustion` était livré et testé sans nœud
correspondant. Référence : Gicquel, ch.15."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_OXY_COMBUSTION
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.OxyCombustion.OxyCombustion import Object as OxyCombustion


@register_node(OP_NODE_OXY_COMBUSTION)
class CalcNode_OxyCombustion(CalcNode):
    icon = "icons/iso_oxycombustion.svg"
    op_code = OP_NODE_OXY_COMBUSTION
    op_title = "Oxy-combustion"
    content_label_objname = "calc_node_oxy_combustion"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 500
    CHOICES = [
        ("fuel", "Combustible (table PCI / formule)", ["methane", "hydrogen", "carbon monoxide"],
         "methane"),
    ]
    WIDTH = 260
    # Valeurs par défaut = cycle Oxy-fuel de reference (Gicquel fig. 15.32),
    # celui du golden test : 35 kg/s de CO2 recycle a 310 °C pour ~1,1 kg/s de
    # methane. Le recyclage n'est PAS un ornement : sans diluant, la flamme
    # depasse 5000 °C et le nœud s'ouvre sur un resultat absurde. Un nœud dont
    # les valeurs par defaut ne calculent rien de physique n'aide personne.
    FIELDS = [
        ("mfuel", "Débit combustible (kg/s)", 1.1),
        ("nfuel", "Débit molaire combustible (mol/s, 0 = débit massique)", 0.0),
        ("formula", "Formule C,H,O (vide = table du combustible)", ""),
        ("lhvmol", "PCI molaire (kJ/mol, 0 = table du combustible)", 0.0),
        ("o2exc", "Excès d'O2 (-)", 0.0),
        ("recco2", "CO2 recyclé (kg/s)", 35.0),
        ("rech2o", "H2O recyclée (kg/s)", 0.0),
        ("tin", "T° oxydant/diluant (°C)", 310.0),
        ("pcomb", "Pression de combustion (bar)", 40.0),
    ]
    RESULTS = [
        ("tflame", "T° de flamme (°C)"),
        ("qcomb", "Puissance libérée (W)"),
        ("mo2", "O2 consommé (kg/s)"),
        ("mflue", "Fumées (kg/s)"),
        ("mco2", "CO2 capturable (kg/s)"),
        ("xco2", "Fraction massique CO2 (-)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "T_flame_degC": "T° de flamme (°C)",
        "Q_comb_W": "Puissance libérée (W)",
        "mdot_O2": "O2 consommé (kg/s)",
        "mdot_flue": "Fumées (kg/s)",
        "mdot_CO2_captured": "CO2 capturable (kg/s)",
        "flue_CO2_mass_frac": "Fraction massique CO2",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        try:
            O = OxyCombustion()
            O.fuel = self.choice("fuel", "methane")
            O.mdot_fuel = self.num("mfuel")
            nf = self.num("nfuel", 0.0)
            O.n_fuel_in = nf if nf > 0 else None
            txt = self.get_param_text("formula", "").strip()
            O.fuel_formula = tuple(float(v) for v in txt.split(",")) if txt else None
            if O.fuel_formula is not None and len(O.fuel_formula) != 3:
                raise ValueError("Formule C,H,O : trois nombres attendus, ex. 1,4,0")
            lhv = self.num("lhvmol", 0.0)
            O.LHV_mol = lhv * 1e3 if lhv > 0 else None
            O.O2_excess = self.num("o2exc")
            O.mdot_recycle_CO2 = self.num("recco2")
            O.mdot_recycle_H2O = self.num("rech2o")
            O.T_inlet_degC = self.num("tin")
            O.P_comb_bar = self.num("pcomb")
            O.calculate()
            self._model = O          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("tflame", fmt(O.T_flame_degC, "%.1f"))
            self.show_result("qcomb", fmt(O.Q_comb_W, "%.0f"))
            self.show_result("mo2", fmt(O.mdot_O2, "%.4f"))
            self.show_result("mflue", fmt(O.mdot_flue, "%.4f"))
            self.show_result("mco2", fmt(O.mdot_CO2_captured, "%.4f"))
            self.show_result("xco2", fmt(O.flue_CO2_mass_frac, "%.4f"))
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
