# -*- coding: utf-8 -*-
"""Nœud « Pouvoir calorifique du gaz naturel » (op 715, autonome, sans port).

Frontend de ``ThermodynamicCycles.Combustion.NG_Heating_Value`` : à partir de
la composition molaire, PCS et PCI (kWh/m³ et MJ/kg, 0 °C et 1,01325 bar),
facteur de compressibilité, densité relative et indice de Wobbe, par la
méthode de sommation. Deux jeux de constantes : ATG 1983 à 0 °C (tableau 2 de
Dewerdt, TI A 1 755, 1984 -- choix par défaut du nœud) ou le jeu historique de
la classe (écart déclaré -0,20 %, références de température mêlées).
Pré-rempli : exemple résolu p. 6 de Dewerdt (PCS publié 46,9157 MJ/m³).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_NG_HEATING_VALUE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.Combustion.NG_Heating_Value import NG_Heating_Value

_REFERENCES = {"ATG 1983, 0 °C (Dewerdt 1984)": "atg_1983_0C",
               "Jeu historique de la classe": None}


def composition(texte):
    """« CH4=0.813, C2H6=0.0475 » -> [(formule, fraction)] ; somme à 1e-3."""
    comp = []
    for morceau in str(texte).replace(";", ",").split(","):
        if not morceau.strip():
            continue
        if "=" not in morceau:
            raise ValueError("composition : écrire « formule=fraction » (« %s »)" % morceau.strip())
        f, x = morceau.split("=", 1)
        comp.append((f.strip(), float(x)))
    total = sum(x for _, x in comp)
    if abs(total - 1.0) > 1e-3:
        raise ValueError("composition : somme des fractions molaires = %.4f, pas 1" % total)
    return comp


@register_node(OP_NODE_NG_HEATING_VALUE)
class CalcNode_NGHeatingValue(CalcNode):
    icon = "icons/iso_gaz_naturel_pcs.svg"
    op_code = OP_NODE_NG_HEATING_VALUE
    op_title = "Pouvoir calorifique du gaz naturel"
    content_label_objname = "calc_node_ng_heating_value"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 500
    WIDTH = 320
    CHOICES = [
        ("reference", "Constantes", list(_REFERENCES), "ATG 1983, 0 °C (Dewerdt 1984)"),
    ]
    FIELDS = [
        ("composition", "Composition molaire (formule=fraction)",
         "CH4=0.8130, C2H6=0.0475, C3H8=0.0487, n-C4H10=0.0242, i-C4H10=0.0241, N2=0.0425"),
    ]
    RESULTS = [
        ("pcs", "PCS (MJ/m³(n))"),
        ("pcs_kwh", "PCS (kWh/m³(n))"),
        ("pci_kwh", "PCI (kWh/m³(n))"),
        ("pcs_kg", "PCS massique (MJ/kg)"),
        ("z", "Facteur de compressibilité Z (-)"),
        ("d", "Densité relative réelle (-)"),
        ("wobbe", "Indice de Wobbe réel (MJ/m³(n))"),
    ]

    def evalImplementation(self):
        self._model = None
        try:
            comp = composition(self.get_param_text("composition", ""))
            ref = _REFERENCES[self.choice("reference", "ATG 1983, 0 °C (Dewerdt 1984)")]
            g = NG_Heating_Value([NG_Heating_Value.GasComponent(f, x) for f, x in comp],
                                 reference=ref)
            self._model = g
            df = g.df

            def val(prop, unit):
                return float(df[(df.Property == prop) & (df.Unit == unit)].Value.iloc[0])

            self.show_result("pcs", fmt(val("HHV real", "MJ/Nm3"), "%.4f"))
            self.show_result("pcs_kwh", fmt(val("HHV vol", "kWh/Nm3"), "%.4f"))
            self.show_result("pci_kwh", fmt(val("LHV vol", "kWh/Nm3"), "%.4f"))
            self.show_result("pcs_kg", fmt(val("HHV mass (PCS)", "MJ/kg"), "%.3f"))
            self.show_result("z", fmt(g.Z(), "%.5f"))
            self.show_result("d", fmt(val("Relative density real", "-"), "%.4f"))
            self.show_result("wobbe", fmt(val("Wobbe real", "MJ/Nm3"), "%.3f"))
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
