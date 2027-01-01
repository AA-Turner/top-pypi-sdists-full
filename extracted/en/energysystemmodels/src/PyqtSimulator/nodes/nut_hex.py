# -*- coding: utf-8 -*-
"""Nœud Échangeur ε-NUT (NUT_HEX) : UA imposé -> températures de sortie.

Entrée 1 = flux chaud, Entrée 2 = flux froid.
Sortie 1 = flux chaud refroidi, Sortie 2 = flux froid réchauffé."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_NUT_HEX
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.HEX import TwoStreamEffectivenessNTUHEX
from ThermodynamicCycles.Connect import Fluid_connect


#: Libelles de l'IHM -> arrangements du coeur (Shah & Sekulic 2003, Table 3.3,
#: p.128). Les deux premiers libelles sont ceux des scenes deja enregistrees :
#: ne pas les renommer. Courants croises et calandre 1-2 : 2026-11-09.
ARRANGEMENT_LABELS = {
    "Contre-courant": "counterflow",
    "Co-courant": "parallelflow",
    "Croisé, deux fluides non brassés": "crossflow_both_unmixed",
    "Croisé, Cmin brassé": "crossflow_cmin_mixed",
    "Croisé, Cmax brassé": "crossflow_cmax_mixed",
    "Croisé, deux fluides brassés": "crossflow_both_mixed",
    "Calandre 1-2 (TEMA E)": "shell_and_tube_1_2",
}

#: Modele de proprietes du coeur (10/11/2026). Le cp constant pris a l'entree
#: reste le defaut : les scenes enregistrees gardent leurs valeurs. Le modele
#: par segments (Shah & Sekulic 2003, p.101) n'existe qu'en contre-courant :
#: tout autre arrangement est REFUSE par le coeur, le noeud passe en erreur.
PROPERTY_MODEL_LABELS = {
    "cp constant (pris à l'entrée)": "constant_cp",
    "Locales, par segments (contre-courant)": "segmented",
}


#: Origine de UA (2026-12-02, item 23 a). « Imposé » reste le défaut : les
#: scènes enregistrées gardent leurs valeurs. « Double tube » : UA calculé
#: depuis la géométrie (VDI Heat Atlas 2010, G1/G2/C2), itéré sur les
#: températures moyennes des deux courants ; le champ UA est alors ignoré.
UA_SOURCE_LABELS = {
    "Imposé (champ UA)": None,
    "Double tube (géométrie, VDI)": "double_pipe",
    "Plaques à chevrons (géométrie, VDI N6)": "plates",
}
COTE1_LABELS = {"Tube intérieur": "tube", "Espace annulaire": "annulus"}


@register_node(OP_NODE_NUT_HEX)
class CalcNode_NUT_HEX(CalcNode):
    icon = "icons/iso_echangeur_nut.svg"
    op_code = OP_NODE_NUT_HEX
    op_title = "Échangeur ε-NUT"
    content_label_objname = "calc_node_nut_hex"
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 960
    FIELDS = [
        ("ua", "Conductance UA (W/K)", 1000.0),
        ("pdrop", "Perte de charge côté 1 (bar)", 0.0),
        ("pdrop2", "Perte de charge côté 2 (bar)", 0.0),
        # Story 80-13/80-17. R_f DEJA RAPPORTEE A LA SURFACE (K/W) : la
        # litterature publie une resistance surfacique en m2.K/W, la diviser
        # par la surface avant de la saisir ici.
        ("rf_hot", "Encrassement chaud R_f (K/W)", 0.0),
        ("rf_cold", "Encrassement froid R_f (K/W)", 0.0),
        # Double tube (utilisés seulement si « Origine de UA » = double tube)
        ("dt_di", "Double tube : Ø intérieur du tube (mm)", 16.0),
        ("dt_do", "Double tube : Ø extérieur du tube (mm)", 20.0),
        ("dt_D", "Double tube : Ø intérieur de la calandre (mm)", 32.0),
        ("dt_L", "Double tube : longueur (m)", 6.0),
        ("dt_lambda", "Double tube : conductivité de paroi (W/m.K, 0 = négligée)", 15.0),
        # Plaques à chevrons (utilisés seulement si « Origine de UA » = plaques)
        ("pl_amp", "Plaques : amplitude du chevron â (mm)", 2.0),
        ("pl_wave", "Plaques : longueur d'onde Λ (mm)", 12.6),
        ("pl_phi", "Plaques : angle du chevron φ (°)", 45.0),
        ("pl_w", "Plaques : largeur (m)", 0.3),
        ("pl_l", "Plaques : longueur (m)", 0.8),
        ("pl_n", "Plaques : nombre de plaques thermiques (-)", 30),
        ("pl_s", "Plaques : épaisseur de paroi (mm)", 0.6),
        ("pl_lambda", "Plaques : conductivité de paroi (W/m.K, 0 = négligée)", 15.0),
    ]
    CHOICES = [
        # Story 80-17. Le contre-courant reste le defaut : c'est ce que le
        # coeur calculait deja. Shah & Sekulic 2003, Table 3.3, p.128.
        ("arrangement", "Arrangement (Table 3.3)",
         list(ARRANGEMENT_LABELS), "Contre-courant"),
        ("property_model", "Propriétés des fluides",
         list(PROPERTY_MODEL_LABELS), "cp constant (pris à l'entrée)"),
        ("ua_source", "Origine de UA", list(UA_SOURCE_LABELS), "Imposé (champ UA)"),
        ("dt_side1", "Double tube : le fluide 1 passe dans", list(COTE1_LABELS), "Tube intérieur"),
        ("dt_dp", "Géométrie : pertes de charge calculées", ["Non", "Oui"], "Non"),
    ]
    RESULTS = [
        ("q", "Puissance (kW)"),
        ("eff", "Efficacité ε (-)"),
        ("eff_h", "Efficacité sur les enthalpies (-)"),
        ("nut", "NUT (-)"),
        ("ua_eff", "UA encrassé (W/K)"),
        ("ua_used", "UA retenu (W/K)"),
        ("dp1", "Perte de charge côté 1 (bar)"),
        ("dp2", "Perte de charge côté 2 (bar)"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        b = make_fluid_port(input2)
        M = TwoStreamEffectivenessNTUHEX()
        Fluid_connect(M.Inlet1, a)
        Fluid_connect(M.Inlet2, b)
        M.UA = self.num("ua")
        M.P_drop = self.num("pdrop") * 1e5
        M.P_drop_2 = self.num("pdrop2", 0.0) * 1e5
        M.R_f_hot = self.num("rf_hot")
        M.R_f_cold = self.num("rf_cold")
        choix = self.choice("arrangement", "Contre-courant")
        if choix not in ARRANGEMENT_LABELS:
            raise ValueError("NUT : arrangement %r inconnu" % (choix,))
        M.arrangement = ARRANGEMENT_LABELS[choix]
        proprietes = self.choice("property_model", "cp constant (pris à l'entrée)")
        if proprietes not in PROPERTY_MODEL_LABELS:
            raise ValueError("NUT : modèle de propriétés %r inconnu" % (proprietes,))
        M.property_model = PROPERTY_MODEL_LABELS[proprietes]
        source = self.choice("ua_source", "Imposé (champ UA)")
        if source not in UA_SOURCE_LABELS:
            raise ValueError("NUT : origine de UA %r inconnue" % (source,))
        if UA_SOURCE_LABELS[source] == "double_pipe":
            from HeatTransfer.DoublePipe import DoublePipe
            lam = self.num("dt_lambda")
            M.geometry = DoublePipe(d_i=self.num("dt_di") * 1e-3, d_o=self.num("dt_do") * 1e-3,
                                    D=self.num("dt_D") * 1e-3, L=self.num("dt_L"),
                                    lambda_wall=lam if lam > 0 else None)
            cote = self.choice("dt_side1", "Tube intérieur")
            if cote not in COTE1_LABELS:
                raise ValueError("NUT : côté du fluide 1 %r inconnu" % (cote,))
            M.geometry_side1 = COTE1_LABELS[cote]
            M.geometry_pressure_drop = self.choice("dt_dp", "Non") == "Oui"
        elif UA_SOURCE_LABELS[source] == "plates":
            from HeatTransfer.PlateVDI import PlateGeometry
            lam = self.num("pl_lambda")
            M.geometry = PlateGeometry(self.num("pl_amp") * 1e-3, self.num("pl_wave") * 1e-3,
                                       self.num("pl_phi"), self.num("pl_w"), self.num("pl_l"),
                                       max(1, int(round(self.num("pl_n", 30)))),
                                       wall_thickness=self.num("pl_s") * 1e-3,
                                       lambda_wall=lam if lam > 0 else None)
            M.geometry_pressure_drop = self.choice("dt_dp", "Non") == "Oui"
        M.calculate()
        # La pression de sortie du côté 2 est celle du MODÈLE (entrée moins
        # `pdrop2`). Avant le 10/11/2026 le nœud la réécrivait à la pression
        # d'entrée : aucune perte de charge n'était possible de ce côté.
        # Le modele est CONSERVE sur le noeud : l'etude de pincement releve les
        # flux thermiques de la scene en lisant `_model` de chaque noeud
        # (`PinchAnalysis.stream_inventory`). Un modele jete apres calcul est
        # un flux invisible pour l'integration energetique.
        self._model = M

        self.show_result("q", fmt(M.Qth, "%.3f", 1e-3))
        self.show_result("eff", fmt(M.Eff, "%.3f"))
        # Q/Q_max sur les enthalpies ; None (non affichee) si non mesurable.
        self.show_result("eff_h", fmt(M.Eff_enthalpy, "%.3f"))
        self.show_result("nut", fmt(M.NUT, "%.3f"))
        self.show_result("ua_eff", fmt(M.UA_eff, "%.1f"))
        self.show_result("ua_used", fmt(M.UA, "%.1f"))
        self.show_result("dp1", fmt(M.P_drop, "%.4f", 1e-5))
        self.show_result("dp2", fmt(M.P_drop_2, "%.4f", 1e-5))
        self.value = [fluid_out(M.Outlet1), fluid_out(M.Outlet2)]
        return self.value


