# -*- coding: utf-8 -*-
"""Fichiers météo EPW de la FRANCE : une station par département.

Le catalogue (``donnees_epw_france/catalogue.csv``) liste 101 départements
(96 de métropole, Guadeloupe, Martinique, Guyane, La Réunion, Mayotte) et,
pour chacun, une station météorologique : nom, numéro WMO, latitude,
longitude, altitude, fuseau, période, source et adresse du fichier.

SOURCE DES FICHIERS : années météorologiques types « TMYx », période
2011-2025, Climate.OneBuilding.Org (L. K. Lawrie et D. B. Crawley,
« Development of Global Typical Meteorological Years (TMYx) »), établies à
partir des observations horaires NCEI ISD de la NOAA et du rayonnement de la
réanalyse ERA5.

LES FICHIERS SONT LIVRÉS DANS LE PAQUET (décision de Zoheir HADID du
28/12/2026) : ``donnees_epw_france/<fichier>.epw.xz``, un par station, contenu
identique à l'octet près à celui du site d'origine. Aucun réseau n'est
nécessaire. Leurs droits restent à Climate.OneBuilding (« Copyright
Climate.OneBuilding. All Rights Reserved », sans licence de redistribution
publiée) : ils ne relèvent PAS de la licence de la librairie, voir
``donnees_epw_france/SOURCE.txt`` ; :data:`MENTION` accompagne tout résultat.

Un fichier absent du paquet est pris dans le cache local
(``~/.energysystemmodels/meteo/epw_france``, ou le dossier nommé par la
variable d'environnement ``ESM_EPW_FRANCE_CACHE``), sinon téléchargé sur le
site d'origine puis gardé dans ce cache.

RÈGLE DE CHOIX DE LA STATION : la station située dans le département la plus
proche du chef-lieu (colonne ``distance_chef_lieu_km``) ; à défaut de station
dans le département, la plus proche du chef-lieu (colonne
``station_dans_departement`` = ``non`` : Hauts-de-Seine et Seine-Saint-Denis).
Deux exceptions : Bouches-du-Rhône (aéroport de Marseille-Provence plutôt
qu'un sémaphore en mer) et Haute-Corse (aéroport de Bastia-Poretta plutôt
qu'un cap). La station n'est pas le chef-lieu : son altitude est au catalogue.

PÉRIODE : « 2011-2025 » est la série TMYx la plus récente ; une station
ouverte ou équipée plus tard a moins d'années de mesure (colonnes
``periode_observee`` et ``nb_annees``, lues dans le fichier : de 7 à 15 ans).

La lecture passe par :func:`Building.meteo.lire_meteo_epw` (``pvlib``) :
aucun lecteur EPW n'est recodé ici.
"""
import csv
import gzip
import io
import lzma
import os
import tempfile
import zipfile

#: Mention à porter par tout résultat tiré de ces fichiers.
MENTION = ("Météo : année type TMYx 2011-2025, Climate.OneBuilding.Org "
           "(Lawrie & Crawley), d'après NCEI ISD (NOAA) et ERA5.")

DOSSIER_DONNEES = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "donnees_epw_france")
CATALOGUE = os.path.join(DOSSIER_DONNEES, "catalogue.csv")

#: Variable d'environnement qui impose le dossier de cache.
VARIABLE_CACHE = "ESM_EPW_FRANCE_CACHE"

#: Extensions reconnues d'un fichier EPW, dans l'ordre de recherche.
EXTENSIONS = (".epw.gz", ".epw.xz", ".epw")

_stations = None


def stations():
    """Les stations du catalogue (liste de dictionnaires, ordre des
    départements). Clés : ``departement``, ``nom_departement``, ``chef_lieu``,
    ``station``, ``wmo``, ``latitude``, ``longitude``, ``altitude_m``,
    ``fuseau_h``, ``periode`` (celle de la série TMYx), ``periode_observee``
    et ``nb_annees`` (celles des mesures de la station, lues dans le fichier),
    ``source``, ``station_dans_departement``,
    ``distance_chef_lieu_km``, ``fichier``, ``url``, ``libelle``."""
    global _stations
    if _stations is None:
        lues = []
        with open(CATALOGUE, newline="", encoding="utf-8") as f:
            for ligne in csv.DictReader(f, delimiter=";"):
                for cle in ("latitude", "longitude", "altitude_m", "fuseau_h",
                            "distance_chef_lieu_km"):
                    ligne[cle] = float(ligne[cle])
                ligne["nb_annees"] = int(ligne["nb_annees"])
                ligne["station_dans_departement"] = (
                    ligne["station_dans_departement"] == "oui")
                ligne["libelle"] = "%s %s - %s (WMO %s, %.0f m)" % (
                    ligne["departement"], ligne["nom_departement"],
                    ligne["station"], ligne["wmo"], ligne["altitude_m"])
                lues.append(ligne)
        _stations = lues
    return [dict(s) for s in _stations]


def libelles():
    """Libellés des stations, pour une liste déroulante
    (« 69 Rhône - Lyon-Bron AP (WMO 074800, 198 m) »)."""
    return [s["libelle"] for s in stations()]


def station(cle):
    """La station désignée par ``cle`` : code de département (``'69'``,
    ``'2A'``, ``'974'``), libellé de :func:`libelles`, ou numéro WMO (la
    première du catalogue si plusieurs départements la partagent)."""
    texte = str(cle).strip()
    toutes = stations()
    for champ in ("libelle", "departement", "wmo"):
        for s in toutes:
            if s[champ] == texte or (champ == "departement"
                                     and s[champ] == texte.zfill(2)):
                return s
    raise KeyError("station EPW inconnue : %r (code de département, libellé "
                   "ou numéro WMO du catalogue)" % cle)


def dossier_cache(creer=True):
    """Dossier de cache des fichiers téléchargés : celui que nomme la
    variable d'environnement ``ESM_EPW_FRANCE_CACHE`` si elle est définie
    (serveur, dossier déjà rempli), sinon
    ``~/.energysystemmodels/meteo/epw_france`` ; le dossier temporaire du
    système si le dossier personnel n'est pas inscriptible.
    ``creer=False`` : rend le chemin sans rien créer (simple consultation)."""
    impose = os.environ.get(VARIABLE_CACHE, "").strip()
    if impose:
        if creer:
            os.makedirs(impose, exist_ok=True)
        return impose
    personnel = os.path.join(os.path.expanduser("~"), ".energysystemmodels",
                             "meteo", "epw_france")
    if not creer:
        return personnel
    try:
        os.makedirs(personnel, exist_ok=True)
        if not os.access(personnel, os.W_OK):
            raise OSError("dossier non inscriptible")
        return personnel
    except OSError:
        secours = os.path.join(tempfile.gettempdir(), "energysystemmodels",
                               "meteo", "epw_france")
        os.makedirs(secours, exist_ok=True)
        return secours


def _dossiers_de_lecture():
    """Dossiers où chercher un fichier déjà présent, sans rien créer."""
    dossiers = [DOSSIER_DONNEES, dossier_cache(creer=False)]
    if not os.environ.get(VARIABLE_CACHE, "").strip():
        dossiers.append(os.path.join(tempfile.gettempdir(),
                                     "energysystemmodels", "meteo",
                                     "epw_france"))
    return dossiers


def _present(dossier, fichier):
    for extension in EXTENSIONS:
        chemin = os.path.join(dossier, fichier + extension)
        if os.path.isfile(chemin):
            return chemin
    return None


def chemin_local(cle):
    """Chemin du fichier de la station s'il est DÉJÀ sur la machine (dossier
    de données du paquet, puis cache), sinon ``None``. Jamais de réseau."""
    fichier = station(cle)["fichier"]
    for dossier in _dossiers_de_lecture():
        chemin = _present(dossier, fichier)
        if chemin:
            return chemin
    return None


def stations_disponibles():
    """Les stations dont le fichier est déjà sur la machine (sans réseau)."""
    return [s for s in stations() if chemin_local(s["departement"])]


def _telecharger_archive(url):
    """Octets de l'archive du site d'origine (réseau)."""
    from urllib.request import Request, urlopen
    requete = Request(url, headers={"User-Agent": "energysystemmodels"})
    with urlopen(requete, timeout=120) as reponse:
        return reponse.read()


def telecharger_station(cle, telecharger=None):
    """Télécharge l'archive de la station sur le site d'origine, en sort le
    fichier ``.epw`` SANS le modifier et l'écrit compressé dans le cache.
    ``telecharger(url)`` remplace l'accès réseau (tests) et rend les octets de
    l'archive. Rend le chemin écrit."""
    s = station(cle)
    octets = (telecharger or _telecharger_archive)(s["url"])
    with zipfile.ZipFile(io.BytesIO(octets)) as archive:
        membres = [m for m in archive.namelist()
                   if m.lower().endswith(".epw")]
        if len(membres) != 1:
            raise ValueError("archive %s : un fichier .epw attendu, %d trouvé(s)"
                             % (s["fichier"], len(membres)))
        contenu = archive.read(membres[0])
    chemin = os.path.join(dossier_cache(), s["fichier"] + ".epw.gz")
    provisoire = chemin + ".partiel"
    with gzip.open(provisoire, "wb", compresslevel=9) as f:
        f.write(contenu)
    os.replace(provisoire, chemin)
    return chemin


def chemin_station(cle, telecharger=True):
    """Chemin du fichier EPW de la station : dossier de données du paquet,
    sinon cache local, sinon téléchargement (``telecharger=False`` l'interdit
    et lève ``FileNotFoundError``)."""
    chemin = chemin_local(cle)
    if chemin:
        return chemin
    if not telecharger:
        s = station(cle)
        raise FileNotFoundError(
            "fichier EPW de la station %s absent de la machine (ni dans le "
            "paquet, ni dans le cache %s)"
            % (s["libelle"], dossier_cache(creer=False)))
    return telecharger_station(cle)


def ouvrir_epw(chemin):
    """Ouvre en TEXTE un fichier EPW, compressé (``.gz``, ``.xz``) ou non."""
    nom = str(chemin).lower()
    if nom.endswith(".gz"):
        return gzip.open(chemin, "rt", encoding="latin-1", newline="")
    if nom.endswith(".xz"):
        return lzma.open(chemin, "rt", encoding="latin-1", newline="")
    return open(chemin, "r", encoding="latin-1", newline="")


def contenu_station(cle, telecharger=True):
    """Texte complet du fichier EPW de la station (8 lignes d'en-tête puis
    une ligne par heure)."""
    with ouvrir_epw(chemin_station(cle, telecharger)) as f:
        return f.read()


def lire_epw(chemin):
    """``(donnees horaires, site)`` d'un fichier EPW quelconque, compressé ou
    non, par :func:`Building.meteo.lire_meteo_epw` (``pvlib``)."""
    from Building.meteo import lire_meteo_epw
    with ouvrir_epw(chemin) as f:
        return lire_meteo_epw(io.StringIO(f.read()))


def lire_station(cle, telecharger=True):
    """``(donnees horaires, site)`` de la station : ``DataFrame`` de 8 760
    heures (colonnes ``pvlib`` : ``temp_air`` °C, ``relative_humidity`` %,
    ``ghi``, ``dni``, ``dhi`` W/m², ``wind_speed`` m/s...) et dictionnaire du
    site (``latitude``, ``longitude``, ``altitude``, ``TZ``, ``WMO_code``)."""
    return lire_epw(chemin_station(cle, telecharger))


def meteo_station(cle, telecharger=True):
    """La :class:`Building.meteo.MeteoHoraire` de la station (à passer telle
    quelle à ``Building.avant_projet.simuler``)."""
    from Building.meteo import MeteoHoraire
    s = station(cle)
    donnees, site = lire_station(cle, telecharger)
    return MeteoHoraire(donnees, site, "%s (WMO %s), TMYx %s" % (
        s["station"], s["wmo"], s["periode"]))


def annee_horaire(donnees):
    """Séries de l'année (listes de 8 760 nombres, ordre du fichier : 1er
    janvier 0-1 h en tête) tirées des ``donnees`` d'un EPW : température
    extérieure (°C), rayonnements global horizontal, direct normal, diffus
    horizontal et infrarouge du ciel (W/m²), humidité relative (%) et vitesse
    du vent (m/s). Le 29 février d'un fichier de 8 784 heures est retiré.
    Aucune valeur n'est modifiée."""
    if len(donnees) == 8784:
        donnees = donnees[~((donnees.index.month == 2)
                            & (donnees.index.day == 29))]
    return {
        "t_horaire_C": [float(v) for v in donnees["temp_air"]],
        "ghi_horaire_W_m2": [float(v) for v in donnees["ghi"]],
        "dni_horaire_W_m2": [float(v) for v in donnees["dni"]],
        "dhi_horaire_W_m2": [float(v) for v in donnees["dhi"]],
        "infrarouge_ciel_horaire_W_m2":
            [float(v) for v in donnees["ghi_infrared"]],
        "humidite_relative_horaire_pct":
            [float(v) for v in donnees["relative_humidity"]],
        "vitesse_vent_horaire_m_s": [float(v) for v in donnees["wind_speed"]],
    }
