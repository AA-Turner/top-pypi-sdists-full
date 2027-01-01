# -*- coding: utf-8 -*-
"""Nœud « Production PV » (op 983, autonome, sans port fluide).

Frontend de ``PV.ProductionElectriquePV.SolarSystem`` : chaîne pvlib complète
(position solaire, transposition Hay-Davies, température de cellule SAPM,
modèle de module Sandia, onduleur Sandia), câblage du générateur en chaînes
dimensionné dans la plage de tension de l'onduleur ou imposé puis VÉRIFIÉ.
Aucune corrélation n'est réimplémentée ici (invariant n°6 : PV → pvlib).

Météo, trois sources déclarées dans les résultats :

* **Ciel clair (pvlib)** — Ineichen-Perez, turbidité de Linke climatologique ;
  hors ligne et reproductible, mais **borne haute** (aucun nuage) ;
  température d'air et vent constants = hypothèses du cas ;
* **PVGIS TMY (réseau)** — année météo typique du Centre commun de recherche ;
* **Fichier CSV** — horaire, colonnes ``ghi, dni, dhi, temp_air, wind_speed``
  (``PV.ProductionElectriquePV.lire_meteo_csv`` : colonne manquante, trou ou
  pas non horaire refusés).

Valeurs par défaut des champs = **cas d'exemple** (Paris, plein sud, 38°,
module Canadian Solar CS5P-220M de la base Sandia, onduleur Fronius Primo 3,8
de la base CEC) : données de scénario, pas constantes du modèle.

Signaux publiés (installation entière) : ``annual_energy_kWh``,
``peak_power_kWc``, ``specific_yield_kWh_kWc``, ``P_ac_max_kW``,
``P_ac_rated_kW``, ``nb_modules``, ``modules_per_string``,
``strings_per_inverter``, ``nb_inverters``, ``dc_ac_ratio``,
``poa_irradiation_kWh_m2``, ``module_area_m2``.
"""
import functools

from PyqtSimulator.calc_conf import register_node, OP_NODE_PV_PRODUCTION
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt

from PV.ProductionElectriquePV import (MODULE_DEFAUT, ONDULEUR_DEFAUT, SolarSystem,
                                       lire_meteo_csv, meteo_ciel_clair)

METEO_CIEL_CLAIR = "Ciel clair (pvlib, borne haute)"
METEO_PVGIS = "PVGIS TMY (réseau)"
METEO_CSV = "Fichier CSV horaire"
METEOS = [METEO_CIEL_CLAIR, METEO_PVGIS, METEO_CSV]

TEMPERATURE_MODELS = ["open_rack_glass_glass", "close_mount_glass_glass",
                      "open_rack_glass_polymer", "insulated_back_glass_polymer"]


@functools.lru_cache(maxsize=8)
def _ciel_clair(latitude, longitude, altitude, timezone, annee, temp_air, wind_speed):
    """Une année de ciel clair coûte ~1 s : mémorisée par jeu de paramètres."""
    return meteo_ciel_clair(latitude, longitude, altitude, timezone, annee,
                            temp_air, wind_speed)


@register_node(OP_NODE_PV_PRODUCTION)
class CalcNode_PVProduction(CalcNode):
    MODEL_DEPENDENCIES = ['PV/ProductionElectriquePV.py']
    icon = "icons/pv_production.svg"
    op_code = OP_NODE_PV_PRODUCTION
    op_title = "Production PV"
    content_label_objname = "calc_node_pv_production"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 100, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 520
    CHOICES = [
        ("meteo", "Météo", METEOS, METEO_CIEL_CLAIR),
        ("tmodel", "Montage (modèle de température SAPM)", TEMPERATURE_MODELS,
         TEMPERATURE_MODELS[0]),
    ]
    FIELDS = [
        ("site", "Site", "Paris"),
        ("lat", "Latitude (°)", 48.8566),
        ("lon", "Longitude (°)", 2.3522),
        ("alt", "Altitude (m)", 34),
        ("tz", "Fuseau horaire (ex. Etc/GMT-1)", "Etc/GMT-1"),
        ("azimut", "Azimut (°, 180 = plein sud)", 180),
        ("tilt", "Inclinaison (°)", 38),
        ("module", "Module (base Sandia de pvlib)", MODULE_DEFAUT),
        ("inverter", "Onduleur (base CEC de pvlib)", ONDULEUR_DEFAUT),
        ("ns", "Modules en série par chaîne (0 = dimensionné)", 0),
        ("np", "Chaînes par onduleur (0 = dimensionné)", 0),
        ("ninv", "Nombre d'onduleurs", 1),
        ("tmin", "T ambiante minimale du site (°C, tension à vide)", -10),
        ("tcmax", "T de cellule maximale (°C, tension MPP)", 70),
        ("dcac", "Rapport DC/AC maximal (-)", 1.3),
        ("year", "Année (ciel clair)", 2023),
        ("tair", "T d'air constante (°C, ciel clair : hypothèse)", 15),
        ("wind", "Vent constant (m/s, ciel clair : hypothèse)", 2),
        ("csv", "Fichier météo CSV (chemin)", ""),
    ]
    FIELD_VISIBILITY = {
        "year": ("meteo", METEO_CIEL_CLAIR),
        "tair": ("meteo", METEO_CIEL_CLAIR),
        "wind": ("meteo", METEO_CIEL_CLAIR),
        "csv": ("meteo", METEO_CSV),
    }
    RESULTS = [
        ("energy", "Production annuelle (MWh/an)"),
        ("peak", "Puissance crête (kWc)"),
        ("yield", "Productible (kWh/kWc/an)"),
        ("wiring", "Câblage (série × chaînes × onduleurs)"),
        ("dcac_r", "Rapport DC/AC"),
        ("pmax", "Puissance AC maximale (kW)"),
        ("poa", "Irradiation dans le plan (kWh/m²/an)"),
        ("source", "Météo utilisée"),
    ]
    SIGNAL_LABELS = {
        "annual_energy_kWh": "Production annuelle (kWh/an)",
        "peak_power_kWc": "Puissance crête (kWc)",
        "specific_yield_kWh_kWc": "Productible (kWh/kWc/an)",
        "P_ac_max_kW": "Puissance AC maximale (kW)",
        "P_ac_rated_kW": "Puissance AC nominale des onduleurs (kW)",
        "nb_modules": "Nombre de modules",
        "modules_per_string": "Modules en série par chaîne",
        "strings_per_inverter": "Chaînes par onduleur",
        "nb_inverters": "Nombre d'onduleurs",
        "dc_ac_ratio": "Rapport DC/AC",
        "poa_irradiation_kWh_m2": "Irradiation dans le plan (kWh/m²/an)",
        "module_area_m2": "Surface de modules (m²)",
    }

    def initSettings(self):
        super().initSettings()
        self._model = None

    def _text(self, key, default=""):
        if hasattr(self, "content") and key in getattr(self.content, "edits", {}):
            self._params[key] = self.content.edits[key].text()
        return str(self.get_param_text(key, default)).strip()

    def _strict_num(self, key, default):
        """Nombre saisi ; saisie illisible = erreur (pas de repli sur 0)."""
        texte = self._text(key, default)
        try:
            return float(texte.replace(",", "."))
        except ValueError:
            raise ValueError("%s : valeur non numérique pour %r : %r"
                             % (self.op_title, key, texte))

    def _strict_int(self, key, default, minimum):
        valeur = self._strict_num(key, default)
        if valeur != int(valeur) or valeur < minimum:
            raise ValueError("%s : %r doit être un entier ≥ %d (lu : %r)."
                             % (self.op_title, key, minimum, valeur))
        return int(valeur)

    def _meteo(self, lat, lon, alt, tz, source):
        if source == METEO_CIEL_CLAIR:
            meteo = _ciel_clair(lat, lon, alt, tz,
                                self._strict_int("year", 2023, 1),
                                self._strict_num("tair", 15),
                                self._strict_num("wind", 2)).copy()
            return meteo, "ciel clair pvlib (borne haute, sans nuage)"
        if source == METEO_CSV:
            from PyqtSimulator.fichiers_joints import trouver
            chemin = trouver(getattr(self, "scene", None), self._text("csv", ""))
            if not chemin:
                raise ValueError("%s : météo « fichier CSV » sans chemin." % self.op_title)
            return lire_meteo_csv(chemin, timezone=tz), "CSV %s" % chemin
        if source == METEO_PVGIS:
            return None, "PVGIS TMY"
        raise ValueError("%s : source météo inconnue %r" % (self.op_title, source))

    def verifier_saisies(self):
        """Rien ici : `_strict_num` refuse déjà toute saisie illisible, sur les
        seuls champs utilisés, après avoir effacé le modèle périmé."""

    def evalImplementation(self):
        self._model = None       # pas de modèle périmé publié si le calcul échoue
        lat, lon = self._strict_num("lat", 48.8566), self._strict_num("lon", 2.3522)
        alt = self._strict_num("alt", 34)
        tz = self._text("tz", "Etc/GMT-1")
        source = self.choice("meteo", METEO_CIEL_CLAIR)
        s = SolarSystem(lat, lon, self._text("site", "Site"), alt, tz,
                        self._strict_num("azimut", 180), self._strict_num("tilt", 38))
        s.retrieve_module_inverter_data(
            module_name=self._text("module", MODULE_DEFAUT),
            inverter_name=self._text("inverter", ONDULEUR_DEFAUT),
            temperature_model=self.choice("tmodel", TEMPERATURE_MODELS[0]))
        ns, n_par = self._strict_int("ns", 0, 0), self._strict_int("np", 0, 0)
        s.modules_par_chaine = ns or None
        s.chaines_par_onduleur = n_par or None
        s.nb_onduleurs = self._strict_int("ninv", 1, 1)
        s.t_min_site = self._strict_num("tmin", -10)
        s.t_max_cellule = self._strict_num("tcmax", 70)
        s.ratio_dc_ac_max = self._strict_num("dcac", 1.3)
        meteo, libelle = self._meteo(lat, lon, alt, tz, source)
        if meteo is None:
            try:
                s.retrieve_weather_data()
            except Exception as exc:          # réseau, serveur, coordonnées hors PVGIS
                raise ValueError("%s : PVGIS injoignable ou refus (%s)."
                                 % (self.op_title, exc)) from exc
        else:
            s.weather = meteo
        s.calculate_solar_parameters()
        self._model = s                        # cible du bus de signaux
        self.show_result("energy", fmt(s.annual_energy_kWh / 1000, "%.2f"))
        self.show_result("peak", fmt(s.peak_power_kWc, "%.2f"))
        self.show_result("yield", fmt(s.specific_yield_kWh_kWc, "%.0f"))
        self.show_result("wiring", "%d × %d × %d" % (s.modules_per_string,
                                                     s.strings_per_inverter, s.nb_inverters))
        self.show_result("dcac_r", fmt(s.dc_ac_ratio, "%.2f"))
        self.show_result("pmax", fmt(s.P_ac_max_kW, "%.2f"))
        self.show_result("poa", fmt(s.poa_irradiation_kWh_m2, "%.0f"))
        self.show_result("source", libelle)
        self.value = None
        self.markDirty(False)
        self.markInvalid(False)
        return None
