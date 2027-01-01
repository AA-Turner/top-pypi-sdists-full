# -*- coding: utf-8 -*-
"""Nœud Aéroréfrigérant (dimensionnement) : nombre de baies, surface ailetée,
ventilation et puissance électrique d'un aéroréfrigérant sec.

Entrée 0 : fluide de procédé chaud (eau, ou fluide dont U est imposé) ;
entrée 1 : air ambiant. Sortie 0 : fluide refroidi à la consigne ; sortie 1 :
air soufflé. Modèle : ``ThermodynamicCycles.HEX.AirCoolerDesignHEX`` (méthode
de Feidt, Techniques de l'Ingénieur BE 8 940, 2010, §3.3 : tableaux 3 à 6,
éq. 8 à 27). U : milieu de plage du tableau 4 si 0 ; nombre de rangs :
tableau 5 si 0 (écart > 140 K refusé, la source renvoie au fabricant).
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_AIR_COOLER_DESIGN
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port, fluid_out, fmt

from ThermodynamicCycles.HEX.AirCoolerDesignHEX import Object as AirCooler
from ThermodynamicCycles.Connect import Fluid_connect


@register_node(OP_NODE_AIR_COOLER_DESIGN)
class CalcNode_AirCoolerDesign(CalcNode):
    icon = "icons/iso_aerorefrigerant.svg"
    op_code = OP_NODE_AIR_COOLER_DESIGN
    op_title = "Aéroréfrigérant (dimensionnement)"
    content_label_objname = "calc_node_air_cooler_design"

    SOCKET_POS_INPUTS = [("center", 50, -37, -22), ("center", 50, -37, 0)]
    SOCKET_POS_OUTPUTS = [("center", 50, 37, -33), ("center", 50, 37, -11)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    HEIGHT = 740
    WIDTH = 270
    FIELDS = [
        ("tofluid", "T sortie fluide visée (°C)", 80.0),
        ("u", "U (W/m².K, 0 = tableau 4)", 0.0),
        ("nbrangs", "Nombre de rangs (0 = tableau 5)", 0),
        ("largeur", "Largeur de baie (m)", 6.0),
        ("ltube", "Longueur de tube (m)", 10.0),
        ("ltubemax", "Longueur de tube max (m)", 18.0),
        ("nbfaisceaux", "Faisceaux par baie (-)", 2),
        ("dext", "Diamètre extérieur des tubes (mm)", 25.4),
        ("ailetage", "Rapport d'ailetage (m² ailetés / m² nus)", 20.5),
        ("pas", "Pas triangulaire (mm)", 63.5),
        ("nbvent", "Ventilateurs par baie (-)", 2),
        ("pstat", "Pression statique ventilateur (Pa)", 150.0),
        ("etastat", "Rendement statique ventilateur (-)", 0.6),
        ("etatrans", "Rendement de transmission (-)", 0.95),
        ("tmin", "T ambiante minimale (°C)", 5.0),
        ("cpf", "cp fluide imposé (J/kg.K, 0 = CoolProp)", 0.0),
        ("cpa", "cp air imposé (J/kg.K, 0 = CoolProp)", 0.0),
        ("rhoa", "ρ air imposée (kg/m³, 0 = CoolProp)", 0.0),
    ]
    CHOICES = [
        ("tref", "Référence du débit de ventilateur",
         ["T ambiante minimale (historique)", "20 °C (Feidt, éq. 23-24)"],
         "20 °C (Feidt, éq. 23-24)"),
    ]
    RESULTS = [
        ("q", "Puissance évacuée (kW)"),
        ("uused", "U retenu (W/m².K)"),
        ("rangs", "Nombre de rangs"),
        ("toair", "T air soufflé (°C)"),
        ("baies", "Baies nécessaires / retenues"),
        ("sail", "Surface ailetée totale (m²)"),
        ("ssol", "Emprise au sol (m²)"),
        ("nvent", "Nombre de ventilateurs"),
        ("pelec", "Puissance électrique (kW)"),
        ("pabs", "Puissance avant arrondi des moteurs (kW)"),
    ]

    def deserialize_param_state(self, data):
        """Une scène enregistrée sans le choix ``tref`` a été calculée avec la
        référence historique : elle la garde (le défaut est 20 °C depuis VB68)."""
        super().deserialize_param_state(data)
        if "choice_tref" not in data:
            self.set_choice_text("tref", "T ambiante minimale (historique)")

    def evalOperation(self, input1, input2):
        m = AirCooler()
        # une pression posee sur un port survit a Fluid_connect et fausse tout
        # (test_Fluid_connect_ne_transmet_PAS_la_pression_a_un_port_precharge)
        m.Fluid_Inlet.P = None
        m.Air_Inlet.P = None
        Fluid_connect(m.Fluid_Inlet, make_fluid_port(input1))
        Fluid_connect(m.Air_Inlet, make_fluid_port(input2))
        m.To_fluid = self.num("tofluid")
        u = self.num("u", 0.0)
        m.U = u if u > 0 else None
        rangs = int(round(self.num("nbrangs", 0)))
        if rangs > 0:
            m.nb_rangs = rangs
        m.largeur_baie = self.num("largeur")
        m.L_tube = self.num("ltube")
        m.L_tube_max = self.num("ltubemax")
        m.nb_faisceaux = max(1, int(round(self.num("nbfaisceaux"))))
        m.diametre_ext_tube = self.num("dext")
        m.rapport_ailetage = self.num("ailetage")
        m.pas_triangulaire = self.num("pas")
        m.nb_vent_baie = max(1, int(round(self.num("nbvent"))))
        m.Pression_statique_ventilateur = self.num("pstat")
        m.rendement_statique_ventilateur = self.num("etastat")
        m.rendement_transmission_ventilateur = self.num("etatrans")
        m.TminAmb = self.num("tmin")
        cpf, cpa, rhoa = self.num("cpf", 0.0), self.num("cpa", 0.0), self.num("rhoa", 0.0)
        m.Cp_fluid_override = cpf if cpf > 0 else None
        m.Cp_air_override = cpa if cpa > 0 else None
        m.rho_air_override = rhoa if rhoa > 0 else None
        m.airflow_reference_degC = (20.0 if self.choice("tref", "").startswith("20")
                                    else None)
        m.calculate()
        self._model = m
        self.show_result("q", fmt(m.Qth_fluid, "%.2f", 1e-3))
        self.show_result("uused", fmt(m.U, "%.0f"))
        self.show_result("rangs", str(m.nb_rangs))
        self.show_result("toair", fmt(m.To_air, "%.1f"))
        self.show_result("baies", "%.3f / %d" % (m.nb_baie, m.nb_baie_design))
        self.show_result("sail", fmt(m.surface_ailetee_design, "%.0f"))
        self.show_result("ssol", fmt(m.S_sol_design, "%.1f"))
        self.show_result("nvent", str(m.nb_vent))
        self.show_result("pelec", fmt(m.P_elec, "%.1f", 1e-3))
        self.show_result("pabs", fmt(m.P_elec_design_W, "%.1f", 1e-3))
        self.value = [fluid_out(m.Fluid_Outlet), fluid_out(m.Air_Outlet)]
        return self.value
