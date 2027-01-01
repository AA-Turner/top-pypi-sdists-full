import functools
import math
import warnings

import pvlib
import numpy as np
import pandas as pd
# matplotlib.pyplot n'est importé que dans les fonctions de tracé : le calcul
# reste headless (invariant n°5 ; le nœud PyqtSimulator « Production PV »,
# op 983, importe ce module dans le chemin de calcul).

#: Colonnes météo exigées par `calculate_solar_parameters` (noms pvlib).
COLONNES_METEO = ('ghi', 'dni', 'dhi', 'temp_air', 'wind_speed')


@functools.lru_cache(maxsize=None)
def _base_sam(nom):
    """Base SAM livrée avec pvlib (lue une fois par processus : plusieurs
    secondes de lecture CSV par appel sinon)."""
    return pvlib.pvsystem.retrieve_sam(nom)


def meteo_ciel_clair(latitude, longitude, altitude, timezone, annee,
                     temp_air, wind_speed):
    """Année horaire de CIEL CLAIR produite par pvlib (modèle Ineichen-Perez,
    turbidité de Linke climatologique livrée avec pvlib).

    Borne haute : aucun nuage de l'année, donc une production SUPÉRIEURE à
    celle d'une année réelle. `temp_air` (°C) et `wind_speed` (m/s) sont
    constants sur l'année et sans défaut : ce sont des hypothèses du cas, que
    l'appelant pose et déclare."""
    if temp_air is None or wind_speed is None:
        raise ValueError("meteo_ciel_clair : temp_air et wind_speed sont des "
                         "hypothèses du cas, sans valeur par défaut.")
    lieu = pvlib.location.Location(latitude, longitude, timezone, altitude)
    index = pd.date_range('%d-01-01' % int(annee), '%d-12-31 23:00' % int(annee),
                          freq='h', tz=timezone)
    meteo = lieu.get_clearsky(index)
    meteo['temp_air'] = float(temp_air)
    meteo['wind_speed'] = float(wind_speed)
    meteo.index.name = 'utc_time'
    return meteo


def lire_meteo_csv(chemin, timezone=None):
    """Météo horaire lue dans un CSV : première colonne = horodatage, colonnes
    `ghi`, `dni`, `dhi` (W/m²), `temp_air` (°C), `wind_speed` (m/s).

    Une colonne manquante ou une valeur non numérique lève une erreur : rien
    n'est complété en silence. Un horodatage sans fuseau est localisé dans
    `timezone` (exigé dans ce cas)."""
    meteo = pd.read_csv(chemin, index_col=0, parse_dates=True)
    manquantes = [c for c in COLONNES_METEO if c not in meteo.columns]
    if manquantes:
        raise ValueError("lire_meteo_csv : colonne(s) %s absente(s) de %s "
                         "(attendues : %s)." % (", ".join(manquantes), chemin,
                                                ", ".join(COLONNES_METEO)))
    if not isinstance(meteo.index, pd.DatetimeIndex):
        meteo.index = pd.to_datetime(meteo.index, utc=True)
    meteo = meteo[list(COLONNES_METEO)].apply(pd.to_numeric, errors='coerce')
    trous = int(meteo.isna().sum().sum())
    if trous:
        raise ValueError("lire_meteo_csv : %d valeur(s) vide(s) ou non "
                         "numérique(s) dans %s." % (trous, chemin))
    pas = pd.Series(meteo.index).diff().dropna().unique()
    if len(meteo) < 2 or len(pas) != 1 or pas[0] != pd.Timedelta(hours=1):
        raise ValueError("lire_meteo_csv : pas de temps non horaire ou "
                         "irrégulier dans %s ; les énergies annuelles sont des "
                         "sommes de puissances horaires." % chemin)
    if meteo.index.tz is None:
        if not timezone:
            raise ValueError("lire_meteo_csv : horodatage sans fuseau dans %s, "
                             "préciser `timezone`." % chemin)
        meteo.index = meteo.index.tz_localize(timezone)
    meteo.index.name = 'utc_time'
    return meteo

#: Onduleur par défaut : onduleur de CHAÎNE (Paco 3,8 kW, Vdcmax 800 V, MPPT
#: 100-800 V), compatible avec le module par défaut. L'ancien défaut, un
#: micro-onduleur de Vdcmax 50 V, ne pouvait pas recevoir ce module de
#: 96 cellules (Voc 59,3 V, 66,9 V à -10 °C) : couple électriquement faux.
ONDULEUR_DEFAUT = 'Fronius_International_GmbH__Fronius_Primo_3_8_1_208_240__240V_'
MODULE_DEFAUT = 'Canadian_Solar_CS5P_220M___2009_'

class SolarSystem:
    """Installation PV sur un site : ensoleillement du plan, production
    (pvlib : position du soleil, modèle de ciel, SAPM / CEC), câblage.

    VALIDATION (partielle)
    ----------------------
    Kalogirou, *Solar Energy Engineering* 2e éd. (2014), Example 2.7 p. 69,
    éq. 2.18 (``kalogirou_2014``) : angle d'incidence d'un plan incliné à
    45°, 10° à l'ouest du sud, 35° N, 16 juin 14 h solaire : 39,729° pour
    39,72° publié ; composante directe = DNI·cos θ
    (test/PV/test_solar_system_aoi_kalogirou_2_7.py). Modèle de ciel diffus
    et production : délégués à pvlib, sans exemple publié rejoué ici.
    """

    def __init__(self, latitude, longitude, name, altitude, timezone, azimut, inclinaison):
        self.latitude = latitude
        self.longitude = longitude
        self.name = name
        self.altitude = altitude
        self.timezone = timezone
        self.azimut = azimut
        self.inclinaison = inclinaison
        self.weather = None
        self.module = None
        self.inverter = None
        self.temperature_model_parameters = None
        self.system = None
        self.solpos = None
        self.dni_extra = None
        self.airmass = None
        self.pressure = None
        self.am_abs = None
        self.aoi = None
        self.total_irradiance = None
        # Options du calcul d'ensoleillement (calculer_irradiance), dont les
        # valeurs par défaut reproduisent le calcul historique :
        # albédo du sol (None : non transmis, pvlib applique le sien), modèle
        # de ciel diffus, et décalage en minutes de l'instant où la position
        # du soleil est évaluée (30 pour une météo horodatée en début d'heure).
        self.albedo = None
        self.modele_ciel = 'haydavies'
        self.decalage_position_min = 0.0
        self.cell_temperature = None
        self.effective_irradiance = None
        self.dc = None
        self.ac = None
        self.annual_energy = None
        self.df = None

        # Câblage : None = dimensionné par dimensionner_chaines() dans la
        # plage de tension de l'onduleur ; une valeur posée est VÉRIFIÉE.
        self.modules_par_chaine = None
        self.chaines_par_onduleur = None
        self.nb_onduleurs = 1
        # Hypothèses de conception (non normatives, à adapter au site) :
        # température ambiante minimale pour la tension à vide, température
        # de cellule maximale pour la tension MPP, rapport DC/AC maximal.
        self.t_min_site = -10.0
        self.t_max_cellule = 70.0
        self.ratio_dc_ac_max = 1.3
        # Résultats du système complet (self.ac et self.annual_energy restent
        # exprimés PAR MODULE, comme avant).
        self.nb_modules_systeme = None
        self.dc_systeme = None
        self.ac_systeme = None
        self.annual_energy_systeme = None
        self.puissance_crete_kwc = None
        self.ratio_dc_ac = None
        # Signaux de l'installation (op 983), None tant que rien n'est calculé.
        for nom in ('annual_energy_kWh', 'peak_power_kWc',
                    'specific_yield_kWh_kWc', 'P_ac_max_kW', 'P_ac_rated_kW',
                    'nb_modules', 'modules_per_string', 'strings_per_inverter',
                    'nb_inverters', 'dc_ac_ratio', 'poa_irradiation_kWh_m2',
                    'module_area_m2'):
            setattr(self, nom, None)

    def retrieve_module_inverter_data(self,
            module_name=MODULE_DEFAUT,
            inverter_name=ONDULEUR_DEFAUT,
            temperature_model='open_rack_glass_glass'):
        sandia_modules = _base_sam('SandiaMod')
        sapm_inverters = _base_sam('cecinverter')
        for nom, base, quoi in ((module_name, sandia_modules, 'module (base Sandia)'),
                                (inverter_name, sapm_inverters, 'onduleur (base CEC)')):
            if nom not in base.columns:
                raise ValueError("SolarSystem : %s %r inconnu de la base livrée "
                                 "avec pvlib." % (quoi, nom))
        self.module = sandia_modules[module_name].copy()
        self.inverter = sapm_inverters[inverter_name].copy()
        self.temperature_model_parameters = pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS['sapm'][temperature_model]

    # ------------------------------------------------------------------
    # Câblage : modules en série, chaînes en parallèle
    # ------------------------------------------------------------------

    def _tensions_limites(self):
        m = self.module
        pstc = float(m['Impo'] * m['Vmpo'])
        voc_froid = float(m['Voco'] + m['Bvoco'] * (self.t_min_site - 25))
        vmp_froid = float(m['Vmpo'] + m['Bvmpo'] * (self.t_min_site - 25))
        vmp_chaud = float(m['Vmpo'] + m['Bvmpo'] * (self.t_max_cellule - 25))
        return pstc, voc_froid, vmp_froid, vmp_chaud

    def dimensionner_chaines(self):
        """Nombre de modules en série et de chaînes par onduleur.

        Série : la tension à vide à t_min_site ne dépasse pas Vdcmax, la
        tension MPP à froid reste sous Mppt_high, la tension MPP à chaud
        au-dessus de Mppt_low. Parallèle : courant MPP sous Idcmax, puissance
        crête sous ratio_dc_ac_max x Paco. Incompatible : ValueError.
        Rend (modules_par_chaine, chaines_par_onduleur)."""
        inv = self.inverter
        pstc, voc_froid, vmp_froid, vmp_chaud = self._tensions_limites()
        vdcmax, paco = float(inv['Vdcmax']), float(inv['Paco'])
        mppt_low, mppt_high = float(inv['Mppt_low']), float(inv['Mppt_high'])
        ns_max = min(math.floor(vdcmax / voc_froid),
                     math.floor(mppt_high / vmp_froid))
        ns_min = max(1, math.ceil(mppt_low / vmp_chaud))
        if ns_max < ns_min:
            raise ValueError(
                "SolarSystem : module %s incompatible avec l'onduleur %s : "
                "Voc à %g °C = %.1f V par module pour Vdcmax = %g V, plage "
                "MPPT %g-%g V (Vmp %.1f V à chaud)." % (
                    self.module.name, inv.name, self.t_min_site, voc_froid,
                    vdcmax, mppt_low, mppt_high, vmp_chaud))
        ns = min(ns_max, max(ns_min, math.floor(
            self.ratio_dc_ac_max * paco / pstc)))
        idcmax = pd.to_numeric(inv.get('Idcmax'), errors='coerce')
        np_max = (math.floor(idcmax / float(self.module['Impo']))
                  if pd.notna(idcmax) else math.inf)
        if np_max < 1:
            raise ValueError(
                "SolarSystem : courant MPP du module (%.2f A) supérieur au "
                "courant DC maximal de l'onduleur (%.2f A)."
                % (float(self.module['Impo']), idcmax))
        n_par = max(1, min(np_max, math.floor(
            self.ratio_dc_ac_max * paco / (ns * pstc))))
        return int(ns), int(n_par)

    def _verifier_chaines(self, ns, n_par):
        inv = self.inverter
        pstc, voc_froid, vmp_froid, vmp_chaud = self._tensions_limites()
        if ns < 1 or n_par < 1 or self.nb_onduleurs < 1:
            raise ValueError("SolarSystem : modules_par_chaine, "
                             "chaines_par_onduleur et nb_onduleurs >= 1.")
        if ns * voc_froid > float(inv['Vdcmax']):
            raise ValueError(
                "SolarSystem : %d modules en série donnent %.0f V à vide à "
                "%g °C, au-delà de Vdcmax = %g V de l'onduleur." % (
                    ns, ns * voc_froid, self.t_min_site, float(inv['Vdcmax'])))
        if not (float(inv['Mppt_low']) <= ns * vmp_chaud
                and ns * vmp_froid <= float(inv['Mppt_high'])):
            warnings.warn(
                "SolarSystem : tension MPP de la chaîne (%.0f-%.0f V) hors "
                "de la plage MPPT %g-%g V : production surestimée, pvlib ne "
                "modélise pas le décrochage MPPT." % (
                    ns * vmp_chaud, ns * vmp_froid, float(inv['Mppt_low']),
                    float(inv['Mppt_high'])), stacklevel=3)

    def retrieve_weather_data(self):
        # Récupération des données météorologiques TMY à partir de PVGIS pour l'emplacement spécifié
        weather = pvlib.iotools.get_pvgis_tmy(self.latitude, self.longitude, map_variables=True)[0]
        weather.index.name = "utc_time"  # Définition du nom de l'index des données météorologiques
        self.weather = weather
        #print("Données météorologiques typiques :", self.weather)

    #: Modèles de ciel diffus acceptés (les autres demandent des entrées que
    #: la classe ne leur transmet pas : refus explicite). ``'perez'`` reçoit
    #: la masse d'air relative.
    MODELES_CIEL = ('haydavies', 'isotropic', 'perez')

    def calculer_irradiance(self):
        r"""Ensoleillement du plan (``azimut``, ``inclinaison``), SANS panneau.

        Ni module ni onduleur ne sont nécessaires : la méthode sert aussi à
        une surface de bâtiment (mur, toiture, fenêtre). Elle remplit
        ``solpos`` (position du soleil), ``aoi`` (angle d'incidence, degrés)
        et ``total_irradiance`` (``poa_global``, ``poa_direct``,
        ``poa_diffuse``, ``poa_sky_diffuse``, ``poa_ground_diffuse``, W/m²),
        et rend ``total_irradiance``. Délégué à ``pvlib``.

        * ``azimut`` : degrés, convention pvlib (nord 0, est 90, sud 180,
          ouest 270) ; ``inclinaison`` : 0 horizontal, 90 vertical ;
        * ``weather`` : colonnes ``ghi``, ``dni``, ``dhi`` (W/m²) et
          ``temp_air`` (°C), index horodaté (:func:`lire_meteo_csv`,
          :func:`meteo_ciel_clair` ou :meth:`retrieve_weather_data`, qui est
          appelée si aucune météo n'est posée) ;
        * ``albedo``, ``modele_ciel``, ``decalage_position_min`` : voir
          ``__init__``.

        Les résultats gardent l'index de ``weather``, décalage compris.
        """
        if self.modele_ciel not in self.MODELES_CIEL:
            raise ValueError("SolarSystem : modele_ciel %r non pris en charge "
                             "(%s)." % (self.modele_ciel,
                                        ", ".join(self.MODELES_CIEL)))
        if self.albedo is not None and not 0 <= self.albedo <= 1:
            raise ValueError("SolarSystem : albedo hors de [0 ; 1] : %r"
                             % (self.albedo,))
        if self.weather is None:
            self.retrieve_weather_data()
        instants = self.weather.index
        if self.decalage_position_min:
            instants = instants + pd.Timedelta(
                minutes=self.decalage_position_min)
        # Calcul de la position solaire
        self.solpos = pvlib.solarposition.get_solarposition(
            time=instants,
            latitude=self.latitude,
            longitude=self.longitude,
            altitude=self.altitude,
            temperature=self.weather["temp_air"].set_axis(instants),
            pressure=pvlib.atmosphere.alt2pres(self.altitude),
        )
        self.solpos.index = self.weather.index
        #print("position du soleil===", self.solpos)
        # Calcul du rayonnement solaire supplémentaire
        self.dni_extra = pvlib.irradiance.get_extra_radiation(self.weather.index)
        #print("rayonnement solaire suplémentaire", self.dni_extra)
        # Calcul de la masse d'air relative
        self.airmass = pvlib.atmosphere.get_relative_airmass(self.solpos['apparent_zenith'])
        #print("masse d'air relative", self.airmass)
        # Calcul de la pression atmosphérique
        self.pressure = pvlib.atmosphere.alt2pres(self.altitude)
        #print("pression atm", self.pressure)
        # Calcul de la masse d'air absolue
        self.am_abs = pvlib.atmosphere.get_absolute_airmass(self.airmass, self.pressure)
        #print("masse d'air absolue", self.am_abs)
        # Calcul de l'angle d'incidence
        self.aoi = pvlib.irradiance.aoi(
            self.inclinaison,
            self.azimut,
            self.solpos["apparent_zenith"],
            self.solpos["azimuth"],
        )
        #print("angle d'incidence", self.aoi)
        # Calcul du rayonnement solaire total
        self.total_irradiance = pvlib.irradiance.get_total_irradiance(
            self.inclinaison,
            self.azimut,
            self.solpos['apparent_zenith'],
            self.solpos['azimuth'],
            self.weather['dni'],
            self.weather['ghi'],
            self.weather['dhi'],
            dni_extra=self.dni_extra,
            model=self.modele_ciel,
            **({'airmass': self.airmass} if self.modele_ciel == 'perez' else {}),
            **({} if self.albedo is None else {'albedo': self.albedo}),
        )
        #print("rayonnement solaire total", self.total_irradiance)
        return self.total_irradiance

    def calculate_solar_parameters(self):
        if self.weather is None:
            self.retrieve_weather_data()
        self.system = {'module': self.module, 'inverter': self.inverter, 'surface_azimuth': self.azimut}
        # Définition de l'inclinaison de la surface du système solaire
        self.system['surface_tilt'] = self.inclinaison
        self.calculer_irradiance()
        # Calcul de la température des cellules solaires
        self.cell_temperature = pvlib.temperature.sapm_cell(
            self.total_irradiance['poa_global'],
            self.weather["temp_air"],
            self.weather["wind_speed"],
            **self.temperature_model_parameters,
        )
        #print("température des cellules solaires", self.cell_temperature)
        # Calcul du rayonnement solaire effectif
        self.effective_irradiance = pvlib.pvsystem.sapm_effective_irradiance(
            self.total_irradiance['poa_direct'],
            self.total_irradiance['poa_diffuse'],
            self.am_abs,
            self.aoi,
            self.module,
        )
        #print("rayonnement solaire effectif", self.effective_irradiance)
        # Calcul de la puissance CC (courant continu)
        self.dc = pvlib.pvsystem.sapm(self.effective_irradiance, self.cell_temperature, self.module)
        #print("puissance CC", self.dc)
        # Câblage : l'onduleur reçoit la CHAÎNE (ns modules en série) x
        # n_par chaînes, pas un module seul. L'ancien calcul appliquait un
        # onduleur de 15 kW à un module de 220 W : sa consommation propre
        # l'emportait et la production annuelle sortait négative.
        if self.modules_par_chaine is None or self.chaines_par_onduleur is None:
            ns, n_par = self.dimensionner_chaines()
            self.modules_par_chaine = self.modules_par_chaine or ns
            self.chaines_par_onduleur = self.chaines_par_onduleur or n_par
        ns, n_par = int(self.modules_par_chaine), int(self.chaines_par_onduleur)
        self._verifier_chaines(ns, n_par)
        self.nb_modules_systeme = ns * n_par * int(self.nb_onduleurs)
        self.dc_systeme = pvlib.pvsystem.scale_voltage_current_power(
            self.dc, voltage=ns, current=n_par)
        ac_onduleur = pvlib.inverter.sandia(
            self.dc_systeme['v_mp'], self.dc_systeme['p_mp'], self.inverter)
        self.ac_systeme = ac_onduleur * int(self.nb_onduleurs)
        self.annual_energy_systeme = self.ac_systeme.sum()
        pstc = float(self.module['Impo'] * self.module['Vmpo'])
        self.puissance_crete_kwc = self.nb_modules_systeme * pstc / 1000
        self.ratio_dc_ac = ns * n_par * pstc / float(self.inverter['Paco'])
        if self.annual_energy_systeme <= 0:
            raise ValueError(
                "SolarSystem : production annuelle nulle ou négative (%.0f "
                "kWh) : onduleur surdimensionné pour le générateur (rapport "
                "DC/AC %.2f)." % (self.annual_energy_systeme / 1000,
                                   self.ratio_dc_ac))
        # Grandeurs PAR MODULE, comme avant (summary, plot, to_excel,
        # orientation_study multiplient par un nombre de modules).
        self.ac = self.ac_systeme / self.nb_modules_systeme
        self.annual_energy = self.ac.sum()

        # Grandeurs de l'INSTALLATION, à plat et en unités d'ingénieur : bus
        # de signaux du nœud « Production PV » (op 983). Les sommes valent des
        # énergies parce que la météo est HORAIRE (PVGIS, ciel clair, CSV
        # vérifié par lire_meteo_csv).
        self.annual_energy_kWh = float(self.annual_energy_systeme) / 1000
        self.peak_power_kWc = float(self.puissance_crete_kwc)
        self.specific_yield_kWh_kWc = self.annual_energy_kWh / self.peak_power_kWc
        self.P_ac_max_kW = float(self.ac_systeme.max()) / 1000
        self.P_ac_rated_kW = float(self.inverter['Paco']) * int(self.nb_onduleurs) / 1000
        self.nb_modules = int(self.nb_modules_systeme)
        self.modules_per_string = ns
        self.strings_per_inverter = n_par
        self.nb_inverters = int(self.nb_onduleurs)
        self.dc_ac_ratio = float(self.ratio_dc_ac)
        self.poa_irradiation_kWh_m2 = float(
            self.total_irradiance['poa_global'].fillna(0).sum()) / 1000
        self.module_area_m2 = float(self.module['Area']) * self.nb_modules

        module_area = self.module['Area'] if self.module is not None else 0
        module_wc = self.module['Impo'] * self.module['Vmpo'] if self.module is not None else 0
        prod_kwh = self.annual_energy / 1000

        self.df = pd.DataFrame({'SolarSystem': [
            self.name,
            f"{self.latitude:.3f}",
            f"{self.longitude:.3f}",
            f"{self.azimut}",
            f"{self.inclinaison}",
            self.module.name if self.module is not None else "N/A",
            f"{module_area:.3f}",
            f"{module_wc:.1f}",
            self.inverter.name if self.inverter is not None else "N/A",
            f"{prod_kwh:.1f}",
            f"{prod_kwh / (module_wc / 1000):.0f}" if module_wc > 0 else "N/A",
        ]}, index=[
            'Site', 'Latitude (deg)', 'Longitude (deg)',
            'Azimut (deg)', 'Inclinaison (deg)',
            'Module', 'Surface module (m2)', 'Puissance STC (Wc)',
            'Onduleur',
            'Production / module (kWh/an)',
            'Productivite (kWh/kWc/an)',
        ])

    def summary(self, nb_modules=1, module_wc=None,
                capex_eur_m2=None, opex_eur_m2=None,
                tarif_elec_eur_mwh=None, duree_vie=25):
        """Retourne un DataFrame de synthese technique et economique.

        Parameters
        ----------
        nb_modules : int
            Nombre de modules dans l'installation.
        module_wc : float or None
            Puissance crete d'un module en Wc.
        capex_eur_m2 : float or None
            Cout d'investissement par m2 de panneau installe (EUR/m2).
            Si None, pas d'analyse economique.
        opex_eur_m2 : float or None
            Cout d'exploitation annuel par m2 (EUR/m2/an).
        tarif_elec_eur_mwh : float or None
            Prix de l'electricite valorisee (EUR/MWh).
        duree_vie : int
            Duree de vie du projet en annees (defaut 25 ans).
        """
        if module_wc is None:
            module_wc = self.module['Impo'] * self.module['Vmpo']

        prod_module_kwh = self.annual_energy / 1000
        productivite = prod_module_kwh / (module_wc / 1000)
        puissance_kwc = nb_modules * module_wc / 1000
        prod_totale_mwh = prod_module_kwh * nb_modules / 1000
        module_area = self.module['Area'] if self.module is not None else 1.65
        surface_m2 = nb_modules * module_area

        rows = [
            ("--- SIMULATION ---", ""),
            ("Site", self.name),
            ("Module", self.module.name if self.module is not None else "N/A"),
            ("Surface module", f"{module_area:.3f} m2"),
            ("Nb modules", nb_modules),
            ("Puissance crete", f"{puissance_kwc:.1f} kWc"),
            ("Surface capteurs", f"{surface_m2:.0f} m2"),
            ("Production / module", f"{prod_module_kwh:.1f} kWh/an"),
            ("Productivite specifique", f"{productivite:.0f} kWh/kWc/an"),
            ("Production totale", f"{prod_totale_mwh:.1f} MWh/an"),
        ]

        if all(v is not None for v in [capex_eur_m2, opex_eur_m2,
                                        tarif_elec_eur_mwh]):
            capex = surface_m2 * capex_eur_m2
            opex = surface_m2 * opex_eur_m2
            valorisation = prod_totale_mwh * tarif_elec_eur_mwh
            gain_net = valorisation - opex
            payback = capex / gain_net if gain_net > 0 else np.inf
            roi = ((gain_net * duree_vie - capex) / capex * 100) if capex > 0 else 0

            # TRI : taux r tel que sum(gain_net/(1+r)^t, t=1..N) = capex,
            # délégué à Facture.ProjectEconomics.irr (Towler & Sinnott 2022,
            # éq. 9.21, dichotomie). Avant le 2026-12-02, un échec de brentq
            # affichait un TRI de 0 % EN SILENCE (invariant n°2) : un TRI non
            # défini est désormais AFFICHÉ comme tel, avec sa raison.
            from Facture.ProjectEconomics import ProjectEconomicsError, irr
            try:
                tri_txt = "%.1f %%" % (100.0 * irr([-capex] + [gain_net] * int(duree_vie)))
            except ProjectEconomicsError as e:
                tri_txt = "non défini (%s)" % e

            rows += [
                ("--- HYPOTHESES ECO ---", ""),
                ("CAPEX", f"{capex_eur_m2} EUR/m2"),
                ("OPEX", f"{opex_eur_m2} EUR/m2/an"),
                ("Tarif electricite", f"{tarif_elec_eur_mwh} EUR/MWh"),
                ("Duree de vie", f"{duree_vie} ans"),
                ("--- RESULTATS ECO ---", ""),
                ("Investissement", f"{capex/1000:.0f} kEUR"),
                ("Valorisation annuelle", f"{valorisation/1000:.1f} kEUR/an"),
                ("OPEX annuel", f"{opex/1000:.1f} kEUR/an"),
                ("Gain net annuel", f"{gain_net/1000:.1f} kEUR/an"),
                ("Payback", f"{payback:.1f} ans"),
                ("ROI ({0} ans)".format(duree_vie), f"{roi:.0f} %"),
                ("TRI", tri_txt),
            ]

        return pd.DataFrame(rows, columns=["Indicateur", "Valeur"])

    def autoconsommation(self, consommation_kw, batterie=None):
        """Autoconsommation de la production calculée, avec ou sans batterie.

        consommation_kw : pandas.Series de la consommation du site (kW), sur
        le même index horaire que la météo. batterie : PV.StockageBatterie.
        Batterie ou None. Rend (serie, bilan), voir
        StockageBatterie.simuler_autoconsommation."""
        from .StockageBatterie import simuler_autoconsommation
        if self.ac_systeme is None:
            raise ValueError("SolarSystem.autoconsommation : appeler "
                             "calculate_solar_parameters() d'abord.")
        conso = pd.Series(consommation_kw, dtype=float)
        if len(conso) != len(self.ac_systeme):
            raise ValueError("SolarSystem.autoconsommation : %d valeurs de "
                             "consommation pour %d pas de production."
                             % (len(conso), len(self.ac_systeme)))
        conso.index = self.ac_systeme.index
        return simuler_autoconsommation(self.ac_systeme / 1000, conso,
                                        batterie=batterie)

    def plot_autoconsommation(self, consommation_kw, capacites=None,
                              puissance_kw_par_kwh=None,
                              rendement_aller_retour=None, soc_min=0.0,
                              soc_max=1.0, capacite_tracee=None,
                              semaines=None):
        """Figure d'autoconsommation de CETTE installation.

        Sans `capacites` : production et consommation sur des semaines types,
        sans batterie. Avec `capacites` (kWh) : étude de capacité
        (StockageBatterie.etude_capacites ; puissance_kw_par_kwh et
        rendement_aller_retour requis) et état de charge de
        `capacite_tracee` (défaut : la plus grande capacité étudiée).
        Rend (figure, etude) ; etude vaut None sans capacités."""
        from .StockageBatterie import (etude_capacites,
                                       simuler_autoconsommation,
                                       tracer_autoconsommation)
        if self.ac_systeme is None:
            raise ValueError("SolarSystem.plot_autoconsommation : appeler "
                             "calculate_solar_parameters() d'abord.")
        conso = pd.Series(consommation_kw, dtype=float)
        if len(conso) != len(self.ac_systeme):
            raise ValueError("SolarSystem.plot_autoconsommation : %d valeurs "
                             "de consommation pour %d pas de production."
                             % (len(conso), len(self.ac_systeme)))
        conso.index = self.ac_systeme.index
        if not capacites:
            serie, _ = simuler_autoconsommation(self.ac_systeme / 1000, conso)
            return tracer_autoconsommation(serie, semaines=semaines), None
        if puissance_kw_par_kwh is None or rendement_aller_retour is None:
            raise ValueError("SolarSystem.plot_autoconsommation : "
                             "puissance_kw_par_kwh et rendement_aller_retour "
                             "requis avec capacites (données constructeur).")
        etude = etude_capacites(self.ac_systeme / 1000, conso, capacites,
                                puissance_kw_par_kwh, rendement_aller_retour,
                                soc_min=soc_min, soc_max=soc_max)
        cap = capacite_tracee if capacite_tracee is not None else max(etude.index)
        if cap not in etude.attrs['series']:
            raise ValueError("SolarSystem.plot_autoconsommation : "
                             "capacite_tracee %r absente de capacites." % (cap,))
        fig = tracer_autoconsommation(
            etude.attrs['series'][cap], semaines=semaines, etude=etude,
            titre='batterie de %g kWh' % cap if cap else 'sans batterie')
        return fig, etude

    def _heure_locale(self, serie):
        """Série ramenée au fuseau `timezone` (découpage mensuel local)."""
        if not self.timezone or not isinstance(serie.index, pd.DatetimeIndex):
            return serie
        if serie.index.tz is None:
            serie = serie.tz_localize('UTC')
        return serie.tz_convert(self.timezone)

    def _par_mois(self, serie):
        """Cumul par mois CALENDAIRE local (index 1..12). Regroupe par numéro
        de mois et non par resample('ME') : une année UTC convertie en heure
        locale déborde d'une heure sur l'année suivante (13 « mois »), et une
        année météo typique mêle des mois d'années différentes."""
        locale = self._heure_locale(serie)
        return locale.groupby(locale.index.month).sum()

    def plot(self, figsize=(14, 5), nb_modules=1):
        """Trace la production horaire AC et le profil mensuel."""
        import matplotlib.pyplot as plt
        ac_kw = self.ac * nb_modules / 1000

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=figsize)

        ax1.plot(ac_kw.values, linewidth=0.3)
        ax1.set_xlabel('Heure de l\'annee')
        ax1.set_ylabel('Production AC (kW)')
        ax1.set_title(f'{self.name} - Production horaire ({nb_modules} modules)')
        ax1.grid(True, alpha=0.3)

        monthly = self._par_mois(ac_kw)
        total_mwh = abs(ac_kw.sum()) / 1000
        ax2.bar(range(len(monthly)), monthly.values, color='orange')
        ax2.set_xticks(range(len(monthly)))
        ax2.set_xticklabels(['J','F','M','A','M','J','J','A','S','O','N','D'][:len(monthly)])
        ax2.set_ylabel('Production mensuelle (kWh)')
        ax2.set_title(f'{self.name} - Profil mensuel | Total : {total_mwh:.1f} MWh/an')
        ax2.grid(axis='y', alpha=0.3)

        plt.tight_layout()
        plt.show()
        return fig

    def to_excel(self, filename=None, nb_modules=1):
        """Exporte la production horaire en fichier Excel.

        Parameters
        ----------
        filename : str or None
            Chemin du fichier. Si None, genere '{name}_production.xlsx'.
        nb_modules : int
            Nombre de modules (defaut 1).

        Returns
        -------
        str
            Chemin du fichier cree.
        """
        if filename is None:
            filename = f"{self.name.replace(' ', '_')}_production.xlsx"

        df_export = pd.DataFrame({
            'Production_AC_kW': self.ac * nb_modules / 1000,
            'Irradiance_POA_W_m2': self.total_irradiance['poa_global'],
            'T_cellule_C': self.cell_temperature,
            'T_air_C': self.weather['temp_air'],
        })
        df_export.index.name = 'datetime_utc'
        try:
            import openpyxl  # noqa: F401
        except ImportError:
            raise ImportError("SolarSystem.to_excel : le paquet 'openpyxl' est "
                              "requis (pip install openpyxl).") from None
        mensuel = self._par_mois(df_export)
        mensuel.index.name = 'mois'
        horaire = df_export.copy()
        if horaire.index.tz is not None:
            horaire.index = horaire.index.tz_localize(None)

        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            horaire.to_excel(writer, sheet_name='Horaire')
            mensuel.to_excel(writer, sheet_name='Mensuel')
            self.df.to_excel(writer, sheet_name='Synthese')

        print(f"Export : {filename}")
        return filename

    def plot_annual_energy(self):
        import matplotlib.pyplot as plt
        energies = pd.Series({self.name: self.annual_energy})
        energies.plot(kind='bar', rot=0)
        plt.ylabel('Rendement energetique annuel (Wh)')

    @staticmethod
    def orientation_study(latitude, longitude, name, altitude, timezone,
                          scenarios, module_name=MODULE_DEFAUT,
                          inverter_name=ONDULEUR_DEFAUT, weather=None):
        """Etude parametrique d'orientation et d'inclinaison.

        Parameters
        ----------
        latitude, longitude, name, altitude, timezone :
            Parametres du site (identiques a __init__).
        scenarios : list[dict]
            Liste de dicts avec cles 'nom', 'azimut', 'inclinaison'.
        module_name, inverter_name : str
            Module et onduleur (bases Sandia et CEC de pvlib).
        weather : DataFrame or None
            Météo commune aux scénarios ; None = PVGIS (réseau).

        Returns
        -------
        df : pd.DataFrame
            Tableau comparatif trie par production decroissante.
        df_monthly : pd.DataFrame
            Production mensuelle (kWh/kWc) par scenario (colonnes)
            et par mois (index).
        """
        resultats = []
        monthly_data = {}
        for sc in scenarios:
            pv = SolarSystem(
                latitude=latitude, longitude=longitude,
                name=sc['nom'], altitude=altitude,
                timezone=timezone,
                azimut=sc['azimut'], inclinaison=sc['inclinaison']
            )
            pv.retrieve_module_inverter_data(module_name, inverter_name)
            if weather is not None:
                pv.weather = weather
            pv.calculate_solar_parameters()

            module_wc = pv.module['Impo'] * pv.module['Vmpo']
            ac_kwh_kwc = pv.ac / module_wc
            monthly = pv._par_mois(ac_kwh_kwc)
            monthly_data[sc['nom']] = monthly

            prod_kwh_kwc = pv.annual_energy / 1000 / (module_wc / 1000)
            resultats.append({
                'Configuration': sc['nom'],
                'Azimut (deg)': sc['azimut'],
                'Inclinaison (deg)': sc['inclinaison'],
                'Production (kWh/kWc/an)': round(prod_kwh_kwc, 1),
            })

        df = pd.DataFrame(resultats)
        prod_max = df['Production (kWh/kWc/an)'].max()
        df['Ecart vs Optimal (%)'] = (
            (df['Production (kWh/kWc/an)'] - prod_max) / prod_max * 100
        ).round(1)
        df = df.sort_values('Production (kWh/kWc/an)', ascending=False)
        df = df.reset_index(drop=True)

        df_monthly = pd.DataFrame(monthly_data)
        return df, df_monthly

    @staticmethod
    def plot_orientation_study(df, df_monthly, name='', save_fig=None):
        """Trace les profils mensuels par orientation.

        Parameters
        ----------
        df : pd.DataFrame
            Resultat de orientation_study() (tableau annuel).
        df_monthly : pd.DataFrame
            Profils mensuels par scenario.
        name : str
            Nom du site (pour le titre).
        save_fig : str or None
            Chemin fichier image. Si None, pas de sauvegarde.
        """
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(12, 6))
        mois_labels = ['Jan','Fev','Mar','Avr','Mai','Jun',
                       'Jul','Aou','Sep','Oct','Nov','Dec']
        totaux = df.set_index('Configuration')['Production (kWh/kWc/an)']
        for col in df_monthly.columns:
            total = totaux.get(col, df_monthly[col].sum())
            ax.plot(df_monthly.index, df_monthly[col], 'o-',
                    linewidth=1.5, markersize=4,
                    label=f'{col} ({total:.0f} kWh/kWc/an)')
        ax.set_xticks(range(1, len(df_monthly) + 1))
        ax.set_xticklabels(mois_labels[:len(df_monthly)])
        ax.set_xlabel('Mois')
        ax.set_ylabel('Production mensuelle (kWh/kWc)')
        ax.set_title(f'Profil mensuel par orientation - {name}')
        ax.legend(fontsize=11)
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        if save_fig:
            fig.savefig(save_fig, dpi=150)
        plt.show()
        return fig