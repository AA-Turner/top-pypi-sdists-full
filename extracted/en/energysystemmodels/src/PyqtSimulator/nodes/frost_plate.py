# -*- coding: utf-8 -*-
"""Nœud « Givrage d'une plaque froide » (op 716, autonome, sans port).

Frontend de ``ThermodynamicCycles.Frost.CroissanceDuGivre`` couplé à
``ThermodynamicCycles.Frost.Air`` (flux sensible et latent sur la surface du
givre, plaque plane), exactement comme le scénario du Modelica
``Croissance_Du_Givre`` : à chaque pas, l'air donne Q_sens et Q_lat à la
température de surface du pas précédent, le givre intègre son épaisseur, sa
masse volumique et la masse déposée.

Pré-rempli : essai de Sahin (1994), Fig. 3, plaque à 248 K, air à 286 K,
w = 0,0069 kg/kg, Re = 3 700, 100 min (épaisseur lue sur la figure : 4,3 mm).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_FROST_PLATE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.Frost.CroissanceDuGivre import Object as CroissanceDuGivre, integrer_avec_air
from ThermodynamicCycles.Frost.Air import Object as Air


@register_node(OP_NODE_FROST_PLATE)
class CalcNode_FrostPlate(CalcNode):
    icon = "icons/iso_givrage_plaque.svg"
    op_code = OP_NODE_FROST_PLATE
    op_title = "Givrage d'une plaque froide"
    content_label_objname = "calc_node_frost_plate"
    MODEL_DEPENDENCIES = ["ThermodynamicCycles/Frost/Air.py"]

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 560
    WIDTH = 300
    FIELDS = [
        ("tair", "T° air (°C)", 12.85),
        ("w", "Humidité absolue air (g/kg as)", 6.9),
        ("v", "Vitesse d'air (m/s)", 2.11),
        ("l", "Longueur de plaque (m)", 0.152),
        ("larg", "Largeur de plaque (m)", 0.253),
        ("tp", "T° paroi froide (°C)", -25.15),
        ("duree", "Durée (min)", 100.0),
        ("dt", "Pas de temps (s)", 60.0),
        ("nx", "Nœuds dans le givre (-)", 10),
        ("sursat", "Sursaturation (-)", 0.0),
    ]
    RESULTS = [
        ("delta", "Épaisseur de givre (mm)"),
        ("rho", "Masse volumique du givre (kg/m³)"),
        ("masse", "Givre déposé (g)"),
        ("ts", "T° surface du givre (°C)"),
        ("h", "Coefficient d'échange air (W/m²/K)"),
    ]

    def evalImplementation(self):
        self._model = None
        try:
            dt = self.num("dt", 60.0)
            if dt <= 0 or self.num("duree", 100.0) <= 0:
                raise ValueError("durée et pas de temps doivent être positifs")
            L, largeur = self.num("l", 0.152), self.num("larg", 0.253)
            air = Air()
            air.T_in = self.num("tair", 12.85) + 273.15
            air.w_in = self.num("w", 6.9) / 1e3
            air.V, air.L, air.A_T, air.Ts = self.num("v", 2.11), L, L * largeur, 273.15
            givre = CroissanceDuGivre()
            givre.Nx = int(self.num("nx", 10))
            givre.S_input = self.num("sursat", 0.0)
            givre.Tp = self.num("tp", -25.15) + 273.15
            givre.A_T, givre.t = L * largeur, dt
            integrer_avec_air(air, givre, self.num("duree", 100.0) * 60.0)
            self._model = givre
            self.show_result("delta", fmt(givre.delta_f, "%.3f", 1e3))
            self.show_result("rho", fmt(givre.rho_f, "%.1f"))
            self.show_result("masse", fmt(givre.Frost, "%.3f", 1e3))
            self.show_result("ts", fmt(givre.Ts - 273.15, "%.2f"))
            self.show_result("h", fmt(air.h_a, "%.2f"))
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
