# -*- coding: utf-8 -*-
"""Nœud Compresseur : compression jusqu'à une pression de refoulement cible."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_COMP
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out

from ThermodynamicCycles.Compressor import Compressor
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_COMP)
class CalcNode_Comp(CalcNode):
    LAYOUT_ROLE = "monte"   # « Arranger » : voir scene_cycle_frigo
    icon = "icons/iso_compresseur_ventilateur.svg"
    op_code = OP_NODE_COMP
    op_title = "Compresseur"
    content_label_objname = "calc_node_comp"


    
    # Forme "center" = TOUT en pixels ÉCRAN (pas de %, insensible à la rotation) :
    #   ("center", 50, dx, dy)  ->  socket au centre + (dx, dy) px.
    #   dx +  = droite / dx − = gauche   |   dy − = haut / dy + = bas.
    #   • ÉCART entrée/sortie = différence des dx (ici -36 et +36 -> 72 px).
    #   • TRANSLATER le couple : ajoute la même valeur aux deux dx (droite) et/ou
    #     aux deux dy (hauteur).
    SOCKET_POS_INPUTS = [("center", 50, 0, 30)]
    SOCKET_POS_OUTPUTS = [("center", 50, 0, -30)]

    INPUTS = [2]
    OUTPUTS = [1]             # la socket de SIGNAL est ajoutee generiquement par la base
    HEIGHT = 520
    CHOICES = [
        ("cooled", "Compresseur refroidi", ["Non", "Oui"], "Non"),
        ("rendement", "Rendement", ["Isentropique", "Polytropique"], "Isentropique"),
        # Refoulement diphasique (fluide « sec », peu de surchauffe) : refusé par
        # défaut par `WetDischargeError`, accepté sur choix (item 2m).
        ("wet", "Compression humide", ["Refusée", "Acceptée (titre publié)"], "Refusée"),
        ("hpmode", "Haute pression", ["Pression saisie", "T de condensation"], "Pression saisie"),
    ]
    FIELDS = [
        ("hp", "pression de ref (bar)", 15.0),
        ("tcond", "T de condensation (°C), mode « T de condensation »", 40.0),
        ("tref", "refoidissement cible (°C)", 80),
        ("eta", "Rendement isentropique", 0.7),
        ("etap", "Rendement polytropique (si choisi)", 0.85),
        ("nst", "Étages d'intégration polytropique", 100),
    ]
    RESULTS = [
        ("qcomp", "Q_comp(kW)"),
        ("qloss", "Energie dissipée (kW)"),
        ("tonocool", "Temp. sortie sans refroid. (°C)"),
        ("tis", "Temp. isentrop. (°C)"),
    ]

    SIGNAL_LABELS = {
        "Q_comp": "Puissance de compression (W)",
        "Q_losses": "Énergie dissipée (W)",
        "To_ref": "Température sortie sans refroidissement (K)",
        "To_is": "Température isentropique (K)",
        "HP_bar": "Pression de refoulement (bar)",
        "compression_power_kW": "Puissance de compression (kW)",
        "heat_losses_kW": "Énergie dissipée (kW)",
        "outlet_temperature_uncooled_C": "Température sortie sans refroidissement (°C)",
        "outlet_temperature_isentropic_C": "Température isentropique (°C)",
        "discharge_pressure_bar": "Pression de refoulement (bar)",
        "discharge_quality": "Titre au refoulement (-) (compression humide)",
    }

    @staticmethod
    def _publish_signal_aliases(model):
        try:
            model.compression_power_kW = None if getattr(model, "Q_comp", None) is None else float(model.Q_comp) / 1000.0
        except Exception:
            model.compression_power_kW = None
        try:
            model.heat_losses_kW = None if getattr(model, "Q_losses", None) is None else float(model.Q_losses) / 1000.0
        except Exception:
            model.heat_losses_kW = None
        try:
            model.outlet_temperature_uncooled_C = None if getattr(model, "To_ref", None) is None else float(model.To_ref) - 273.15
        except Exception:
            model.outlet_temperature_uncooled_C = None
        try:
            model.outlet_temperature_isentropic_C = None if getattr(model, "To_is", None) is None else float(model.To_is) - 273.15
        except Exception:
            model.outlet_temperature_isentropic_C = None
        try:
            model.discharge_pressure_bar = None if getattr(model, "HP_bar", None) is None else float(model.HP_bar)
        except Exception:
            model.discharge_pressure_bar = None

    def evalOperation(self, input1, input2):
        a = make_fluid_port(input1)
        COMP = Compressor.Object()
        Fluid_connect(COMP.Inlet, a)
        if self.choice("hpmode", "Pression saisie") == "T de condensation":
            COMP.HP_bar = None                        # sinon HP_bar écraserait Tcond
            COMP.Tcond_degC = self.num("tcond")       # HP = P_sat(Tcond), vapeur saturée
        else:
            COMP.HP_bar = self.num("hp")
        COMP.eta_is = self.num("eta")
        if self.choice("rendement", "Isentropique") == "Polytropique":
            COMP.eta_poly = self.num("etap")
            COMP.n_stages_poly = int(round(self.num("nst", 100)))
        # "Compresseur refroidi" : Oui -> refroidissement a la cible ; Non -> adiabatique
        # (Tdischarge_target = None -> le modele traite le compresseur comme non refroidi).
        if self.choice("cooled", "Non") == "Oui":
            COMP.Tdischarge_target = self.num("tref")
        else:
            COMP.Tdischarge_target = None
        COMP.allow_wet_discharge = self.choice("wet", "Refusée") != "Refusée"
        # signaux entrants (03/12/2026), ex. HP_bar = pression du ballon aval ;
        # sans liaison de signal : aucun effet
        from PyqtSimulator.nodes.signal_bus import inject_incoming
        inject_incoming(self, COMP)
        COMP.calculate()
        self.show_result("qcomp", "%.3f" % (COMP.Q_comp / 1000))
        self.show_result("qloss", "%.3f" % (COMP.Q_losses / 1000))
        self.show_result("tonocool", "%.2f" % (COMP.To_ref - 273.15))
        self.show_result("tis", "%.2f" % (COMP.To_is - 273.15))
        self.df = COMP.df        # expose le DataFrame du modele (tous les resultats)
        self._model = COMP       # expose le modele (bus de signaux : introspection/emission)
        self._publish_signal_aliases(self._model)
        self.value = fluid_out(COMP.Outlet)
        return self.value


