# -*- coding: utf-8 -*-
"""Nœud « Température extérieure » : un SIGNAL de température, quatre sources.

Il publie, par le bus de signaux :

* ``t_horaire_C`` : l'**année horaire** (8 760 valeurs, °C), à relier à
  l'entrée ``t_ext_horaire_C`` du nœud « Volume de bâtiment » (op 995) pour
  une simulation annuelle ;
* ``t_ext_C`` : la température de l'heure choisie (champ « heure »), à relier
  à ``t_ext_C`` de n'importe quel nœud ;
* ``t_moyenne_C``, ``t_min_C``, ``t_max_C``, ``dju_chauffage_calcule`` ;
* source « Fichier EPW » seulement, années horaires lues dans le fichier :
  ``ghi_horaire_W_m2`` (rayonnement global horizontal), ``dni_horaire_W_m2``
  (direct normal), ``dhi_horaire_W_m2`` (diffus horizontal),
  ``infrarouge_ciel_horaire_W_m2``, ``humidite_relative_horaire_pct``,
  ``vitesse_vent_horaire_m_s`` ; les mêmes grandeurs à l'heure publiée
  (``ghi_W_m2``, ``dni_W_m2``, ``dhi_W_m2``, ``humidite_relative_pct``,
  ``vitesse_vent_m_s``) ; le site (``latitude_deg``, ``longitude_deg``,
  ``altitude_m``, ``fuseau_h``).

LE NŒUD MÉTÉO EST LA SEULE PORTE D'ENTRÉE DE LA MÉTÉO (2026-12-25). En source
« Fichier EPW », son modèle porte aussi ``meteo_horaire`` : la météo COMPLÈTE
du fichier (``Building.meteo.MeteoHoraire`` : tableau horaire daté + site).
Un nœud « Volume de bâtiment » (op 995) relié par signal — la liaison
``t_horaire_C`` → ``t_ext_horaire_C`` suffit — la reçoit avec ce signal et
n'ouvre alors aucun fichier météo lui-même.

Option « Heure publiée » : l'heure saisie (défaut, comme avant) ou l'horloge
de la scène, pour publier la météo de l'heure courante en simulation
temporelle.

Quatre sources, au choix (les API de la bibliothèque) :

1. **Profil horaire fictif** — ``Building.meteo.TemperatureExterieure`` :
   année synthétique calée sur Tmin/Tmax d'hiver et d'été et, en option, sur
   les DJU de la région. Hors ligne, reproductible ;
2. **Historique Meteociel** — année horaire observée d'une station
   (``MeteoCiel``), téléchargée en tâche de fond puis gardée en cache
   (``~/.energysystemmodels/meteo``) ; une année trouée de plus de 10 % est
   refusée, pas complétée ;
3. **Temps réel** — OpenWeatherMap (latitude, longitude) : une valeur
   instantanée seulement, pas d'année horaire ;
4. **Fichier EPW** (option, 2026-12-25) — une station du catalogue de France
   (``Building.epw_france`` : une par département, année type TMYx
   2011-2025), ou un fichier EPW personnel dont le chemin est saisi (il a
   alors priorité). Les fichiers des stations sont livrés avec la librairie :
   aucun réseau. S'il en manque un, il est pris dans le cache, sinon
   téléchargé en tâche de fond sur le site d'origine.

Le nœud 180 « Météo » (air humide temps réel avec débit d'air) reste
disponible tel quel.
"""

import os
import threading

from PyqtSimulator.calc_conf import register_node, OP_NODE_OUTDOOR_TEMPERATURE
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fmt

from Building.meteo import (
    HEURES_AN, BASE_CHAUFFAGE, TemperatureExterieure, serie_meteociel,
    temperature_temps_reel)
from Building import epw_france
from Building.meteo import MeteoHoraire, chemin_annee_essai
from PyqtSimulator.nodes.signal_bus import scene_time, scene_time_hold


class SignalTemperature:
    """Grandeurs publiées par le nœud (modèle exposé au bus de signaux)."""

    def __init__(self, source, serie=None, t_ext_C=None, heure=0):
        self.source = source
        self.heure = heure
        self.t_horaire_C = serie
        self.t_ext_C = t_ext_C
        self.t_moyenne_C = None
        self.t_min_C = None
        self.t_max_C = None
        self.dju_chauffage_calcule = None
        self.heures_interpolees = None
        # source « Fichier EPW » seulement (None pour les autres sources)
        self.ghi_horaire_W_m2 = None
        self.dni_horaire_W_m2 = None
        self.dhi_horaire_W_m2 = None
        self.infrarouge_ciel_horaire_W_m2 = None
        self.humidite_relative_horaire_pct = None
        self.vitesse_vent_horaire_m_s = None
        self.ghi_W_m2 = None
        self.dni_W_m2 = None
        self.dhi_W_m2 = None
        self.humidite_relative_pct = None
        self.vitesse_vent_m_s = None
        self.latitude_deg = None
        self.longitude_deg = None
        self.altitude_m = None
        self.fuseau_h = None
        #: meteo COMPLETE du fichier (Building.meteo.MeteoHoraire), recue par
        #: le batiment relie ; hors du bus de signaux (ni scalaire ni serie)
        self.meteo_horaire = None
        if serie is not None:
            self.t_ext_C = serie[heure]
            self.t_moyenne_C = sum(serie) / len(serie)
            self.t_min_C = min(serie)
            self.t_max_C = max(serie)
            # DJU base 18 degC, convention de Building.meteo (heures / 24)
            self.dju_chauffage_calcule = sum(
                max(0.0, BASE_CHAUFFAGE - t) for t in serie) / 24.0

    #: series de l'annee -> valeur de l'heure publiee
    _A_L_HEURE = (("ghi_horaire_W_m2", "ghi_W_m2"),
                  ("dni_horaire_W_m2", "dni_W_m2"),
                  ("dhi_horaire_W_m2", "dhi_W_m2"),
                  ("humidite_relative_horaire_pct", "humidite_relative_pct"),
                  ("vitesse_vent_horaire_m_s", "vitesse_vent_m_s"))

    def recevoir_meteo(self, meteo, series):
        """Pose la météo complète, ses séries et les valeurs de l'heure."""
        self.meteo_horaire = meteo
        for cle, serie in series.items():
            if cle != "t_horaire_C":
                setattr(self, cle, serie)
        for annee, instant in self._A_L_HEURE:
            setattr(self, instant, getattr(self, annee)[self.heure])
        self.latitude_deg = meteo.latitude_deg
        self.longitude_deg = meteo.longitude_deg
        self.altitude_m = meteo.altitude_m
        self.fuseau_h = meteo.fuseau_h


@register_node(OP_NODE_OUTDOOR_TEMPERATURE)
class CalcNode_OutdoorTemperature(CalcNode):
    icon = "icons/temperature_exterieure.svg"
    op_code = OP_NODE_OUTDOOR_TEMPERATURE
    op_title = "Température extérieure"
    content_label_objname = "calc_node_outdoor_temperature"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 100, 0, 0)
    INPUTS = []
    OUTPUTS = []

    SOURCE_FICTIF = "Profil horaire fictif (Tmin/Tmax/DJU)"
    SOURCE_METEOCIEL = "Historique Meteociel (année observée)"
    SOURCE_TEMPS_REEL = "Temps réel (OpenWeatherMap)"
    SOURCE_EPW = "Fichier EPW (station de France ou fichier personnel)"
    HEURE_SAISIE = "Heure saisie (champ « heure »)"
    HEURE_HORLOGE = "Horloge de la scène (simulation temporelle)"
    #: annee FABRIQUEE livree avec la librairie : exemple sans reseau
    ANNEE_ESSAI = "Essai - année fabriquée, aucune mesure (sans réseau)"
    STATIONS_EPW = epw_france.libelles() + [ANNEE_ESSAI]
    STATION_EPW_DEFAUT = epw_france.station("69")["libelle"]
    CHOICES = [
        ("source", "Source", [SOURCE_FICTIF, SOURCE_METEOCIEL, SOURCE_TEMPS_REEL,
                              SOURCE_EPW],
         SOURCE_FICTIF),
        ("epw_station", "Fichier EPW : station (une par département)",
         STATIONS_EPW, STATION_EPW_DEFAUT),
        # option : suivre l'horloge de la scene en simulation temporelle
        ("heure_publiee", "Heure publiée", [HEURE_SAISIE, HEURE_HORLOGE],
         HEURE_SAISIE),
    ]
    CHOICE_VISIBILITY = {"epw_station": ("source", SOURCE_EPW)}

    FIELDS = [
        ("heure", "Heure publiée en t_ext_C (0 = 1er janvier 0 h)", 0.0),
        # profil fictif (valeurs de scenario : Lyon)
        ("tminh", "Fictif : Tmin d'hiver (°C)", -8.0),
        ("tmaxh", "Fictif : Tmax d'hiver (°C)", 12.0),
        ("tmine", "Fictif : Tmin d'été (°C)", 15.0),
        ("tmaxe", "Fictif : Tmax d'été (°C)", 36.0),
        ("dju", "Fictif : DJU de chauffage base 18 (0 = non calé)", 0.0),
        ("graine", "Fictif : graine de variabilité", 20261128.0),
        # historique Meteociel
        ("station", "Meteociel : code station", 7481.0),
        ("annee", "Meteociel : année", 2023.0),
        # temps reel
        ("lat", "Temps réel : latitude", 48.861341),
        ("lon", "Temps réel : longitude", 2.337405),
        # fichier EPW : chemin facultatif, prioritaire sur la station
        ("epw_fichier", "Fichier EPW : chemin d'un fichier personnel "
                        "(vide = station choisie)", ""),
    ]
    FIELD_VISIBILITY = {"epw_fichier": ("source", SOURCE_EPW)}

    RESULTS = [
        ("text", "Température publiée t_ext_C (°C)"),
        ("tmoy", "Moyenne annuelle (°C)"),
        ("tmin", "Minimum (°C)"),
        ("tmax", "Maximum (°C)"),
        ("dju", "DJU de chauffage base 18 (K·j)"),
        ("etat", "État"),
    ]

    SIGNAL_LABELS = {
        "t_horaire_C": "Année horaire de température extérieure (°C, 8 760 h)",
        "t_ext_C": "Température extérieure à l'heure choisie (°C)",
        "t_moyenne_C": "Température moyenne annuelle (°C)",
        "t_min_C": "Température minimale (°C)",
        "t_max_C": "Température maximale (°C)",
        "dju_chauffage_calcule": "DJU de chauffage base 18 (K·j)",
        "ghi_horaire_W_m2": "Fichier EPW : année horaire de rayonnement "
                            "global horizontal (W/m², 8 760 h)",
        "humidite_relative_horaire_pct": "Fichier EPW : année horaire "
                                         "d'humidité relative (%, 8 760 h)",
        "vitesse_vent_horaire_m_s": "Fichier EPW : année horaire de vitesse "
                                    "du vent (m/s, 8 760 h)",
        "dni_horaire_W_m2": "Fichier EPW : année horaire de rayonnement "
                            "direct normal (W/m², 8 760 h)",
        "dhi_horaire_W_m2": "Fichier EPW : année horaire de rayonnement "
                            "diffus horizontal (W/m², 8 760 h)",
        "infrarouge_ciel_horaire_W_m2": "Fichier EPW : année horaire de "
                                        "rayonnement infrarouge du ciel "
                                        "(W/m², 8 760 h)",
        "ghi_W_m2": "Fichier EPW : rayonnement global horizontal à l'heure "
                    "publiée (W/m²)",
        "dni_W_m2": "Fichier EPW : rayonnement direct normal à l'heure "
                    "publiée (W/m²)",
        "dhi_W_m2": "Fichier EPW : rayonnement diffus horizontal à l'heure "
                    "publiée (W/m²)",
        "humidite_relative_pct": "Fichier EPW : humidité relative à l'heure "
                                 "publiée (%)",
        "vitesse_vent_m_s": "Fichier EPW : vitesse du vent à l'heure publiée "
                            "(m/s)",
        "latitude_deg": "Fichier EPW : latitude du site (°)",
        "longitude_deg": "Fichier EPW : longitude du site (°)",
        "altitude_m": "Fichier EPW : altitude du site (m)",
        "fuseau_h": "Fichier EPW : fuseau horaire du site (h)",
    }
    SIGNAL_OUTPUT_KEYS = tuple(SIGNAL_LABELS)

    #: Séries Meteociel déjà obtenues dans la session : {(station, annee): serie}
    _series_meteociel = {}
    _telechargements = set()
    #: Fichiers EPW deja lus dans la session : {(chemin, mtime): (meteo, series)}
    _annees_epw = {}

    #: le batiment relie par signal recoit la meteo complete de ce noeud
    PUBLIE_METEO_HORAIRE = True

    def meteo_horaire_a_jour(self):
        """Météo complète (``MeteoHoraire``) pour un nœud relié, ou ``None``.

        En source « Fichier EPW », le nœud est RECALCULÉ d'abord : un réglage
        tout juste modifié est pris en compte même si le nœud n'a pas encore
        été réévalué (la lecture du fichier est gardée en mémoire). Les autres
        sources ne portent pas de rayonnement : rien à transmettre, et aucun
        accès réseau n'est déclenché ici."""
        if self.choice("source", self.SOURCE_FICTIF) != self.SOURCE_EPW:
            return None
        try:
            self.evalImplementation()
        except Exception:
            return None
        return getattr(getattr(self, "_model", None), "meteo_horaire", None)

    def suit_l_horloge(self):
        """Vrai si l'heure publiée suit l'horloge de la scène (option)."""
        return self.choice("heure_publiee",
                           self.HEURE_SAISIE) == self.HEURE_HORLOGE

    def _heure(self):
        h = int(self.num("heure", 0.0))
        if self.suit_l_horloge():
            scene = getattr(self, "scene", None)
            t = scene_time(scene)
            if t is not None:
                # « backward » : l'horloge publiee est la FIN du pas en cours
                arriere = scene_time_hold(scene) == "backward" and t > 0
                # l'annee se repete : une simulation longue reboucle
                h = int((t - 1e-6 if arriere else t) // 3600) % HEURES_AN
        return min(max(h, 0), HEURES_AN - 1)

    def evalImplementation(self):
        source = self.choice("source", self.SOURCE_FICTIF)
        heure = self._heure()
        etat = "ok"
        if source == self.SOURCE_METEOCIEL:
            modele, etat = self._meteociel(heure)
        elif source == self.SOURCE_EPW:
            modele, etat = self._epw(heure)
        elif source == self.SOURCE_TEMPS_REEL:
            try:
                t = temperature_temps_reel(self.num("lat", 48.861341),
                                           self.num("lon", 2.337405))
                modele = SignalTemperature(source, t_ext_C=t, heure=heure)
                etat = "valeur instantanée (pas d'année horaire)"
            except Exception as exc:
                modele = SignalTemperature(source, heure=heure)
                etat = "API temps réel indisponible : %s" % str(exc)[:60]
        else:
            dju = self.num("dju", 0.0)
            profil = TemperatureExterieure(
                t_min_hiver_C=self.num("tminh", -8.0),
                t_max_hiver_C=self.num("tmaxh", 12.0),
                t_min_ete_C=self.num("tmine", 15.0),
                t_max_ete_C=self.num("tmaxe", 36.0),
                dju_chauffage=dju if dju > 0 else None,
                graine=int(self.num("graine", 20261128.0)))
            modele = SignalTemperature(source, profil.t_horaire_C, heure=heure)
            if profil.avertissements:
                etat = profil.avertissements[0][:80]

        self._model = modele
        self.show_result("text", fmt(modele.t_ext_C, "%.2f"))
        self.show_result("tmoy", fmt(modele.t_moyenne_C, "%.2f"))
        self.show_result("tmin", fmt(modele.t_min_C, "%.2f"))
        self.show_result("tmax", fmt(modele.t_max_C, "%.2f"))
        self.show_result("dju", fmt(modele.dju_chauffage_calcule, "%.0f"))
        self.show_result("etat", etat)
        self.value = []
        return self.value

    # ------------------------------------------------------------------ #
    def _meteociel(self, heure):
        """Série en mémoire, en cache disque, ou téléchargée en tâche de fond."""
        station = str(int(self.num("station", 7481.0)))
        annee = int(self.num("annee", 2023.0))
        cle = (station, annee)
        source = self.SOURCE_METEOCIEL
        serie = self._series_meteociel.get(cle)
        if serie is None:
            try:     # cache disque seulement, sans reseau
                serie, interpolees = serie_meteociel(
                    station, annee, telecharger=_pas_de_reseau)
                self._series_meteociel[cle] = serie
            except _CacheAbsent:
                serie = None
            except Exception as exc:
                return SignalTemperature(source, heure=heure), (
                    "historique refusé : %s" % str(exc)[:70])
        if serie is not None:
            return SignalTemperature(source, serie, heure=heure), (
                "station %s, %d" % (station, annee))
        if cle not in self._telechargements:
            self._telechargements.add(cle)
            threading.Thread(target=self._telecharger, args=(cle,),
                             daemon=True).start()
        return SignalTemperature(source, heure=heure), (
            "téléchargement Meteociel %s %d en cours (365 jours)…" % cle)

    def _epw(self, heure):
        """Fichier personnel s'il est saisi, sinon la station choisie (sur la
        machine, ou téléchargée en tâche de fond)."""
        source = self.SOURCE_EPW
        vide = SignalTemperature(source, heure=heure)
        saisi = str(self.get_param_text("epw_fichier", "")).strip().strip('"')
        if saisi:
            chemin = os.path.expanduser(saisi)
            if not os.path.isfile(chemin):
                return vide, "fichier EPW introuvable : %s" % saisi[-60:]
            origine = "fichier personnel"
        else:
            libelle = self.choice("epw_station", self.STATION_EPW_DEFAUT)
        if not saisi and libelle == self.ANNEE_ESSAI:
            chemin = chemin_annee_essai()
            origine = "année d'essai fabriquée (aucune mesure)"
        elif not saisi:
            try:
                station = epw_france.station(libelle)
            except KeyError:
                return vide, "station EPW inconnue : %s" % str(libelle)[:60]
            chemin = epw_france.chemin_local(station["departement"])
            if chemin is None:
                cle = ("epw", station["departement"])
                if cle in self._echecs_epw:
                    return vide, ("téléchargement EPW impossible : %s"
                                  % self._echecs_epw[cle][:60])
                if cle not in self._telechargements:
                    self._telechargements.add(cle)
                    threading.Thread(target=self._telecharger_epw,
                                     args=(cle,), daemon=True).start()
                return vide, ("téléchargement du fichier EPW %s en cours…"
                              % station["station"])
            origine = "%s (WMO %s), TMYx %s" % (
                station["station"], station["wmo"], station["periode"])
        try:
            cle = (chemin, os.path.getmtime(chemin))
            if cle not in self._annees_epw:
                donnees, site = epw_france.lire_epw(chemin)
                self._annees_epw[cle] = (
                    MeteoHoraire(donnees, site, origine),
                    epw_france.annee_horaire(donnees))
            meteo, series = self._annees_epw[cle]
        except Exception as exc:
            return vide, "fichier EPW illisible : %s" % str(exc)[:60]
        modele = SignalTemperature(source, series["t_horaire_C"], heure=heure)
        modele.recevoir_meteo(meteo, series)
        return modele, "%s ; lat %.2f, lon %.2f, %.0f m" % (
            origine, meteo.latitude_deg, meteo.longitude_deg,
            meteo.altitude_m)

    #: Téléchargements EPW échoués dans la session : {cle: message}
    _echecs_epw = {}

    def _telecharger_epw(self, cle):
        try:
            epw_france.telecharger_station(cle[1])
        except Exception as exc:
            self._echecs_epw[cle] = str(exc) or type(exc).__name__
        finally:
            self._telechargements.discard(cle)

    def _telecharger(self, cle):
        station, annee = cle
        try:
            serie, _ = serie_meteociel(station, annee)
            self._series_meteociel[cle] = serie
        except Exception:
            pass
        finally:
            self._telechargements.discard(cle)


class _CacheAbsent(LookupError):
    pass


def _pas_de_reseau(code_station, annee):
    raise _CacheAbsent("serie %s %d absente du cache" % (code_station, annee))
