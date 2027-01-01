# -*- coding: utf-8 -*-
"""Nœud MSF — dessalement flash multi-étagé (Multi-Stage Flash).

Bloc autonome : à partir du distillat visé, du nombre d'étages et des niveaux de
température, calcule la saumure recirculée, la vapeur vive, le GOR et la
consommation spécifique (ESC). Complète les nœuds Osmose inverse et Évaporateur
multi-effet."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_MSF
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.MSF.MSF import Object as MSF


@register_node(OP_NODE_MSF)
class CalcNode_MSF(CalcNode):
    icon = "icons/iso_msf.svg"
    op_code = OP_NODE_MSF
    op_title = "Dessalement MSF"
    content_label_objname = "calc_node_msf"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 480
    WIDTH = 250
    # Loi du GOR : 'par_etage' (historique, défaut des scènes enregistrées) ou
    # 'pertes_1998' (El-Dessouky 1998, éq. 16 ; exige les deux derniers champs).
    CHOICES = [("gormodel", "Loi du GOR", ["par_etage", "pertes_1998"], "par_etage")]
    FIELDS = [
        ("mdist", "Distillat visé (kg/s)", 1.0),
        ("nstages", "Nombre d'étages", 3),
        ("ttop", "T° tête de saumure (°C)", 90.0),
        ("tbot", "T° basse (°C)", 40.0),
        ("cp", "Chaleur massique saumure (kJ/kg·K)", 4.0),
        ("eff", "Efficacité par étage (-)", 0.617),
        ("pflash", "Pression flash réf. (bar)", 0.7),
        ("lveff", "Latente vapeur vive eff. (kJ/kg)", 2000.0),
        ("dtloss", "Pertes par étage (K, loi pertes_1998)", ""),
        ("ttd", "Pincement au condenseur (K, loi pertes_1998)", ""),
    ]
    RESULTS = [
        ("msteam", "Vapeur vive (kg/s)"),
        ("brecycle", "Saumure recirculée (kg/s)"),
        ("gor", "GOR (-)"),
        ("osc", "OSC (kg/kg)"),
        ("esc", "ESC (kWh/t)"),
        ("flashstage", "Distillat par étage (kg/s)"),
    ]

    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "mdot_steam": "Vapeur vive (kg/s)",
        "mdot_brine_recycle": "Saumure recirculée (kg/s)",
        "GOR": "GOR (-)",
        "OSC": "OSC (kg/kg)",
        "ESC_kWh_per_t": "ESC (kWh/t)",
        "flash_per_stage": "Distillat par étage (kg/s)",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        try:
            M = MSF()
            M.mdot_distillate = self.num("mdist")
            M.n_stages = int(round(self.num("nstages")))
            M.T_top_degC = self.num("ttop")
            M.T_bottom_degC = self.num("tbot")
            M.cp_brine_kJ_kgK = self.num("cp")
            M.stage_effectiveness = self.num("eff")
            M.P_flash_bar = self.num("pflash")
            M.Lv_eff_kJ_kg = self.num("lveff")
            M.GOR_model = self.choice("gormodel")
            if M.GOR_model == "pertes_1998":
                M.dT_loss_K = self.num("dtloss", None)   # vide : refus nommé du modèle
                M.TTD_cond_K = self.num("ttd", None)
            M.calculate()
            self._model = M          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("msteam", fmt(M.mdot_steam, "%.4f"))
            self.show_result("brecycle", fmt(M.mdot_brine_recycle, "%.3f"))
            self.show_result("gor", fmt(M.GOR, "%.3f"))
            self.show_result("osc", fmt(M.OSC, "%.3f"))
            self.show_result("esc", fmt(M.ESC_kWh_per_t, "%.1f"))
            self.show_result("flashstage", fmt(M.flash_per_stage, "%.4f"))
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
