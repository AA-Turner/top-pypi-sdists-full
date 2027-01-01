# -*- coding: utf-8 -*-
"""Nœud « Paroi composite » (autonome, sans port fluide).

Frontend de ``HeatTransfer.CompositeWall.Object`` : résistances thermiques en
série (Cengel & Ghajar, *Heat and Mass Transfer*, ch. 3). Il calcule la
déperdition d'une paroi (conduite, enveloppe de chaudière, mur) et les
températures d'interface, et publie ses grandeurs comme SIGNAUX : un
Afficheur multi-signaux les montre sur le schéma, sans tableau ni code.

Couches : « épaisseur_mm | λ ou matériau », séparées par « ; », DE L'AIR
EXTÉRIEUR (côté Te) VERS L'INTÉRIEUR (côté Ti). Exemple :
``1|50 ; 100|Laine de verre ; 5|50`` (tôle, isolant, acier).
Voir les réserves sur les conductivités et lames d'air dans le module backend.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_COMPOSITE_WALL
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt

from HeatTransfer.CompositeWall import Object as CompositeWall, parse_layers


@register_node(OP_NODE_COMPOSITE_WALL)
class CalcNode_CompositeWall(CalcNode):
    icon = "icons/composite_wall.svg"
    op_code = OP_NODE_COMPOSITE_WALL
    op_title = "Paroi composite"
    content_label_objname = "calc_node_composite_wall"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 100, 0, 0)
    INPUTS = []
    OUTPUTS = []
    CHOICES = []
    FIELDS = [
        ("layers", "Couches (épaisseur mm | λ ou matériau ; …), de l'extérieur vers l'intérieur",
         "100|Laine de verre"),
        ("ti", "Température côté intérieur Ti (°C)", 20),
        ("te", "Température de l'air extérieur Te (°C)", -10),
        ("area", "Surface A (m²)", 10),
        ("hi", "Convection côté Ti, hi (W/m².K)", 8),
        ("he", "Convection côté Te, he (W/m².K)", 23),
        ("hours", "Heures de fonctionnement (h/an ; 0 = sans énergie annuelle)", 0),
    ]
    RESULTS = [
        ("loss", "Déperdition (kW)"),
        ("u", "Coefficient U (W/m².K)"),
        ("tskin", "Température de peau, côté air extérieur (°C)"),
        ("tint", "Température de la face côté Ti (°C)"),
        ("energy", "Énergie perdue (MWh/an)"),
    ]
    SIGNAL_LABELS = {
        "heat_loss_kW": "Déperdition",
        "U_W_m2K": "Coefficient U",
        "R_total": "Résistance totale",
        "T_surface_ext_C": "Température de peau",
        "T_surface_int_C": "Température face intérieure",
        "heat_loss_MWh_per_year": "Énergie perdue",
    }

    def evalImplementation(self):
        wall = CompositeWall(he=self.num("he", 23), hi=self.num("hi", 8),
                             Ti=self.num("ti", 20), Te=self.num("te", -10),
                             A=self.num("area", 10))
        layers = parse_layers(self.get_param_text("layers", ""))
        if not layers:
            raise ValueError("Paroi composite : aucune couche (« épaisseur_mm|lambda_ou_materiau »).")
        for epaisseur, lam, materiau in layers:
            wall.add_layer(thickness=epaisseur, conductivity=lam, material=materiau)
        wall.calculate()
        hours = self.num("hours", 0)
        s = wall.summary(hours if hours > 0 else None)
        self._model = wall                       # cible du bus de signaux
        self.show_result("loss", fmt(s["heat_loss_kW"], "%.2f"))
        self.show_result("u", fmt(s["U_W_m2K"], "%.3f"))
        self.show_result("tskin", fmt(s["T_surface_ext_C"], "%.1f"))
        self.show_result("tint", fmt(s["T_surface_int_C"], "%.1f"))
        self.show_result("energy", "-" if s["heat_loss_MWh_per_year"] is None
                         else fmt(s["heat_loss_MWh_per_year"], "%.1f"))
        self.value = None
        self.markDirty(False)
        self.markInvalid(False)
        return None
