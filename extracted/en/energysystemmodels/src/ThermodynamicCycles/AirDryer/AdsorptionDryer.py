"""Sécheur d'air comprimé par adsorption (modèle de CONSIGNE : point de rosée sous pression imposé).

Deux colonnes de dessiccant alternent adsorption et régénération (Atlas Copco, *Compressed Air Manual*,
8e éd. 2015, § 2.4.1.5 p. 47-49). Quatre modes de régénération, ``regeneration`` :

* ``'heatless'`` (régénération à froid, « purge regenerated ») : une partie de l'air sec, détendue, balaie
  la colonne à régénérer ; elle est perdue. 15-20 % de la capacité nominale à 7 bar(e) (p. 48) : défaut
  0,175, milieu de la fourchette ;
* ``'heated_purge'`` (régénération à chaud par purge chauffée) : purge réduite à ~8 % (p. 48) et
  réchauffeur électrique ; énergie totale = 75 % de celle d'un sécheur sans chauffage (« 25 % less
  energy », p. 48) ;
* ``'blower'`` (régénération à chaud par soufflante) : air ambiant chauffé, aucune purge d'air comprimé ;
  énergie = 60 % de celle d'un sécheur sans chauffage (« 40 % lower », p. 48), toute électrique ;
* ``'heat_of_compression'`` (HOC, tambour rotatif) : chaleur du compresseur, aucune purge perdue ;
  120 W pour 1000 l/s (p. 49), soit l'entraînement du tambour.

L'énergie de l'air de purge est comptée au prorata de son débit d'air libre et de l'énergie spécifique de
l'air comprimé ``e_air_kWh_m3`` : défaut 0,1 kWh/m³ FAD, compresseur de l'exemple § 5.3.2 p. 116
(162 kW pour 450 l/s). L'énergie de référence « sans chauffage » des modes chauds est celle de la purge
par défaut (0,175) sur le débit de référence.

Briques réutilisées : `AHU.AirPort` (air humide sous pression), psychrométrie `AHU.air_humide` (Air_w,
Air_h, Air_T_dp à la pression du port), `RefrigeratedDryer.etat_air`/`debit_FAD_ls` (mêmes conventions
d'état et de FAD), `iso8573.classe_point_de_rosee`.

Hypothèses déclarées
--------------------
* Consigne : la PDP est tenue (lit dimensionné et non saturé) ; ni cinétique ni isotherme d'adsorption.
* Sortie à la température d'entrée : la chaleur d'adsorption (échauffement de quelques kelvins) est négligée.
* Purge rapportée au débit de référence ``F_nominal_kg_s`` (capacité nominale, purge à cycle fixe,
  constante à charge partielle) ou, s'il est vide, au débit d'entrée. Elle est prélevée sur l'air séché ;
  elle emporte toute l'eau adsorbée et sort à la pression atmosphérique (``Purge_Outlet``).
* ``purge_min_fraction`` (diagnostic) : purge minimale pour que l'air de purge, détendu à 1 atm à la
  température d'entrée, emporte l'eau adsorbée sans dépasser la saturation (bilan matière seul).

VALIDATION (test/ThermodynamicCycles/AirDryer/test_air_dryer_atlas_copco.py, 22/12/2026)
-----------------------------------------------------------------------------------------
Source : Atlas Copco 2015 (registre ``atlas_copco_2015``).
* § 2.4.1 p. 44 : 200 l/s d'air à 20 °C, 80 %, comprimés à 7 bar -> ~10 l/h d'eau à retirer ; séché à
  -40 °C, la classe retire 9,95 kg/h (écart -0,5 % sur la valeur arrondie du livre).
* p. 48 : purges et ratios d'énergie des quatre modes rejoués (exacts par construction) ; la purge minimale
  de bilan (air saturé à 35 °C sous 8 bar(a)) vaut 12,0 %, sous les 15-20 % publiés : cohérent.
* Purge à pression atmosphérique sortie à la température d'entrée : pour la purge chauffée (8 %), elle
  est sursaturée à cette température (l'air réel est chaud) -- ÉCART DOCUMENTÉ, température non modélisée.
* ISO 8573-1:2010 (fig. 3:10 p. 73) : -40 °C -> classe 2 (défaut, « typical PDP -40 °C » p. 48).
"""
import warnings

import pandas as pd

from AHU.AirPort.AirPort import AirPort
from AHU.air_humide import air_humide
from ThermodynamicCycles.References import cite
from ThermodynamicCycles.AirDryer.iso8573 import classe_point_de_rosee
from ThermodynamicCycles.AirDryer.RefrigeratedDryer import etat_air, debit_FAD_ls, P_ATM
from ThermodynamicCycles.results_frame import vider_si_refus

#: Purge par défaut de chaque mode (fraction de la capacité), Atlas Copco 2015 p. 48.
PURGE_DEFAUT = {'heatless': 0.175, 'heated_purge': 0.08, 'blower': 0.0, 'heat_of_compression': 0.0}
#: Énergie relative à un sécheur sans chauffage, Atlas Copco 2015 p. 48.
ENERGIE_RELATIVE = {'heated_purge': 0.75, 'blower': 0.60}
#: Tambour HOC : 120 W pour 1000 l/s (p. 49), en kW par l/s FAD.
HOC_KW_PAR_LS = 0.120 / 1000.0
#: Énergie spécifique de l'air comprimé de l'exemple (kWh/m³ FAD) : 162 kW / (0,450 m³/s × 3600 s/h).
E_AIR_KWH_M3 = 162.0 / (0.450 * 3600.0)


class Object:
    """Sécheur par adsorption : PDP imposée, purge et énergie de régénération selon le mode.

    Voir la docstring du module (hypothèses et VALIDATION).
    """

    INTERFACE = {
        'titre': 'Sécheur d’air comprimé par adsorption',
        'entrees': ['Inlet'], 'sorties': ['Outlet', 'Purge_Outlet'],
        'exemple_entrees': [{'fluide': 'air', 'debit_kg_s': 0.5, 't_c': 35.0, 'p_bar': 8.0, 'hr_pct': 100.0}],
        'parametres': [
            {'k': 'PDP_C', 'l': 'Point de rosée sous pression visé (classe 2 ISO 8573-1 : -40 °C)', 'u': '°C',
             'defaut': -40.0},
            {'k': 'purge_fraction', 'l': 'Purge (fraction de la capacité ; vide : selon le mode)', 'u': '-',
             'defaut': None},
            {'k': 'F_nominal_kg_s', 'l': 'Capacité nominale (vide : débit d’entrée)', 'u': 'kg/s',
             'defaut': None},
            {'k': 'e_air_kWh_m3', 'l': 'Énergie spécifique de l’air comprimé', 'u': 'kWh/m3',
             'defaut': 0.1},
            {'k': 'dP_bar', 'l': 'Perte de charge du sécheur', 'u': 'bar', 'defaut': 0.0},
        ],
        'choix': [
            {'k': 'regeneration', 'l': 'Régénération',
             'options': ['heatless', 'heated_purge', 'blower', 'heat_of_compression'], 'defaut': 'heatless'},
        ],
        'resultats': [
            {'k': 'purge_kg_s', 'l': 'Débit d’air comprimé de purge perdu', 'u': 'kg/s'},
            {'k': 'purge_FAD_ls', 'l': 'Purge en air libre', 'u': 'l/s'},
            {'k': 'P_purge_kW', 'l': 'Puissance de compression perdue dans la purge', 'u': 'kW'},
            {'k': 'P_el_kW', 'l': 'Puissance électrique de régénération', 'u': 'kW'},
            {'k': 'P_total_kW', 'l': 'Puissance totale de séchage', 'u': 'kW'},
            {'k': 'water_removed_kg_h', 'l': 'Eau retirée', 'u': 'kg/h'},
            {'k': 'purge_min_fraction', 'l': 'Purge minimale (bilan matière)', 'u': '-'},
            {'k': 'w_out', 'l': 'Humidité absolue en sortie', 'u': 'g/kg'},
            {'k': 'T_dp_atm', 'l': 'Point de rosée équivalent à pression atmosphérique', 'u': '°C'},
            {'k': 'classe_iso8573', 'l': 'Classe ISO 8573-1 (eau) atteinte', 'u': ''},
            {'k': 'F_FAD_ls', 'l': 'Débit d’air libre traité', 'u': 'l/s'},
        ],
    }

    citations = {
        'principe': cite('atlas_copco_2015', section='2.4.1.5', page='47-49',
                         note='purges 15-20 % / ~8 %, energie -25 % / -40 %, HOC 120 W pour 1000 l/s'),
        'e_air': cite('atlas_copco_2015', section='5.3.2', page='116', note='162 kW pour 450 l/s FAD'),
    }

    def __init__(self):
        self.Timestamp = None  # horloge de la simulation (convention df/Timestamp)
        self.Inlet = AirPort()
        self.Outlet = AirPort()
        self.Purge_Outlet = AirPort()
        self.PDP_C = -40.0
        self.regeneration = 'heatless'
        self.purge_fraction = None
        self.F_nominal_kg_s = None
        self.e_air_kWh_m3 = 0.1
        self.dP_bar = 0.0
        self.purge_kg_s = None
        self.purge_FAD_ls = None
        self.P_purge_kW = None
        self.P_el_kW = None
        self.P_total_kW = None
        self.water_removed_kg_h = None
        self.purge_min_fraction = None
        self.w_out = None
        self.T_dp_atm = None
        self.classe_iso8573 = None
        self.F_FAD_ls = None
        self.df = None

    @vider_si_refus
    def calculate(self):
        if self.regeneration not in PURGE_DEFAUT:
            raise ValueError(f"regeneration inconnue : {self.regeneration!r} (choix : {sorted(PURGE_DEFAUT)})")
        if self.Inlet.h is None or self.Inlet.w is None or (self.Inlet.F is None and self.Inlet.F_dry is None):
            raise ValueError("Sécheur par adsorption : air d'entrée (Inlet : h, w, F) non renseigné")
        P = self.Inlet.P
        F_dry = self.Inlet.F_dry if self.Inlet.F_dry is not None else self.Inlet.F / (1 + self.Inlet.w / 1000.0)
        T_in, w_in = self.Inlet.T, self.Inlet.w
        pdp = float(self.PDP_C)
        # sans l'arrondi à 1e-3 g/kg de Air_w, qui annule l'eau restante au-dessous de -65 °C environ
        Pv = air_humide.Air_Pv_sat(pdp)
        w_out = min(w_in, 0.62198 * Pv / (P - Pv) * 1000.0)
        m_eau = F_dry * (w_in - w_out) / 1000.0           # kg/s
        self.water_removed_kg_h = m_eau * 3600.0

        # purge (air séché, détendu, perdu)
        purge = PURGE_DEFAUT[self.regeneration] if self.purge_fraction is None else float(self.purge_fraction)
        if purge < 0:
            raise ValueError(f"Sécheur par adsorption : purge_fraction = {purge}, attendue positive ou nulle")
        F_ref_dry = F_dry if self.F_nominal_kg_s is None else float(self.F_nominal_kg_s) / (1 + w_in / 1000.0)
        purge_dry = purge * F_ref_dry
        if purge_dry >= F_dry:
            raise ValueError("Sécheur par adsorption : purge supérieure ou égale au débit traité")
        self.purge_kg_s = purge_dry * (1 + w_out / 1000.0)
        self.purge_FAD_ls = debit_FAD_ls(purge_dry)
        e = float(self.e_air_kWh_m3)
        self.P_purge_kW = self.purge_FAD_ls / 1000.0 * 3600.0 * e      # m3/h × kWh/m3

        # énergie électrique de régénération
        ref_FAD_ls = debit_FAD_ls(F_ref_dry)
        E_heatless_ref = PURGE_DEFAUT['heatless'] * ref_FAD_ls / 1000.0 * 3600.0 * e
        if self.regeneration in ENERGIE_RELATIVE:
            self.P_el_kW = max(0.0, ENERGIE_RELATIVE[self.regeneration] * E_heatless_ref - self.P_purge_kW)
        elif self.regeneration == 'heat_of_compression':
            self.P_el_kW = HOC_KW_PAR_LS * ref_FAD_ls
        else:
            self.P_el_kW = 0.0
        self.P_total_kW = self.P_purge_kW + self.P_el_kW

        # purge minimale : air de purge à 1 atm et T_in, saturé au plus
        w_sat_atm = air_humide.Air_w(T_db=T_in, RH=100, P=P_ATM)
        self.purge_min_fraction = (m_eau * 1000.0 / (w_sat_atm - w_out)) / F_ref_dry if m_eau > 0 else 0.0
        if self.regeneration == 'heatless' and purge < self.purge_min_fraction:
            warnings.warn("Sécheur par adsorption sans chauffage : purge de %.1f %% inférieure à la purge minimale de "
                          "%.1f %% (l'air de purge sortirait sursaturé) : la PDP ne serait pas tenue."
                          % (100 * purge, 100 * self.purge_min_fraction))

        # sortie d'air sec (température d'entrée)
        sortie = etat_air(T_in, w_out, P - float(self.dP_bar) * 1e5, F_dry - purge_dry)
        for k in ('P', 'w', 'h', 'F', 'F_dry'):
            setattr(self.Outlet, k, getattr(sortie, k))
        self.Outlet.update_properties()
        # purge humide à la pression atmosphérique, chargée de l'eau désorbée
        if purge_dry > 0:
            pu = etat_air(T_in, w_out + m_eau * 1000.0 / purge_dry, P_ATM, purge_dry)
            for k in ('P', 'w', 'h', 'F', 'F_dry'):
                setattr(self.Purge_Outlet, k, getattr(pu, k))
            self.Purge_Outlet.update_properties()
        else:   # l'eau part avec l'air de régénération (soufflante, HOC), hors des ports
            self.Purge_Outlet.F = self.Purge_Outlet.F_dry = 0.0
            self.Purge_Outlet.h = self.Purge_Outlet.w = None

        self.w_out = w_out
        self.T_dp_atm = air_humide.Air_T_dp(w=w_out, P=P_ATM) if w_out > 0 else None
        self.classe_iso8573 = classe_point_de_rosee(pdp)
        self.F_FAD_ls = debit_FAD_ls(F_dry)

        self.df = pd.DataFrame({'Sécheur par adsorption': [
            self.Timestamp, self.regeneration, T_in, w_in, P, pdp, w_out, self.T_dp_atm, self.classe_iso8573,
            self.water_removed_kg_h, purge, self.purge_min_fraction, self.purge_kg_s, self.purge_FAD_ls,
            self.P_purge_kW, self.P_el_kW, self.P_total_kW, self.F_FAD_ls, self.Outlet.P]},
            index=['Timestamp', 'Régénération', 'T entrée (°C)', 'w entrée (g/kg)', 'P entrée (Pa)', 'PDP (°C)',
                   'w sortie (g/kg)', 'Point de rosée atmosphérique (°C)', 'Classe ISO 8573-1',
                   'Eau retirée (kg/h)', 'Purge (fraction)', 'Purge minimale (fraction)', 'Purge (kg/s)',
                   'Purge (l/s FAD)', 'P purge (kW)', 'P électrique (kW)', 'P totale (kW)',
                   'Débit FAD (l/s)', 'P sortie (Pa)'])
        return self.df
