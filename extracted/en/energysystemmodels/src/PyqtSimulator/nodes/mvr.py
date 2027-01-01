# -*- coding: utf-8 -*-
"""Nœud MVR — recompression mécanique de vapeur (Mechanical Vapor Recompression).

Nœud **à ports fluides**, comme le Compresseur : la vapeur à recomprimer entre
par `Inlet` (n'importe quel amont : évaporateur, séparateur, sortie d'un autre
nœud) et la vapeur recomprimée sort par `Outlet`, prête à être condensée dans un
condenseur de la scène. Le modèle est le composite `ThermodynamicCycles.MVR` :
il assemble le Compresseur et le Condenseur de la bibliothèque.

Sans amont branché, le nœud retombe sur les champs (débit, pression
d'aspiration) : c'est le mode autonome, utile pour une étude de sensibilité.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_MVR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt, make_fluid_port, fluid_out
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.MVR.MVR import Object as MVR


@register_node(OP_NODE_MVR)
class CalcNode_MVR(CalcNode):
    icon = "icons/iso_mvr.svg"
    op_code = OP_NODE_MVR
    op_title = "MVR (recompression vapeur)"
    content_label_objname = "calc_node_mvr"

    # Ports fluides, comme le Compresseur : vapeur entre par `Inlet`, ressort par `Outlet`.
    SOCKET_POS_INPUTS = [("center", 50, 0, 30)]
    SOCKET_POS_OUTPUTS = [("center", 50, 0, -30)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2]
    OUTPUTS = [1]             # la socket de SIGNAL est ajoutee generiquement par la base
    HEIGHT = 340
    WIDTH = 240
    CHOICES = [
        ("rendement", "Rendement", ["Isentropique", "Polytropique"], "Isentropique"),
    ]
    FIELDS = [
        ("mdot", "Débit vapeur (kg/s, si aucun amont)", 1.0),
        ("pevap", "Pression aspiration (bar, si aucun amont)", 1.0),
        ("dtlift", "Élévation T° sat. visée (°C)", 5.5),
        ("etais", "Rendement isentropique (-)", 0.75),
        ("etap", "Rendement polytropique (-)", 0.80),
        ("nst", "Étages polytropiques (-)", 100),
        ("subcool", "Sous-refroidissement condenseur (K)", 0.0),
    ]
    FIELD_VISIBILITY = {
        "etap": ("rendement", "Polytropique"),
        "nst": ("rendement", "Polytropique"),
    }
    RESULTS = [
        ("pdis", "Pression refoulement (bar)"),
        ("tsuc", "T° aspiration (°C)"),
        ("dhcomp", "Enthalpie compression (kJ/kg)"),
        ("lvdis", "Latente récupérée (kJ/kg)"),
        ("wcomp", "Puissance compresseur (kW)"),
        ("qcond", "Chaleur au condenseur (kW)"),
        ("tcond", "T° condensation (°C)"),
        ("surc", "Surchauffe au refoulement (K)"),
        ("ratio", "h23/h45 (%)"),
        ("wspec", "Conso spécifique (kWhe/t)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux.
    SIGNAL_LABELS = {
        "P_discharge_bar": "Pression refoulement (bar)",
        "T_suction_degC": "T° aspiration (°C)",
        "dh_comp_kJ_kg": "Enthalpie compression (kJ/kg)",
        "Lv_discharge_kJ_kg": "Latente récupérée (kJ/kg)",
        "W_comp_kW": "Puissance compresseur (kW)",
        "Q_cond_kW": "Chaleur au condenseur (kW)",
        "T_condensation_degC": "T° condensation (°C)",
        "Overheat_discharge_K": "Surchauffe au refoulement (K)",
        "ratio_h23_h45": "h23/h45 (-)",
        "W_specific_kWh_per_t": "Conso spécifique (kWhe/t)",
    }

    def evalOperation(self, input1, _input2=None):
        M = MVR()
        M.dT_lift_degC = self.num("dtlift")
        M.eta_is = self.num("etais")
        M.subcooling = self.num("subcool")
        if self.choice("rendement", "Isentropique") == "Polytropique":
            M.eta_poly = self.num("etap")
            M.COMP.n_stages_poly = int(round(self.num("nst", 100)))
        # Amont branche : l'etat d'aspiration vient du port (l'amont fixe P et h).
        # Sinon : champs du noeud (mode autonome).
        if input1 is not None:
            port = make_fluid_port(input1)
            M.Inlet.fluid = port.fluid
            M.Inlet.P = port.P
            M.Inlet.h = port.h
            M.Inlet.F = port.F
        else:
            M.mdot_vapor = self.num("mdot")
            M.P_evap_bar = self.num("pevap")
        M.calculate()
        self.show_result("pdis", fmt(M.P_discharge_bar, "%.4f"))
        self.show_result("tsuc", fmt(M.T_suction_degC, "%.2f"))
        self.show_result("dhcomp", fmt(M.dh_comp_kJ_kg, "%.2f"))
        self.show_result("lvdis", fmt(M.Lv_discharge_kJ_kg, "%.1f"))
        self.show_result("wcomp", fmt(M.W_comp_kW, "%.2f"))
        self.show_result("qcond", fmt(M.Q_cond_kW, "%.1f"))
        self.show_result("tcond", fmt(M.T_condensation_degC, "%.2f"))
        self.show_result("surc", fmt(M.Overheat_discharge_K, "%.2f"))
        self.show_result("ratio", fmt(M.ratio_h23_h45, "%.2f", 100.0))
        self.show_result("wspec", fmt(M.W_specific_kWh_per_t, "%.2f"))
        self.df = M.df           # expose le DataFrame du modele
        self._model = M          # bus de signaux (afficheur multi-signaux)
        self.value = fluid_out(M.Outlet)
        return self.value

    def evalImplementation(self):
        # Mode autonome (aucun amont) : chemin direct, le modele se suffit de ses champs.
        self._model = None       # pas de modele perime publie si le calcul echoue
        try:
            if not self.inputs or all(not s.hasAnyEdge() for s in self.inputs):
                self.evalOperation(None)
                self.markDirty(False)
                self.markInvalid(False)
                self.grNode.setToolTip("")
                return self.value
            return super().evalImplementation()
        except Exception as e:
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            dumpException(e)
            return None

