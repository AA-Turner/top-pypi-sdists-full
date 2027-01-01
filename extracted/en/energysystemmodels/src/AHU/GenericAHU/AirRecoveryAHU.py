"""
AirRecoveryAHU - Centrale de Traitement d'Air en mode recuperation.
"""

import logging
import warnings
from typing import Dict, Optional
import pandas as pd

from AHU.air_humide import air_humide
from AHU.FreshAir.FreshAir import Object as FreshAir
from AHU.Coil.HeatingCoil import Object as HeatingCoil
from AHU.Coil.CoolingCoil_Expert import Object as CoolingCoil_Expert
from AHU.Humidification.Humidifier import Object as Humidifier
from AHU.Connect import Air_connect
from AHU.GenericAHU.reglages import regler, verifier_reglages
from AHU.HeatRecovery.Heat_plate_exchanger import Object as Heat_plate_exchanger

try:
    from AHU.HeatRecovery.Thermal_wheel_exchanger import Object as Thermal_wheel_exchanger
except ImportError:
    Thermal_wheel_exchanger = None
    warnings.warn("Thermal_wheel_exchanger non disponible, seul Heat_plate_exchanger sera utilise")

logger = logging.getLogger(__name__)

#: Récupérateurs admis par ``config['exchange_type']``.
RECUPERATEURS = ("none", "heat plate exchanger", "energy wheel exchanger")
#: Clés de ``config`` lues par l'une ou l'autre des CTA (récupération, recyclage) : un même dict sert aux deux.
CLES_CONFIG = frozenset((
    "exchange_type", "heat_exchanger", "recycling", "pre_heating_coil", "heating_coil", "cooling_coil",
    "humidifier", "humidifier_type", "post_heating_coil"))


class Object:
    """
    CTA en mode recuperation (echangeur sur air extrait).

    Entrees:
        config (dict): configuration des composants
        data (pd.DataFrame): serie chronologique
        reglages (dict, option): réglages propres à chaque module, par préfixe de colonne,
            ex. ``{"HC": {"To_target": 30.0}, "CC": {"T_sat": 5.0}}`` ; liste dans
            ``AHU.GenericAHU.reglages.MODULES``. Absent : consignes de soufflage partout.

    Sortie:
        df (pd.DataFrame): resultats de simulation (rempli apres calculate())

    VALIDATION
    ----------
    ASHRAE HVAC Systems and Equipment (SI) 2008, ch. 25, Example 9 p. 25.22
    (``ashrae_hvac_systems_equipment_2008``) : prérefroidisseur-réchauffeur,
    échangeur à plaques seul (aucune batterie), air neuf 35 °C / 27 °C humide,
    air froid 11,2 °C / 11,0 °C humide, débits massiques égaux (1,6 m3/s à
    1,11 kg/m3), efficacité 58,4 % :

    * air réchauffé (``ExhaustOutlet``) 25,23 °C pour 25,1 publié, h 45,97
      pour 45,9 kJ/kg ;
    * puissance F_dry·(h1 - h2) 25,2 kW pour 24,7 (+2 %).

    Écart DOCUMENTÉ, NON CORRIGÉ : la branche « été » de
    ``Heat_plate_exchanger`` garde w constant côté air neuf ; l'air prérefroidi
    sort SURSATURÉ (HR 121,7 %) à 21,1 °C au lieu d'être saturé à 23,5 °C ; son
    enthalpie (70,2 kJ/kg) reste à -1,5 % des 71,3 publiés. Test :
    test/AHU/test_air_recovery_ahu_ashrae_2008_ex9.py ; scène PyqtSimulator
    « CTA récupération (ASHRAE HVAC 2008 ch. 25 ex. 9) ».
    """

    def __init__(self, config: Dict, data: pd.DataFrame, reglages: Optional[Dict] = None):
        self.mode = "recovery"
        self.config = self._normalize_config(config)
        self.reglages = verifier_reglages(reglages, self.config)
        self.data = data
        self.df = None
        self.Outlet = None
        self.ExhaustOutlet = None
        self.component_logs = {}
        logger.info("AirRecoveryAHU initialisee - %d lignes de donnees", len(data))
        logger.debug("Config: %s", self.config)

    @staticmethod
    def _normalize_config(config: Dict) -> Dict:
        defaults = {
            "exchange_type": "none",
            "pre_heating_coil": False,
            "heating_coil": False,
            "cooling_coil": False,
            "humidifier": False,
            "humidifier_type": "adiabatique",
            "post_heating_coil": False,
            "heat_exchanger": False
        }
        if config is None:
            raise ValueError("config est requis (dict).")

        inconnues = sorted(set(config) - CLES_CONFIG)
        if inconnues:
            raise ValueError("AirRecoveryAHU : clé(s) de config inconnue(s) %s ; admises : %s"
                             % (", ".join(map(repr, inconnues)), ", ".join(sorted(CLES_CONFIG))))
        normalized = defaults.copy()
        normalized.update(config)
        if normalized["exchange_type"] not in RECUPERATEURS:
            raise ValueError("AirRecoveryAHU : exchange_type = %r inconnu ; admis : %s"
                             % (normalized["exchange_type"], ", ".join(map(repr, RECUPERATEURS))))
        if normalized["exchange_type"] != "none" and not normalized["heat_exchanger"]:
            warnings.warn("AirRecoveryAHU : exchange_type = %r sans heat_exchanger=True : la CTA est calculée "
                          "sans récupérateur" % (normalized["exchange_type"],), UserWarning, stacklevel=3)
        return normalized

    def _log_raw_air_point(self, key: str, air_obj, decimals: int = 2):
        if key not in self.component_logs:
            self.component_logs[key] = []

        self.component_logs[key].append({
            "_row": getattr(self, "_current_row", None),
            "T[°C]": round(air_obj.T, decimals),
            "RH[%]": round(air_obj.RH, decimals),
            "F_dry[kgas/s]": round(air_obj.F_dry, decimals),
            "h[kJ/kgda]": round(air_obj.h, decimals),
            "w[gH2O/kgda]": round(air_obj.w, decimals),
            "F_m3h[m3/h]": round(air_obj.F_dry / air_humide.Air_rho_hum(
                T_db=air_obj.T, RH=air_obj.RH) * 3600, decimals)
        })

    def _log_air_point(self, component_name: str, obj, Q_th: Optional[float] = None,
                       F_water: Optional[float] = None, decimals: int = 2):
        if component_name not in self.component_logs:
            self.component_logs[component_name] = []

        def extract_air_data(air_obj, label):
            return {
                f"{label}_T[°C]": round(air_obj.T, decimals),
                f"{label}_RH[%]": round(air_obj.RH, decimals),
                f"{label}_h[kJ/kgas]": round(air_obj.h, decimals),
                f"{label}_w[gH20/kgda]": round(air_obj.w, decimals),
                f"{label}_F[kg/s]": round(getattr(air_obj, "F", 0), decimals)
                if getattr(air_obj, "F", None) is not None else None,
                f"{label}_F_dry[kgas/s]": round(air_obj.F_dry, decimals),
                f"{label}F_m3h[m3/h]": round(air_obj.F_dry / air_humide.Air_rho_hum(
                    T_db=air_obj.T, RH=air_obj.RH) * 3600, decimals),
                f"{label}_P[Pa]": round(getattr(air_obj, "P", 0), decimals)
                if getattr(air_obj, "P", None) is not None else None,
                f"{label}_Pv_sat[Pa]": round(getattr(air_obj, "Pv_sat", 0), decimals)
                if getattr(air_obj, "Pv_sat", None) is not None else None
            }

        entry = {"_row": getattr(self, "_current_row", None)}

        if (hasattr(obj, "Inlet1") and hasattr(obj, "Outlet1") and
                hasattr(obj, "Inlet2") and hasattr(obj, "Outlet2")):
            entry.update(extract_air_data(obj.Inlet1, "Inlet1"))
            entry.update(extract_air_data(obj.Outlet1, "Outlet1"))
            entry.update(extract_air_data(obj.Inlet2, "Inlet2"))
            entry.update(extract_air_data(obj.Outlet2, "Outlet2"))

            # plaques : heat_transfer ; roue : heat_transfer1
            recupere = getattr(obj, "heat_transfer", getattr(obj, "heat_transfer1", None))
            if recupere is not None:
                entry["Heat_recovery[kW]"] = round(recupere, decimals)
            if hasattr(obj, "sensible_heat_transfer1"):
                entry["Sensible_heat1[kW]"] = round(obj.sensible_heat_transfer1, decimals)
            if hasattr(obj, "sensible_heat_transfer2"):
                entry["Sensible_heat2[kW]"] = round(obj.sensible_heat_transfer2, decimals)
            if hasattr(obj, "delta_mw1"):
                entry["Δmw1[gH2O/kgas]"] = round(obj.delta_mw1, decimals)
            if hasattr(obj, "delta_mw2"):
                entry["Δmw2[gH2O/kgas]"] = round(obj.delta_mw2, decimals)
            if hasattr(obj, "T_efficiency"):
                applied = getattr(obj, "T_efficiency_applied", None)   # bridée par T_target
                entry["T_efficiency[%]"] = round(obj.T_efficiency if applied is None else applied, decimals)
            if hasattr(obj, "h_efficiency"):
                entry["h_efficiency[%]"] = round(obj.h_efficiency, decimals)

        elif hasattr(obj, "Outlet"):
            entry.update(extract_air_data(obj.Outlet, "Outlet"))
            if Q_th is not None:
                entry["Q_th[kW]"] = round(Q_th, decimals)
            if F_water is not None:
                entry["F_water[kg/h]"] = round(F_water * 3600.0, decimals)   # Humidifier rend des kg/s

        self.component_logs[component_name].append(entry)

    def _compile_results(self) -> pd.DataFrame:
        """Assemble les journaux par composant, alignés sur la ligne d'entrée.

        Corrigé le 28/09/2026 : les journaux étaient concaténés **par position**.
        Une ligne en échec (exception journalisée puis ``continue``) laissait
        les composants déjà calculés avec une entrée de plus que les suivants,
        et les colonnes des composants aval glissaient d'une ligne. Chaque
        entrée porte désormais le numéro de sa ligne d'entrée ; une ligne en
        échec apparaît avec des ``NaN`` et son message dans ``Erreur``.
        """
        merged_df = pd.DataFrame()
        index = self.data.index if self.data is not None else None

        for comp, logs in self.component_logs.items():
            if logs:
                df_comp = pd.DataFrame(logs)
                if "_row" in df_comp.columns and index is not None:
                    df_comp = df_comp.set_index("_row").reindex(index)
                    df_comp.index.name = None
                else:
                    df_comp = df_comp.drop(columns="_row", errors="ignore")
                df_comp = df_comp.add_prefix(f"{comp}_")
                merged_df = pd.concat([merged_df, df_comp], axis=1)

        if self.data is not None and "Timestamp" in self.data.columns:
            merged_df.insert(0, "Timestamp", self.data["Timestamp"])

        erreurs = getattr(self, "row_errors", {})
        if erreurs:
            merged_df["Erreur"] = pd.Series(erreurs, dtype=object).reindex(
                merged_df.index)

        return merged_df

    def calculate(self, progress_callback=None):
        """
        Lance la simulation en mode recuperation.
        Stocke les resultats dans self.df (pd.DataFrame).
        """
        if self.data is None:
            raise ValueError("Aucune donnee chargee. Fournissez data.")

        self.component_logs = {
            "FA": [], "EA": [], "EXC": [],
            "PREHC": [], "HC": [], "CC": [], "HMD": [], "POSTHC": []
        }

        total = len(self.data)
        logger.info("Demarrage simulation RECUPERATION - %d points", total)

        self.row_errors = {}
        for index, row in self.data.iterrows():
            self._current_row = index
            try:
                FA = FreshAir()
                FA.T = row['Fresh Air [T°C]']
                FA.RH = row['Fresh Air [HR %]']
                FA.F_m3h = row['Fresh Air [m3/h]']
                FA.calculate()
                self._log_raw_air_point("FA", FA)
                logger.debug("Ligne %d - FA: T=%.1f RH=%.0f%%", index + 1, FA.T, FA.RH)

                EA = FreshAir()
                EA.T = row['Extracted Air [T°C]']
                EA.RH = row['Extracted Air [HR %]']
                EA.F_m3h = row['Extracted Air [m3/h]']
                EA.calculate()
                self._log_raw_air_point("EA", EA)
                logger.debug("Ligne %d - EA: T=%.1f RH=%.0f%%", index + 1, EA.T, EA.RH)

                T_set = row['Supply Air Set Point [T°C]']
                RH_set = row['Supply Air Set Point [HR %]']
                w_set = air_humide.Air_w(T_db=T_set, RH=RH_set)

                exchanger = None
                if self.config["heat_exchanger"]:
                    if self.config["exchange_type"] == "heat plate exchanger":
                        exchanger = Heat_plate_exchanger()
                        logger.debug("Ligne %d - Echangeur a plaques selectionne", index + 1)
                    elif self.config["exchange_type"] == "energy wheel exchanger":
                        if Thermal_wheel_exchanger is not None:
                            exchanger = Thermal_wheel_exchanger()
                            logger.debug("Ligne %d - Roue thermique selectionnee", index + 1)
                        else:
                            exchanger = Heat_plate_exchanger()
                            logger.warning("Ligne %d - Roue thermique non disponible, "
                                           "utilisation echangeur a plaques", index + 1)

                if exchanger:
                    exchanger.T_efficiency = row.get('Heat exchanger efficiency [%]', 70)
                    exchanger.T_target = T_set
                    Air_connect(exchanger.Inlet1, FA.Outlet)
                    Air_connect(exchanger.Inlet2, EA.Outlet)
                    exchanger.Outlet1.F = exchanger.Inlet1.F
                    exchanger.Outlet2.F = exchanger.Inlet2.F
                    regler(exchanger, "EXC", self.reglages)
                    exchanger.calculate()
                    self._log_air_point("EXC", exchanger)
                    current_air = exchanger.Outlet1
                    logger.debug("Ligne %d - EXC: T_eff=%.0f%%", index + 1,
                                 exchanger.T_efficiency)
                else:
                    current_air = FA.Outlet

                if self.config["pre_heating_coil"]:
                    PREHC = HeatingCoil()
                    PREHC.To_target = row.get('Defrost Coil Set Point [T°C]', None)
                    Air_connect(PREHC.Inlet, current_air)
                    regler(PREHC, "PREHC", self.reglages)
                    PREHC.calculate()
                    self._log_air_point("PREHC", PREHC, Q_th=PREHC.Q_th)
                    current_air = PREHC.Outlet
                    logger.debug("Ligne %d - PREHC: Q_th=%.2f kW", index + 1, PREHC.Q_th)

                if self.config["heating_coil"]:
                    HC = HeatingCoil()
                    HC.To_target = T_set
                    Air_connect(HC.Inlet, current_air)
                    regler(HC, "HC", self.reglages)
                    HC.calculate()
                    self._log_air_point("HC", HC, Q_th=HC.Q_th)
                    current_air = HC.Outlet
                    logger.debug("Ligne %d - HC: Q_th=%.2f kW", index + 1, HC.Q_th)

                if self.config["cooling_coil"]:
                    CC = CoolingCoil_Expert()
                    CC.T_target = T_set
                    CC.w_target = w_set
                    Air_connect(CC.Inlet, current_air)
                    regler(CC, "CC", self.reglages)
                    CC.calculate()
                    self._log_air_point("CC", CC, Q_th=CC.Q_th)
                    current_air = CC.Outlet
                    logger.debug("Ligne %d - CC: Q_th=%.2f kW", index + 1, CC.Q_th)

                if self.config["humidifier"]:
                    HMD = Humidifier()
                    HMD.wo_target = w_set
                    HMD.HumidType = self.config["humidifier_type"]
                    Air_connect(HMD.Inlet, current_air)
                    regler(HMD, "HMD", self.reglages)
                    HMD.calculate()
                    self._log_air_point("HMD", HMD, Q_th=HMD.Q_th, F_water=HMD.F_water)
                    current_air = HMD.Outlet
                    logger.debug("Ligne %d - HMD: Q_th=%.2f kW, F_water=%.2f kg/h",
                                 index + 1, HMD.Q_th, HMD.F_water * 3600.0)

                if self.config["post_heating_coil"]:
                    POSTHC = HeatingCoil()
                    POSTHC.To_target = T_set
                    Air_connect(POSTHC.Inlet, current_air)
                    regler(POSTHC, "POSTHC", self.reglages)
                    POSTHC.calculate()
                    self._log_air_point("POSTHC", POSTHC, Q_th=POSTHC.Q_th)
                    current_air = POSTHC.Outlet
                    logger.debug("Ligne %d - POSTHC: Q_th=%.2f kW", index + 1, POSTHC.Q_th)

                self.Outlet = current_air
                self.ExhaustOutlet = exchanger.Outlet2 if exchanger else EA.Outlet

                if progress_callback:
                    progress_callback(index + 1, total)

            except Exception as e:
                logger.error("Erreur ligne %d : %s", index + 1, e, exc_info=True)
                self.row_errors[index] = f"{type(e).__name__}: {e}"
                continue

        self.df = self._compile_results()
        if self.Outlet is None or self.ExhaustOutlet is None:
            raise RuntimeError("La CTA récupération n'a produit aucun point de sortie valide" + "".join(
                " : " + e for e in list(self.row_errors.values())[:1]))
        logger.info("Simulation RECUPERATION terminee - %d lignes, %d colonnes",
                     len(self.df), self.df.shape[1])
