"""MSF -- dessalement par detente flash multi-etage (Multi-Stage Flash).

L'eau de mer est prechauffee par echange avec la vapeur distillee (contre-courant,
plusieurs chambres en serie pour reduire les ecarts de temperature). Un apport de
chaleur haute temperature (vapeur vive) porte la saumure a la temperature de tete
Tt. La saumure chaude est ensuite detendue par FLASH dans chaque etage a pression
decroissante : elle se vaporise partiellement, la vapeur produite est condensee (et
recueillie comme distillat) en prechauffant l'eau d'alimentation, tandis que la
saumure se refroidit et passe a l'etage suivant.

Reference : R. Gicquel, "Energy Systems", chap. 17, section "MSF desalination
cycle" (Fig. 17.13/17.14) et encadre 17.1 (classe FlashBrine : la chambre flash
agit comme un diviseur adiabatique -- l'enthalpie de vaporisation est prelevee sur
la saumure, dont la temperature chute).

Modele (bilan de matiere + energie du flash adiabatique) :
    - distillat produit en refroidissant la saumure de Tt a Tc :
          m_dist = m_brine * cp * (Tt - Tc) / Lv           (flash, sensible -> latent)
    - la vapeur distillee prechauffe l'alimentation (recuperation de chaleur) ;
      la vapeur vive ne fournit QUE le rechauffage terminal non recupere ->
      le gain-output-ratio (GOR = distillat / vapeur vive) croit avec le nombre
      d'etages : GOR ~ n_stages * stage_effectiveness.
    - OSC = 1 / GOR ,   ESC = OSC * Lv_eff.

Exemple du livre (3 etages, Fig. 17.14) : OSC = 0.54, ESC = 300 kWh/t.

Ports de sortie (2026-12-01, item 16 de la loop) : distillat et saumure sont
soutires du DERNIER etage, ou ils sont en equilibre de flash a Tc. Ils sortent
donc en liquide sature a T_bottom : P = Psat(Tc), h = h_liq(Tc) (eau pure,
CoolProp). HYPOTHESE DECLAREE : l'elevation du point d'ebullition de la saumure
(salinite) est negligee -- le port est de l'eau pure.

VALIDATION (test/Reference/test_vb132_msf.py, 23/12/2026)
--------------------------------------------------------
El-Dessouky, Alatiqi & Ettouney, Desalination 115 (1998) 155-179 : eau de mer
42 000 ppm, 90 -> 40 degC, cp = 4,18 kJ/kg/K, vapeur vive a 100 degC (2256 kJ/kg),
pertes 2 K, pincement au condenseur 3 K. Calcule / publie :
* 23 etages (p. 165, page 11 du PDF) : eau de mer 11,22 / 11,22 kg/kg, saumure
  10,22 / 10,22 kg/kg a 46 109 / 46 106,6 ppm ; GOR 6,70 / 6,7 avec
  `GOR_model = 'pertes_1998'` ;
* 1 etage (p. 162-163, pages 8 et 9) : 11,53 / 11,54 kg/kg, 45 987 / 45 984,8 ppm,
  GOR 0,851 / 0,85 avec la meme option.
DEFAUT DE LA LOI PAR DEFAUT : GOR = n_stages x 0,617 croit sans limite. Elle est
calee sur les 3 etages de Gicquel ; a 23 etages elle donne 14,2 pour 6,7 publie
(+112 %), a 1 etage 0,617 pour 0,85 (-27 %). `GOR_model = 'pertes_1998'` applique
l'eq. (16) p. 165 :
    GOR = (Tt - Tc) Lv_vapeur / [((Tt - Tc)/n + dT_loss_K + TTD_cond_K) Lv]
qui plafonne quand n croit. Elle demande `dT_loss_K` et `TTD_cond_K` (donnees de
conception, sans defaut) et `Lv_eff_kJ_kg` = chaleur latente de la vapeur vive.
L'ancienne loi reste le defaut : les scenes enregistrees ne changent pas.
LIMITE : installation a passage unique ; le recyclage de saumure n'est pas modelise.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from CoolProp.CoolProp import PropsSI
import pandas as pd


class Object:
    INTERFACE = {
        'titre': 'Dessalement par détentes successives (MSF)',
        'entrees': ['Seawater_Inlet'], 'sorties': ['Distillate_Outlet', 'Brine_Outlet'],
        'parametres': [
            {'k': 'mdot_distillate', 'l': "Débit d'eau douce visé", 'u': 'kg/s', 'defaut': 1.0},
            {'k': 'n_stages', 'l': "Nombre d'étages", 'u': '-', 'defaut': 3},
            {'k': 'T_top_degC', 'l': 'Température de tête de saumure', 'u': '°C', 'defaut': 90.0},
            {'k': 'T_bottom_degC', 'l': 'Température basse', 'u': '°C', 'defaut': 40.0},
            {'k': 'cp_brine_kJ_kgK', 'l': 'Chaleur massique de la saumure', 'u': 'kJ/kg/K', 'defaut': 4.0},
            {'k': 'stage_effectiveness', 'l': 'Efficacité de récupération par étage', 'u': '-', 'defaut': 0.617},
            {'k': 'P_flash_bar', 'l': 'Pression de référence côté flash', 'u': 'bar', 'defaut': 0.7},
            {'k': 'Lv_eff_kJ_kg', 'l': 'Chaleur latente effective de la vapeur vive', 'u': 'kJ/kg', 'defaut': 2000.0},
            {'k': 'dT_loss_K', 'l': 'Pertes thermodynamiques par étage (modèle pertes_1998)', 'u': 'K', 'defaut': None},
            {'k': 'TTD_cond_K', 'l': 'Pincement au condenseur (modèle pertes_1998)', 'u': 'K', 'defaut': None},
        ],
        'choix': [{'k': 'GOR_model', 'l': 'Loi du GOR', 'options': ['par_etage', 'pertes_1998'], 'defaut': 'par_etage'}],
        'resultats': [
            {'k': 'mdot_brine_recycle', 'l': 'Débit de saumure recirculée', 'u': 'kg/s'},
            {'k': 'mdot_steam', 'l': 'Débit de vapeur vive', 'u': 'kg/s'},
            {'k': 'GOR', 'l': 'Gain output ratio', 'u': '-'},
            {'k': 'OSC', 'l': 'Consommation spécifique de vapeur', 'u': 'kg/kg'},
            {'k': 'ESC_kWh_per_t', 'l': "Consommation spécifique d'énergie", 'u': 'kWh/t'},
            {'k': 'flash_per_stage', 'l': 'Distillat par étage', 'u': 'kg/s'},
        ],
    }

    def __init__(self):
        self.Timestamp = None

        # --- Ports ---
        self.Seawater_Inlet = FluidPort(fluid='water')
        self.Distillate_Outlet = FluidPort(fluid='water')
        self.Brine_Outlet = FluidPort(fluid='water')

        # --- Entrees ---
        self.mdot_distillate = 1.0     # kg/s d'eau douce visee
        self.n_stages = 3
        self.T_top_degC = 90.0         # temperature de tete de saumure Tt
        self.T_bottom_degC = 40.0      # temperature basse Tc
        self.cp_brine_kJ_kgK = 4.0
        self.stage_effectiveness = 0.617  # GOR = n_stages * eff (recuperation par etage)
        self.P_flash_bar = 0.7         # pression de reference cote flash (pour Lv)
        self.Lv_eff_kJ_kg = 2000.0     # chaleur latente effective vapeur vive (couple OSC/ESC livre)
        # Loi du GOR : 'par_etage' (historique, n x efficacite) ou 'pertes_1998'
        # (El-Dessouky 1998 eq. 16, exige dT_loss_K et TTD_cond_K)
        self.GOR_model = 'par_etage'
        self.dT_loss_K = None
        self.TTD_cond_K = None

        # --- Sorties ---
        self.mdot_brine_recycle = None
        self.mdot_steam = None
        self.GOR = None                # gain output ratio = distillat / vapeur vive
        self.OSC = None
        self.ESC_kWh_per_t = None
        self.flash_per_stage = None    # distillat par etage (kg/s)
        self.df = []

    def _verifier_loi_gor(self):
        """Refus nommes de la loi du GOR ; les resultats precedents sont vides."""
        message = None
        if self.GOR_model not in ('par_etage', 'pertes_1998'):
            message = ("MSF: GOR_model = %r inconnu ('par_etage' ou 'pertes_1998')"
                       % (self.GOR_model,))
        elif self.GOR_model == 'pertes_1998':
            for nom in ('dT_loss_K', 'TTD_cond_K'):
                valeur = getattr(self, nom)
                if valeur is None or not valeur >= 0:
                    message = ("MSF: %s = %r, attendu >= 0 K avec "
                               "GOR_model = 'pertes_1998'" % (nom, valeur))
                    break
        if message:
            for nom in ('mdot_brine_recycle', 'mdot_steam', 'GOR', 'OSC',
                        'ESC_kWh_per_t', 'flash_per_stage'):
                setattr(self, nom, None)
            self.df = []
            raise ValueError(message)

    def calculate(self):
        self._verifier_loi_gor()
        if self.n_stages < 1:
            raise ValueError("MSF: n_stages >= 1")
        if self.T_top_degC <= self.T_bottom_degC:
            raise ValueError("MSF: T_top doit etre > T_bottom")

        # --- Chaleur latente du flash ---
        Lv = PropsSI('H', 'P', self.P_flash_bar * 1e5, 'Q', 1, 'water') - \
            PropsSI('H', 'P', self.P_flash_bar * 1e5, 'Q', 0, 'water')

        # --- Saumure recirculee necessaire pour flasher m_distillate sur Tt->Tc ---
        dT = self.T_top_degC - self.T_bottom_degC
        self.mdot_brine_recycle = self.mdot_distillate * Lv / (self.cp_brine_kJ_kgK * 1000.0 * dT)
        self.flash_per_stage = self.mdot_distillate / self.n_stages

        # --- Performance : GOR croit avec le nombre d'etages (recuperation) ---
        if self.GOR_model == 'pertes_1998':
            # El-Dessouky et al. 1998, eq. (16) p. 165
            self.GOR = (dT * self.Lv_eff_kJ_kg * 1000.0
                        / ((dT / self.n_stages + self.dT_loss_K + self.TTD_cond_K) * Lv))
        else:
            self.GOR = self.n_stages * self.stage_effectiveness
        self.mdot_steam = self.mdot_distillate / self.GOR
        self.OSC = 1.0 / self.GOR
        self.ESC_kWh_per_t = self.OSC * self.Lv_eff_kJ_kg / 3.6

        # --- Ports (bilan de matiere : alimentation ~ distillat + purge) ---
        self.Seawater_Inlet.F = self.mdot_brine_recycle
        self.Distillate_Outlet.F = self.mdot_distillate
        self.Brine_Outlet.F = self.mdot_brine_recycle - self.mdot_distillate
        T_c = self.T_bottom_degC + 273.15
        P_c = PropsSI('P', 'T', T_c, 'Q', 0, 'water')
        h_c = PropsSI('H', 'T', T_c, 'Q', 0, 'water')
        for port in (self.Distillate_Outlet, self.Brine_Outlet):
            port.fluid = 'water'
            port.P = P_c
            port.h = h_c

        self.df = pd.DataFrame(
            {'MSF': [
                self.Timestamp,
                self.n_stages,
                round(self.mdot_distillate, 4),
                round(self.mdot_steam, 4),
                round(self.mdot_brine_recycle, 3),
                round(self.GOR, 3),
                round(self.OSC, 3),
                round(self.ESC_kWh_per_t, 1),
                round(self.T_top_degC, 1),
                round(self.T_bottom_degC, 1),
            ]},
            index=['Timestamp', 'n_stages', 'distillate_kg_s', 'live_steam_kg_s',
                   'brine_recycle_kg_s', 'GOR', 'OSC', 'ESC_kWh_per_t', 'T_top_C', 'T_bottom_C'])
