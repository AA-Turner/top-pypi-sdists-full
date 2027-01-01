# -*- coding: utf-8 -*-
"""Nœud « Aération biologique STEP » (autonome, sans port fluide).

Frontend de ``ThermodynamicCycles.WastewaterAeration.Object`` : besoin en O2
d'un bassin à boues activées (DBO5, respiration endogène, nitrification), débit
d'air soufflé, pression de refoulement et puissance du surpresseur (modèle
``Compressor``). Les grandeurs sont publiées comme SIGNAUX pour un afficheur
multi-signaux.

Valeurs par défaut des champs = **cas de contrôle du handbook** (ch.8 :
100 000 EH, surpresseur Roots η_is 0,56). Ce sont des données de scénario
fournies par l'utilisateur, pas des constantes du modèle : la classe backend,
elle, n'a aucun défaut (sources non détenues, voir son en-tête). Pour comparer
trois technologies de surpresseur, poser trois nœuds dans la scène.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_WASTEWATER_AERATION
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt

from ThermodynamicCycles.WastewaterAeration.WastewaterAeration import Object as WastewaterAeration


@register_node(OP_NODE_WASTEWATER_AERATION)
class CalcNode_WastewaterAeration(CalcNode):
    MODEL_DEPENDENCIES = ['ThermodynamicCycles/WastewaterAeration/WastewaterAeration.py']
    icon = "icons/wastewater_aeration.svg"
    op_code = OP_NODE_WASTEWATER_AERATION
    op_title = "Aération biologique STEP"
    content_label_objname = "calc_node_wastewater_aeration"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 100, 0, 0)
    INPUTS = []
    OUTPUTS = []
    CHOICES = []
    HEIGHT = 560
    WIDTH = 270
    # (clé du champ, libellé, défaut = cas du handbook, attribut du modèle)
    _FIELDS_MODEL = [
        ("pe", "Équivalents-habitants (EH)", 100000, "population_equivalent"),
        ("bod", "DBO5 (g/EH/j)", 60.0, "BOD5_g_per_PE_d"),
        ("tkn", "NTK (g/EH/j)", 12.0, "TKN_g_per_PE_d"),
        ("cm", "Charge massique Cm (kgDBO5/kgMVS/j)", 0.10, "sludge_loading_kgBOD_per_kgMLVSS_d"),
        ("ap", "a' (kgO2/kgDBO5)", 0.6, "a_prime"),
        ("bp", "b' (kgO2/kgMVS/j)", 0.08, "b_prime"),
        ("nit", "Taux de nitrification du NTK (-)", 0.80, "nitrified_fraction"),
        ("sote", "SOTE par mètre d'immersion (-/m)", 0.07, "SOTE_per_m"),
        ("depth", "Profondeur des diffuseurs (m)", 5.0, "diffuser_depth_m"),
        ("alpha", "Facteur alpha (-)", 0.50, "alpha"),
        ("dp", "Pertes de charge diffuseurs (kPa)", 4.0, "diffuser_dp_kPa"),
        ("etais", "Rendement isentropique surpresseur (-)", 0.56, "eta_is"),
        ("tair", "T° air aspiré (°C)", 20.0, "T_air_degC"),
        ("twater", "T° eau du bassin (°C)", 20.0, "T_water_degC"),
    ]
    FIELDS = [(k, label, d) for k, label, d, _attr in _FIELDS_MODEL] + [
        ("patm", "Pression atmosphérique (bar)", 1.01325),
        ("hours", "Heures de fonctionnement (h/an ; 0 = sans énergie annuelle)", 8760),
        ("plant", "Consommation de référence de la STEP (MWh/an ; 0 = sans part)", 3500),
    ]
    RESULTS = [
        ("o2", "Besoin en O2 (kgO2/h)"),
        ("air", "Débit d'air (kg/s)"),
        ("pdis", "Refoulement (bar abs)"),
        ("power", "Puissance surpresseur (kW)"),
        ("energy", "Énergie (MWh/an)"),
        ("share", "Part de la STEP (%)"),
    ]
    SIGNAL_LABELS = {
        "O2_dbo_kg_j": "O2 synthèse / DBO5 (kgO2/j)",
        "O2_endogene_kg_j": "O2 respiration endogène (kgO2/j)",
        "O2_nitrification_kg_j": "O2 nitrification (kgO2/j)",
        "O2_total_kg_j": "Besoin total en O2 (kgO2/j)",
        "O2_total_kg_h": "Besoin total en O2 (kgO2/h)",
        "OTE_field": "Rendement de transfert en service (-)",
        "air_flow_kg_s": "Débit d'air (kg/s)",
        "discharge_pressure_bar": "Pression de refoulement (bar abs)",
        "T_discharge_degC": "T° de refoulement (°C)",
        "blower_power_kW": "Puissance surpresseur (kW)",
        "annual_MWh": "Énergie annuelle (MWh/an)",
        "share_of_plant_pct": "Part de la consommation de la STEP (%)",
    }

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        M = WastewaterAeration()
        for key, _label, default, attr in self._FIELDS_MODEL:
            setattr(M, attr, self.num(key, default))
        M.P_atm_bar = self.num("patm", 1.01325)
        hours = self.num("hours", 0)
        plant = self.num("plant", 0)
        M.operating_hours = hours if hours > 0 else None
        M.plant_reference_MWh_per_year = plant if plant > 0 else None
        M.calculate()
        self._model = M          # lu par l'afficheur multi-signaux (bus de signaux)
        self.show_result("o2", fmt(M.O2_total_kg_h, "%.1f"))
        self.show_result("air", fmt(M.air_flow_kg_s, "%.3f"))
        self.show_result("pdis", fmt(M.discharge_pressure_bar, "%.4f"))
        self.show_result("power", fmt(M.blower_power_kW, "%.1f"))
        self.show_result("energy", "-" if M.annual_MWh is None else fmt(M.annual_MWh, "%.0f"))
        self.show_result("share", "-" if M.share_of_plant_pct is None
                         else fmt(M.share_of_plant_pct, "%.1f"))
        self.value = None
        self.markDirty(False)
        self.markInvalid(False)
        return None
