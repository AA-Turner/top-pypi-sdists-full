# -*- coding: utf-8 -*-
"""Nœud Groupe froid raccordé (eau / air) : le cycle frigorifique ``Chiller``
relié à ses fluides secondaires par quatre ports.

Entrée 0 : fluide FROID (eau glacée ou air à refroidir) ; entrée 1 : fluide
CHAUD (eau de condenseur ou air). Sortie 0 : fluide froid refroidi à la
consigne ; sortie 1 : fluide chaud réchauffé. Eau ou air : c'est la source
branchée qui le dit (le nœud l'affiche). Modèle :
``ThermodynamicCycles.ChillerPerf.secondary_chiller`` (voir sa section
VALIDATION et ses hypothèses : approche à la sortie, air sec). Pré-rempli :
eau glacée 12 -> 7 °C, approches 3 K / 4 K, R134a.

Pompe à chaleur : le champ facultatif « Consigne de sortie du fluide chaud »
impose T condensation = consigne + approche condenseur. Le nœud publie alors
le débit de fluide chaud REQUIS pour sortir à cette consigne (résultats et
signaux ``F_hot_required_kg_s`` / ``F_hot_required_m3_h``) ; il ne modifie pas
le débit reçu. Relier ce signal au champ « débit » de la source, de la pompe
ou du bouclage qui alimente le condenseur ferme la régulation : la sortie
chaude est alors à la consigne. Champ vide : comportement historique.

Choix « Pilotage » (25/12/2026). « Par le côté froid (historique) », le défaut :
la machine amène le fluide froid à sa consigne, sa chaleur en résulte. « Par la
charge du côté chaud (consigne de départ) » : la machine suit la demande du
réseau chaud, plafonnée par sa capacité -- chaleur fournie = min(débit chaud ×
(h(consigne) − h(retour)), capacité). La consigne de sortie du fluide chaud
devient OBLIGATOIRE ; la consigne de sortie du fluide froid devient la sortie
froide MINIMALE admise (plancher, antigel). À charge partielle le départ est à
la consigne et la sortie froide remonte ; à pleine puissance le départ est sous
la consigne et le manque (appoint à prévoir) est publié ; retour déjà à la
consigne : machine à l'arrêt, sans erreur. C'est ce pilotage qui donne un point
fixe à une boucle d'eau chaude fermée (Bouclage 965) dont les émetteurs
prélèvent un besoin imposé.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_SECONDARY_CHILLER
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.ChillerPerf import secondary_chiller as SC
from ThermodynamicCycles.Connect import Fluid_connect


def _nature(fluid):
    f = str(fluid or "").lower()
    return "air" if f.startswith("air") else ("eau" if f in ("water", "eau", "h2o") else f)


@register_node(OP_NODE_SECONDARY_CHILLER)
class CalcNode_SecondaryChiller(CalcNode):
    icon = "icons/iso_groupe_froid_quatre_piquages.svg"
    op_code = OP_NODE_SECONDARY_CHILLER
    op_title = "Groupe froid raccordé (eau / air)"
    content_label_objname = "calc_node_secondary_chiller"

    SOCKET_POS_INPUTS = [("center", 50, -42, 20), ("center", 50, -42, -20)]
    SOCKET_POS_OUTPUTS = [("center", 50, 42, 20), ("center", 50, 42, -20)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 690
    WIDTH = 270
    PILOTAGE_FROID = "Par le côté froid (historique)"
    PILOTAGE_CHARGE = "Par la charge du côté chaud (consigne de départ)"
    CHOICES = [
        ("fluid", "Fluide frigorigène",
         ["R134a", "R404A", "R410A", "R32", "R1234yf", "Ammonia",
          "R245fa", "R1233zd(E)"], "R134a"),
        ("pilotage", "Pilotage", [PILOTAGE_FROID, PILOTAGE_CHARGE], PILOTAGE_FROID),
    ]
    FIELDS = [
        ("tcold", "Consigne de sortie du fluide froid (°C ; pilotage par la charge chaude : sortie froide minimale)", 7.0),
        ("aev", "Approche évaporateur (K)", 3.0),
        ("acd", "Approche condenseur (K)", 4.0),
        ("sh", "Surchauffe (K)", 5.0),
        ("sc", "Sous-refroidissement (K)", 3.0),
        ("etais", "Rendement isentropique (-)", 0.75),
        ("maxit", "Itérations max sur T condensation (-)", 100),
        ("tol", "Tolérance sur T condensation (K)", 1e-6),
        ("thotset", "Consigne de sortie du fluide chaud (°C, vide = résulte du débit chaud reçu ; "
                    "obligatoire en pilotage par la charge chaude)", ""),
    ]
    RESULTS = [
        ("sides", "Côtés froid / chaud"),
        ("qf", "Froid produit (kW)"),
        ("w", "Puissance compresseur (kW)"),
        ("qc", "Chaleur rejetée (kW)"),
        ("eer", "EER (-)"),
        ("tev", "T évaporation (°C)"),
        ("tcd", "T condensation (°C)"),
        ("thot", "T sortie fluide chaud (°C)"),
        ("fhreq", "Débit chaud requis pour la consigne (kg/s)"),
        ("fhreqv", "Débit chaud requis pour la consigne (m³/h)"),
        ("hotstate", "État de la consigne chaude"),
        ("qdem", "Chaleur demandée par le côté chaud (kW)"),
        ("qcap", "Capacité maximale de chauffage (kW)"),
        ("qmanque", "Manque de chaleur, appoint à prévoir (kW)"),
        ("charge", "Taux de charge (%)"),
        ("tfroid", "T sortie fluide froid obtenue (°C)"),
        ("pilstate", "État du pilotage"),
    ]
    SIGNAL_LABELS = {
        "Q_cold_W": "Froid produit (W)",
        "Q_hot_W": "Chaleur rejetée (W)",
        "W_comp_W": "Puissance compresseur (W)",
        "EER": "EER (-)",
        "T_evap_C": "Température d'évaporation (°C)",
        "T_cond_C": "Température de condensation (°C)",
        "F_hot_required_kg_s": "Débit de fluide chaud requis pour la consigne (kg/s)",
        "F_hot_required_m3_h": "Débit de fluide chaud requis pour la consigne (m³/h)",
        "F_hot_gap_kg_s": "Écart débit chaud reçu − requis (kg/s)",
        "T_hot_out_C": "Température de sortie du fluide chaud (°C)",
        "Q_hot_demand_W": "Chaleur demandée par le côté chaud (W)",
        "Q_hot_capacity_W": "Capacité maximale de chauffage (W)",
        "Q_hot_shortfall_W": "Manque de chaleur, appoint à prévoir (W)",
        "load_ratio": "Taux de charge, chaleur fournie / capacité (-)",
        "T_cold_out_actual_C": "Température de sortie du fluide froid obtenue (°C)",
        "control_state_code": "État du pilotage (0 arrêt, 1 charge partielle, 2 pleine puissance)",
    }

    def evalOperation(self, input1, input2):
        self._model = None
        g = SC.Object()
        Fluid_connect(g.Cold_Inlet, make_fluid_port(input1))
        Fluid_connect(g.Hot_Inlet, make_fluid_port(input2))
        g.fluid = self.choice("fluid", "R134a")
        g.T_cold_out_C = self.num("tcold")
        g.approach_evap_K = self.num("aev")
        g.approach_cond_K = self.num("acd")
        g.superheat_K = self.num("sh")
        g.subcooling_K = self.num("sc")
        g.eta_is = self.num("etais")
        g.max_iter = max(1, int(round(self.num("maxit", 100))))
        g.tol_K = max(1e-12, self.num("tol", 1e-6))
        thotset = self.num("thotset", 0.0)        # relit le champ ; vide = pas de consigne
        g.T_hot_out_set_C = thotset if str(self.get_param_text("thotset", "")).strip() else None
        charge = self.choice("pilotage", self.PILOTAGE_FROID) == self.PILOTAGE_CHARGE
        if charge:
            g.control_mode = g.CONTROL_HOT_LOAD
        g.calculate()
        self._model = g
        self.show_result("sides", "%s / %s" % (_nature(g.Cold_Inlet.fluid), _nature(g.Hot_Inlet.fluid)))
        self.show_result("qf", fmt(g.Q_cold_W, "%.2f", 1e-3))
        self.show_result("w", fmt(g.W_comp_W, "%.2f", 1e-3))
        self.show_result("qc", fmt(g.Q_hot_W, "%.2f", 1e-3))
        self.show_result("eer", fmt(g.EER, "%.3f"))
        self.show_result("tev", fmt(g.T_evap_C, "%.2f"))
        self.show_result("tcd", fmt(g.T_cond_C, "%.2f"))
        self.show_result("thot", fmt(g.T_hot_out_C, "%.2f"))
        self.show_result("fhreq", fmt(g.F_hot_required_kg_s, "%.4f"))
        self.show_result("fhreqv", fmt(g.F_hot_required_m3_h, "%.3f"))
        self.show_result("hotstate", {
            "off": "-",
            "held": "consigne tenue",
            "flow_to_adjust": "débit chaud à régler : %s kg/s (reçu %s)" % (
                fmt(g.F_hot_required_kg_s, "%.4f"), fmt(g.Hot_Inlet.F, "%.4f")),
        }[g.hot_setpoint_status])
        self.show_result("qdem", fmt(g.Q_hot_demand_W, "%.2f", 1e-3))
        self.show_result("qcap", fmt(g.Q_hot_capacity_W, "%.2f", 1e-3))
        self.show_result("qmanque", fmt(g.Q_hot_shortfall_W, "%.2f", 1e-3))
        self.show_result("charge", fmt(g.load_ratio, "%.1f", 100.0))
        self.show_result("tfroid", fmt(g.T_cold_out_actual_C, "%.2f"))
        self.show_result("pilstate", {
            "off": "-",
            "part_load": "charge partielle : départ à la consigne %s °C" % fmt(g.T_hot_out_set_C, "%.2f"),
            "full_load": "à pleine puissance : départ %s °C sous la consigne %s °C" % (
                fmt(g.T_hot_out_C, "%.2f"), fmt(g.T_hot_out_set_C, "%.2f")),
            "stopped": "à l'arrêt : retour déjà à la consigne",
            "stopped_cold_limit": "à l'arrêt : source froide déjà à sa sortie minimale",
        }[g.control_status])
        self.value = [fluid_out(g.Cold_Outlet), fluid_out(g.Hot_Outlet)]
        return self.value
