# -*- coding: utf-8 -*-
"""Nœud Groupe froid (Chiller) : cycle frigorifique complet autonome.

Ce modèle construit et connecte lui-même ses composants (évaporateur,
compresseur, désurchauffeur, condenseur, détendeur). Il n'a donc PAS de port
fluide externe : le nœud n'expose que des paramètres et affiche les indicateurs
de performance (COP, EER, puissances)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_CHILLER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt
from NodeEditor.nodeeditor.utils import dumpException

from ThermodynamicCycles import Chiller

import CoolProp.CoolProp as CP

#: Frigorigènes usuels en tête de liste, puis TOUS les corps purs de CoolProp
#: (l'ancienne interface Tkinter, retirée le 12/12/2026, les proposait tous).
#: Un fluide sans cycle possible (point critique sous l'évaporation, etc.) est
#: refusé par le calcul, le nœud passe invalide et l'infobulle dit pourquoi.
_FRIGORIGENES = ["R134a", "R404A", "R410A", "R32", "R1234yf", "Ammonia",
                 "R245fa", "R1233zd(E)"]
_FLUIDES = _FRIGORIGENES + sorted(
    (f for f in CP.get_global_param_string("FluidsList").split(",")
     if f and f not in _FRIGORIGENES), key=str.lower)


@register_node(OP_NODE_CHILLER)
class CalcNode_Chiller(CalcNode):
    icon = "icons/cta_chiller.svg"
    op_code = OP_NODE_CHILLER
    op_title = "Groupe froid (cycle)"
    content_label_objname = "calc_node_chiller"

    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 460
    PROFILE_LABEL = "Afficher le diagramme T-s du cycle"
    WIDTH = 240
    FIELDS = [
        ("tevap", "T° évaporation (°C)", 5.0),
        ("sh", "Surchauffe (K)", 2.0),
        ("f", "Débit frigorigène (kg/s)", 1.0),
        ("tcond", "T° condensation (°C)", 40.0),
        ("etais", "Rendement isentropique", 0.8),
        ("sc", "Sous-refroidissement (K)", 2.0),
        ("tdis", "T° refoulement si refroidi (°C)", 80.0),
    ]
    # Compresseur ADIABATIQUE par défaut (item 2i, 23/11/2026). Le nœud imposait
    # en dur une consigne de refoulement de 80 °C, sans source : en pompe à
    # chaleur R134a 45/85 °C, elle tombait sous la condensation, le refoulement
    # « refroidi » sortait liquide et la chaleur de condensation partait en
    # pertes du compresseur -> COP -0,17 au lieu de 5,254. Le refroidissement
    # à la consigne `tdis` n'est plus appliqué que sur choix explicite, et une
    # consigne sous la rosée est refusée par le compresseur.
    COMP_ADIABATIC = "Adiabatique"
    COMP_COOLED = "Refroidi à la consigne"
    # Compression humide (item 2m, 24/11/2026) : avec un fluide « sec »
    # (R245fa, R1233zd(E)) et peu de surchauffe, le refoulement adiabatique
    # peut retomber dans la cloche ; refusé par défaut, accepté sur choix.
    WET_REFUSED = "Refusée"
    WET_ALLOWED = "Acceptée (titre publié)"
    CHOICES = [
        ("fluid", "Fluide frigorigène", _FLUIDES, "R134a"),
        ("comp_mode", "Compresseur", [COMP_ADIABATIC, COMP_COOLED], COMP_ADIABATIC),
        ("wet", "Compression humide", [WET_REFUSED, WET_ALLOWED], WET_REFUSED),
    ]
    RESULTS = [
        ("cop", "COP chauffage (-)"),
        ("eer", "EER froid (-)"),
        ("qevap", "Q évaporateur (kW)"),
        ("qcond", "Q condenseur (kW)"),
        ("wcomp", "W compresseur (kW)"),
        ("tref", "T refoulement (°C)"),
        ("xref", "Titre au refoulement (-)"),
    ]

    # Pas d'entrée fluide : on surcharge l'évaluation pour lancer le cycle
    # directement à partir des paramètres.
    # Libellés métier des signaux lus par l'afficheur multi-signaux (item 2f).
    SIGNAL_LABELS = {
        "COP": "COP chauffage (-)",
        "EER": "EER froid (-)",
        "Q_evap_W": "Q évaporateur (W)",
        "Q_condTot": "Q condenseur + désurchauffeur (W)",
        "W_comp_W": "W compresseur (W)",
        "T_discharge_degC": "T refoulement (°C)",
        "discharge_quality": "Titre au refoulement (-) (compression humide)",
        "Q_desurch_W": "Q désurchauffeur (W)",
        "Q_cond_W": "Q condensation + sous-refroidissement (W)",
        "Q_losses_W": "Pertes du compresseur refroidi (W)",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        self.df = None
        try:
            cooled = self.choice("comp_mode", self.COMP_ADIABATIC) == self.COMP_COOLED
            ch = Chiller.Object(
                fluid=self.choice("fluid", "R134a"),
                evap_params={
                    "Ti_degC": self.num("tevap"),
                    "surchauff": self.num("sh"),
                    "F": self.num("f"),
                },
                comp_params={
                    "Tcond_degC": self.num("tcond"),
                    "eta_is": self.num("etais"),
                    # None = adiabatique (convention de Compressor.Object)
                    "Tdischarge_target": self.num("tdis") if cooled else None,
                    "allow_wet_discharge":
                        self.choice("wet", self.WET_REFUSED) == self.WET_ALLOWED,
                },
                cond_params={"subcooling": self.num("sc")},
            )
            ch.calculate_cycle()
            self._model = ch          # lu par l'afficheur multi-signaux (bus de signaux)
            self.show_result("cop", fmt(ch.COP, "%.3f"))
            self.show_result("eer", fmt(ch.EER, "%.3f"))
            self.show_result("qevap", fmt(ch.EVAP.Q_evap, "%.3f", 1e-3))
            self.show_result("qcond", fmt(ch.Q_condTot, "%.3f", 1e-3))
            self.show_result("wcomp", fmt(ch.COMP.Q_comp, "%.3f", 1e-3))
            self.show_result("tref", fmt(ch.T_discharge_degC, "%.2f"))
            self.show_result("xref", fmt(ch.discharge_quality, "%.4f"))
            self.df = self._results_frame(ch)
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

    @staticmethod
    def _results_frame(ch):
        """Tableau de la fenêtre de résultats : bilan détaillé puis points d'état
        (ceux de l'ancienne interface Tkinter), lus sur le modèle."""
        import pandas as pd
        bilan = [
            ("Fluide", ch.fluid),
            ("T critique / T triple (°C)",
             "%.2f / %.2f" % (ch.T_crit_degC, ch.T_triple_degC)),
            ("EER froid (-)", "%.3f" % ch.EER),
            ("COP chauffage (-)", "%.3f" % ch.COP),
            ("Q évaporateur (kW)", "%.3f" % (ch.EVAP.Q_evap / 1e3)),
            ("W compresseur (kW)", "%.3f" % (ch.COMP.Q_comp / 1e3)),
            ("Q désurchauffeur (kW)", "%.3f" % (ch.Q_desurch_W / 1e3)),
            ("Q condensation + sous-refr. (kW)", "%.3f" % (ch.Q_cond_W / 1e3)),
            ("Q condenseur total (kW)", "%.3f" % (ch.Q_condTot / 1e3)),
            ("Pertes compresseur (kW)", "%.3f" % (ch.Q_losses_W / 1e3)),
        ]
        lignes = list(bilan)
        for nom, r in ch.states.iterrows():
            lignes.append((nom, "T %8.2f °C  P %8.3f bar  h %8.2f kJ/kg  s %7.4f kJ/kg/K"
                           % (r["T (°C)"], r["P (bar)"], r["h (kJ/kg)"],
                              r["s (kJ/kg/K)"])))
        return pd.DataFrame({"Groupe froid": [v for _, v in lignes]},
                            index=[k for k, _ in lignes])

    def realtime_profile_data(self):
        """Diagramme T-s du cycle et cloche de saturation (LECTURE du modèle)."""
        ch = getattr(self, "_model", None)
        if ch is None:
            return None
        d = ch.ts_diagram_data()
        return {
            "title": "Diagramme T-s — %s" % ch.fluid,
            "x": [s / 1e3 for s in d["cycle_s"]],
            "y": d["cycle_T"],
            "xlabel": "Entropie (kJ/kg/K)",
            "ylabel": "Température (°C)",
            "color": "#d9534f",
            "marker": True,
            "label": "Cycle",
            "series": [
                {"x": [s / 1e3 for s in d["s_liq"]], "y": d["T_sat"],
                 "style": "-", "color": "#337ab7", "label": "Liquide saturé"},
                {"x": [s / 1e3 for s in d["s_vap"]], "y": d["T_sat"],
                 "style": "-", "color": "#5cb85c", "label": "Vapeur saturée"},
            ],
        }
