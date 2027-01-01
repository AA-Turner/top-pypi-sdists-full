# -*- coding: utf-8 -*-
"""Nœud Évaporateur multi-effet (MultiEffectEvaporator).

Bloc autonome : concentration d'un produit (bilan matière eau/soluté) sur N
effets en série. Affiche les débits (concentrat, vapeur, vapeur vive),
l'économie et la consommation spécifique (ESC)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_MULTI_EFFECT_EVAPORATOR
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from PyqtSimulator.calc_node_base import lire_liste
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles.MultiEffectEvaporator.MultiEffectEvaporator import Object as MultiEffectEvaporator


#: Élévation ébullioscopique (Gicquel, Energy Systems, ch. 17, éq. 17.1-17.2) :
#: aucune (défaut, inchangé), forme linéaire empirique, ou loi de Raoult.
BPE = {"Aucune": None, "Linéaire (éq. 17.2, K)": "lineaire",
       "Loi de Raoult (M, i)": "raoult"}

#: Bilan thermique : économie = N x simple effet (défaut, inchangé), ou éq. 17.3 à
#: 17.5 écrites pour chaque effet (Gicquel 2021, fig. 17.4 p. 473 : OSC 0,48).
BILAN = {"Économie × nombre d'effets (historique)": "economy_times_n",
         "Effet par effet (éq. 17.3 à 17.5)": "effect_by_effect"}
BILAN_DEFAUT = "Économie × nombre d'effets (historique)"


@register_node(OP_NODE_MULTI_EFFECT_EVAPORATOR)
class CalcNode_MultiEffectEvaporator(CalcNode):
    icon = "icons/iso_evaporateur_multi_effet.svg"
    op_code = OP_NODE_MULTI_EFFECT_EVAPORATOR
    op_title = "Évaporateur multi-effet"
    content_label_objname = "calc_node_multi_effect_evaporator"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 540
    CHOICES = [
        ("bpe", "Élévation ébullioscopique", list(BPE), "Aucune"),
        ("bilan", "Bilan thermique", list(BILAN), BILAN_DEFAUT),
    ]
    WIDTH = 250
    FIELDS = [
        ("mfeed", "Débit alimentation (kg/s)", 1.0),
        ("xin", "Fraction soluté entrée (0-1)", 0.10),
        ("xout", "Fraction soluté concentrat (0-1)", 0.50),
        ("neff", "Nombre d'effets", 1),
        ("psteam", "Pression vapeur vive (bar)", 1.08),
        ("pevap", "Pression évaporation (bar)", 1.0),
        ("cp", "Chaleur massique produit (kJ/kg·K)", 3.8),
        ("tfeed", "T° alimentation (°C)", 23.2),
        ("lveff", "Chaleur latente effective ESC (kJ/kg)", 1990.0),
        ("kebull", "K ébullioscopique linéaire (éq. 17.2)", 1.0),
        ("msolute", "Masse molaire soluté (g/mol), Raoult", 58.44),
        ("ivant", "Coeff. de van't Hoff i (-), Raoult", 2.0),
        # Les trois champs suivants ne servent qu'au bilan « Effet par effet ».
        ("peff", "Pressions des effets (bar), ex. 0.71, 0.471, 0.246", ""),
        ("pertes", "Pertes par effet (%), effet par effet", 0.0),
        ("ssref", "Sous-refroid. condensats (K), effet par effet", 0.0),
    ]
    RESULTS = [
        ("mconc", "Débit concentrat (kg/s)"),
        ("mvap", "Eau évaporée (kg/s)"),
        ("msteam", "Vapeur vive (kg/s)"),
        ("eco", "Économie (kg/kg)"),
        ("osc", "OSC (kg/kg)"),
        ("esc", "ESC (kWh/t)"),
        ("qsingle", "Chaleur 1 effet (kW)"),
        ("tboil", "T° ébullition (°C)"),
        ("dteb", "Élévation ébullioscopique (K)"),
        ("veff", "Évaporé par effet (kg/s)"),
        ("residu", "Résidu des bilans (-)"),
    ]

    def evalImplementation(self):
        try:
            M = MultiEffectEvaporator()
            M.mdot_feed = self.num("mfeed")
            M.x_in = self.num("xin")
            M.x_out = self.num("xout")
            M.n_effects = int(round(self.num("neff")))
            M.P_steam_bar = self.num("psteam")
            M.P_evap_bar = self.num("pevap")
            M.feed_cp_kJ_kgK = self.num("cp")
            M.T_feed_in_degC = self.num("tfeed")
            M.Lv_eff_kJ_kg = self.num("lveff")
            bpe = BPE[self.choice("bpe", "Aucune")]
            if bpe == "lineaire":
                M.K_ebull = self.num("kebull")
            elif bpe == "raoult":
                M.M_solute_kg_mol = self.num("msolute") * 1e-3
                M.i_vant_hoff = self.num("ivant")
            M.balance_model = BILAN[self.choice("bilan", BILAN_DEFAUT)]
            if M.balance_model == "effect_by_effect":
                pressions = lire_liste(self.get_param_text("peff", ""),
                                       self._libelle_champ("peff"))
                # Un seul effet sans liste : la pression d'évaporation du champ habituel.
                M.effect_pressures_bar = pressions or None
                M.heat_loss_fraction = self.num("pertes") / 100.0
                M.condensate_subcooling_K = self.num("ssref")
            M.calculate()
            # Publie le modele pour le releve de flux du noeud << Etude de pincement >>
            self._model = M
            self.show_result("mconc", fmt(M.mdot_concentrate, "%.4f"))
            self.show_result("mvap", fmt(M.mdot_vapor, "%.4f"))
            self.show_result("msteam", fmt(M.mdot_steam, "%.4f"))
            self.show_result("eco", fmt(M.economy, "%.3f"))
            self.show_result("osc", fmt(M.OSC, "%.3f"))
            self.show_result("esc", fmt(M.ESC_kWh_per_t, "%.1f"))
            self.show_result("qsingle", fmt(M.Q_single_kW, "%.2f"))
            self.show_result("tboil", fmt(M.T_boil_degC, "%.2f"))
            self.show_result("dteb", fmt(M.dT_eb, "%.3f"))
            if M.effects:
                self.show_result("veff", " / ".join("%.4f" % r["V_kg_s"] for r in M.effects))
                # résidu MESURÉ par la classe ; « non convergé » s'affiche tel quel
                self.show_result("residu", "%.1e%s" % (M.residual, "" if M.converged else " (non convergé)"))
            else:
                self.show_result("veff", "-")
                self.show_result("residu", "-")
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
