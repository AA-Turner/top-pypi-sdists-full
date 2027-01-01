# -*- coding: utf-8 -*-
"""Nœud Échangeur à calandre (Kern) : la GÉOMÉTRIE donne UA, Q et les deux ΔP.

Entrée 1 = tubes, Entrée 2 = calandre.
Sortie 1 = tubes, Sortie 2 = calandre.

Contrairement aux nœuds NUT, DTLM et discrétisé, le ``UA`` n'est **pas** une
entrée : il sort de la géométrie de l'appareil, comme les deux pertes de
charge. C'est le seul nœud du catalogue HEX qui dimensionne.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SHELLTUBE_HEX
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.HEX import EchangeurCalandreDesignHEX
from ThermodynamicCycles.Connect import Fluid_connect

#: Libellés d'IHM -> clés de ``MATERIAUX`` du modèle. Le modèle REFUSE une clé
#: inconnue : le nœud ne doit donc proposer que celles qui existent.
MATERIAUX = {
    "Acier inoxydable 316L": "acier inoxydable 316L",
    "Acier carbone": "acier carbone",
    "Cuivre": "cuivre",
}


@register_node(OP_NODE_SHELLTUBE_HEX)
class CalcNode_ShellTube_HEX(CalcNode):
    icon = "icons/iso_echangeur_calandre.svg"
    op_code = OP_NODE_SHELLTUBE_HEX
    op_title = "Échangeur à calandre (Kern)"
    content_label_objname = "calc_node_shell_tube_hex"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 620
    FIELDS = [
        # --- calandre ---
        ("d_shell", "Calandre D ext (mm)", 219.1),
        ("e_shell", "Epaisseur calandre (mm)", 6.0),
        ("nb_chicanes", "Nombre de chicanes (-)", 6),
        ("coupe", "Coupe de chicane (-)", 0.25),
        ("l_bc", "Pas des chicanes (mm, 0 = deduit)", 0.0),
        # --- faisceau ---
        ("nb_tubes", "Nombre de tubes (-)", 40),
        ("d_ext", "Tube D ext (mm)", 12.0),
        ("e_tube", "Epaisseur tube (mm)", 0.8),
        ("l_tube", "Longueur droite (m)", 0.8),
        ("pas", "Pas triangulaire (mm, 0 = 1.25 d)", 0.0),
        # --- intensification des tubes rainures ---
        ("e_h", "Intensification thermique E_h (-)", 1.7),
        ("e_f", "Intensification friction E_f (-)", 2.6),
        # --- encrassement : 0 par defaut, JAMAIS devine ---
        ("rf", "Encrassement R_f (m2.K/W)", 0.0),
    ]
    CHOICES = [
        ("passes", "Passes cote tubes", ["2", "4", "6", "1"], "2"),
        ("materiau", "Materiau du tube",
         list(MATERIAUX), "Acier inoxydable 316L"),
    ]
    RESULTS = [
        ("q", "Puissance (kW)"),
        ("a", "Surface (m2)"),
        ("u", "U global (W/m2K)"),
        ("ht", "h tubes (W/m2K)"),
        ("hc", "h calandre (W/m2K)"),
        ("t1o", "T sortie tubes (C)"),
        ("t2o", "T sortie calandre (C)"),
        ("dp1", "dP tubes (kPa)"),
        ("dp2", "dP calandre (kPa)"),
        ("chaud", "Cote chaud"),
    ]

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        b = make_fluid_port(input2)

        passe = self.choice("passes", "2")
        materiaux = self.choice("materiau", "Acier inoxydable 316L")
        if materiaux not in MATERIAUX:
            raise ValueError("calandre : materiau %r inconnu" % (materiaux,))

        model = EchangeurCalandreDesignHEX(
            shell_d_ext=self.num("d_shell", 219.1) * 1e-3,
            shell_epaisseur=self.num("e_shell", 6.0) * 1e-3,
            nb_chicanes=max(1, int(round(self.num("nb_chicanes", 6)))),
            coupe_chicane=self.num("coupe", 0.25),
            nb_tubes=int(round(self.num("nb_tubes", 40))),
            d_ext=self.num("d_ext", 12.0) * 1e-3,
            epaisseur_tube=self.num("e_tube", 0.8) * 1e-3,
            L_tube=self.num("l_tube", 0.8),
            passes=int(passe),
            materiau=MATERIAUX[materiaux],
            E_h=self.num("e_h", 1.7),
            E_f=self.num("e_f", 2.6),
            fouling_resistance=self.num("rf", 0.0),
        )
        # 0 = valeur deduite par le modele (1,25 d pour le pas, 0,4-0,8 D_int
        # pour le pas des chicanes). Un 0 transmis tel quel ferait lever.
        pas_mm = self.num("pas", 0.0)
        model.pas_tubes = pas_mm * 1e-3 if pas_mm > 0 else None
        l_bc_mm = self.num("l_bc", 0.0)
        model.L_bc = l_bc_mm * 1e-3 if l_bc_mm > 0 else None

        # Les deux entrées sont des courants complets (fluide, P, h, F) : le
        # modele les recoit par Fluid_connect, comme tous les modeles HEX.
        Fluid_connect(model.Tube_Inlet, a)
        Fluid_connect(model.Shell_Inlet, b)
        model.calculate()
        # Publie le modele pour le releve de flux de l'etude de pincement.
        self._model = model

        self.show_result("q", fmt(model.Qth, "%.3f", 1e-3))
        self.show_result("a", fmt(model.A_echange, "%.3f"))
        self.show_result("u", fmt(model.U_global, "%.0f"))
        self.show_result("ht", fmt(model.h_tubes_intensifie, "%.0f"))
        self.show_result("hc", fmt(model.h_calendre, "%.0f"))
        self.show_result("t1o", fmt(model.T_tube_out_K, "%.2f", 1.0))
        self.show_result("t2o", fmt(model.T_shell_out_K, "%.2f", 1.0))
        self.show_result("dp1", fmt(model.dP_tubes, "%.2f", 1e-3))
        self.show_result("dp2", fmt(model.dP_calendre, "%.2f", 1e-3))
        self.show_result("chaud", {"tubes": "tubes", "calandre": "calandre"}.get(
            model.fluide_chaud, "non mesure"))

        self.value = [fluid_out(model.Tube_Outlet), fluid_out(model.Shell_Outlet)]
        return self.value
