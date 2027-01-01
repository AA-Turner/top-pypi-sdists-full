"""Gasifier -- gazeification de la biomasse (gazeifieur downdraft / co-courant).

Reproduit la conversion thermochimique de la biomasse decrite par R. Gicquel,
"Energy Systems", chap. 16 (New and renewable thermal energy cycles), section
"Modeling thermochemical conversion" / "Example of lack of air combustion
(gasifier)" (p. 462-467, classe Thermoptim `BiomassCombustion`).

La gazeification = oxydation PARTIELLE (defaut d'air, facteur d'air lambda < 1)
d'une ressource organique (principalement de la cellulose C6H10O5) qui produit un
GAZ DE SYNTHESE riche en CO et H2. Le livre decrit quatre etapes physiques
(sechage -> pyrolyse -> combustion du carbone -> reduction de CO2/H2O par le
carbone), dont le PCI du syngas vaut ~70-75 % de celui de la biomasse initiale.

Modele (type BILAN / equilibre, comme Reformer / Combustion d'ESM -- pas de
cinetique detaillee) : gazeifieur d'EQUILIBRE downdraft, resolu par mol de
carbone de la biomasse seche CH_h O_o :

    CH_h O_o + w H2O + a (O2 + 3.76 N2)
        -> n_H2 H2 + n_CO CO + n_CO2 CO2 + n_CH4 CH4 + n_H2O H2O + 3.76 a N2

- Bilans atomiques C / H / O / N (conservation exacte : masses molaires derivees
  des masses ATOMIQUES).
- Fermeture par l'equilibre water-gas shift CO + H2O <-> CO2 + H2 a la temperature
  de reaction (quenching, 900 C par defaut = valeur du livre).
- Le methane residuel n'est pas predit par l'equilibre a 900 C (l'equilibre le
  reforme quasi-totalement) alors que le gaz reel en contient 3-5 % : il est donc
  fixe par un parametre `x_CH4_per_C` (rendement CH4, kinetique), exactement comme
  le livre traite empiriquement le taux de dissociation du CO2 et la fraction
  d'humidite reagissante.

Convention Python (patron ThermodynamicCycles) :
    Biomass_Inlet = biomasse seche (+ humidite)   (port, masse)
    Air_Inlet     = air comburant                 (port, masse)
    Syngas_Outlet = gaz de synthese brut          (port, masse)

VALIDATION (test/Reference/test_vb132_gasifier.py, 23/12/2026)
-------------------------------------------------------------
Compositions en % vol. sec, calcule / publie ; toute l'humidite reagit
(`moisture_reactive_frac = 1`), CH4 impose a la valeur publiee (donnee de la
classe). Ce sont d'autres MODELES d'equilibre, pas des mesures.
* Jarungthammachote & Dutta, Energy 32 (2007) 1660-1669, p. 1666-1667 (pages 7
  et 8 du PDF), dechets CH1,5932 O0,5758 N0,0444, m = 0,444 mol O2/mol C :
      sec, 1374,0 K             : H2 15,58 / 16,04 ; CO 25,68 / 25,01 ;
                                  CO2 5,55 / 6,00 ; N2 53,05 / 52,80
      40 % d'humidite, 1064,3 K : H2 19,90 / 20,11 ; CO 12,32 / 12,01 ;
                                  CO2 15,58 / 15,74 ; N2 50,34 / 50,25
  PCI 4,97 / 4,93 et 4,37 / 4,42 MJ/Nm3.
* Zainal et al., Energy Conv. Manag. 42 (2001) 1499-1515, Table 5 p. 1513
  (page 15 du PDF), bois CH1,44 O0,66, 20 % d'humidite, 800 degC : H2 19,92 /
  21,06 ; CO 19,75 / 19,61 ; CO2 12,34 / 12,01 ; N2 47,35 / 46,68. Le debit
  d'air n'est pas publie : il est tire du N2 imprime. La composition imprimee ne
  ferme pas ses propres bilans (H2O/C = 0,36 par H, 0,41 par O), d'ou l'ecart
  sur H2.
ECART AU REEL, meme table : gaz MESURE H2 15,23, CO 23,04, CO2 16,42 % ;
l'equilibre surestime H2 de 4,7 points et sous-estime CO de 3,3 points.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from math import exp, sqrt
import pandas as pd

# -- Masses atomiques (kg/mol) -> conservation exacte de la masse a travers les
#    reactions (les atomes se conservent) --
_M_C = 12.011e-3
_M_H = 1.008e-3
_M_O = 15.999e-3
_M_N = 14.007e-3
_M_H2 = 2 * _M_H              # 2.016e-3
_M_CO = _M_C + _M_O           # 28.010e-3
_M_CO2 = _M_C + 2 * _M_O      # 44.009e-3
_M_CH4 = _M_C + 4 * _M_H      # 16.043e-3
_M_H2O = 2 * _M_H + _M_O      # 18.015e-3
_M_N2 = 2 * _M_N              # 28.014e-3
_M_O2 = 2 * _M_O              # 31.998e-3
_M_AIR = 0.79 * _M_N2 + 0.21 * _M_O2   # ~28.85e-3

# -- PCI molaires (kJ/mol) des especes combustibles du syngas --
_LHV_H2 = 241.8
_LHV_CO = 283.0
_LHV_CH4 = 802.3


def wgs_Kp(T_K):
    """Constante d'equilibre du water-gas shift CO + H2O <-> CO2 + H2.

    Correlation usuelle : ln Kp = 4577.8/T - 4.33 (identique au module Reformer).
    WGS exothermique -> Kp decroit avec T. Kp(900 C) ~ 0.65.
    """
    return exp(4577.8 / T_K - 4.33)


def channiwala_HHV_MJkg(C, H, O, N=0.0, S=0.0, ash=0.0):
    """PCS (HHV) d'un combustible solide par la correlation de Channiwala & Parikh
    (2002), a partir de l'analyse elementaire en % MASSIQUES (base seche).

        HHV = 0.3491 C + 1.1783 H + 0.1005 S - 0.1034 O - 0.0151 N - 0.0211 ash
    (MJ/kg). Valide pour un large eventail de biomasses/charbons.
    """
    return (0.3491 * C + 1.1783 * H + 0.1005 * S
            - 0.1034 * O - 0.0151 * N - 0.0211 * ash)


class Object:
    INTERFACE = {'titre': "Gazéifieur de biomasse à l'air (équilibre du gaz à l'eau)", 'entrees': ['Biomass_Inlet', 'Air_Inlet'], 'sorties': ['Syngas_Outlet'], 'parametres': [{'k': 'mdot_biomass_dry', 'l': 'Débit de biomasse sèche', 'u': 'kg/s', 'defaut': None}, {'k': 'C_atoms', 'l': 'Atomes de C de la biomasse sèche', 'u': '', 'defaut': 6.0}, {'k': 'H_atoms', 'l': 'Atomes de H de la biomasse sèche', 'u': '', 'defaut': 10.0}, {'k': 'O_atoms', 'l': 'Atomes de O de la biomasse sèche', 'u': '', 'defaut': 5.0}, {'k': 'moisture', 'l': 'Humidité massique de la biomasse', 'u': '', 'defaut': 0.5}, {'k': 'equivalence_ratio', 'l': "Rapport d'équivalence air", 'u': '', 'defaut': 0.33}, {'k': 'x_CH4_per_C', 'l': 'Rendement en CH4', 'u': 'mol/mol C', 'defaut': 0.09}, {'k': 'T_gasif_degC', 'l': 'Température de gazéification', 'u': '°C', 'defaut': 900.0}], 'choix': [], 'resultats': [{'k': 'syngas_vol_dry', 'l': 'Composition du gaz sec', 'u': '%vol'}, {'k': 'syngas_flow_dry_Nm3s', 'l': 'Débit de gaz sec', 'u': 'Nm³/s'}, {'k': 'LHV_syngas_dry_MJNm3', 'l': 'PCI du gaz sec', 'u': 'MJ/Nm³'}, {'k': 'LHV_biomass_MJkg', 'l': 'PCI de la biomasse', 'u': 'MJ/kg'}, {'k': 'cold_gas_efficiency', 'l': 'Rendement gaz froid', 'u': ''}, {'k': 'air_fuel_stoich', 'l': 'Pouvoir comburivore', 'u': 'kg/kg'}]}

    def __init__(self):
        self.Timestamp = None

        self.Biomass_Inlet = FluidPort(fluid='water')   # port nominal (masse)
        self.Air_Inlet = FluidPort(fluid='air')
        self.Syngas_Outlet = FluidPort(fluid='air')   # remplace par une composition au calcul

        # --- Composition elementaire de la biomasse SECHE (nombre d'atomes) ---
        #     Defaut = cellulose C6H10O5 (le livre : "principalement de la cellulose").
        self.C_atoms = 6.0
        self.H_atoms = 10.0
        self.O_atoms = 5.0
        self.N_atoms = 0.0

        # --- Debit d'alimentation : biomasse SECHE (kg/s) OU flux de carbone (mol/s) ---
        self.mdot_biomass_dry = None    # kg/s (base seche)
        self.n_C_in = None              # mol/s de carbone (prioritaire si defini)

        # --- Parametres du gazeifieur ---
        self.moisture = 0.5             # fraction MASSIQUE d'eau de la biomasse humide (livre 50 %)
        self.moisture_reactive_frac = 0.5   # fraction de l'humidite participant a la reaction (livre 50 %)
        self.equivalence_ratio = 0.33   # ER = air reel / air stoechiometrique (lambda) ; < 1 = gazeification
        self.x_CH4_per_C = 0.09         # rendement CH4 (mol CH4 / mol C) -- kinetique, non predit par l'equilibre
        self.T_gasif_degC = 900.0       # temperature de reaction / quenching (livre 900 C)
        self.P_atm = 1.0                # pression (atm) -- WGS insensible a P (dn=0)

        # --- Sorties : especes du syngas (mol/s) ---
        self.n_H2 = None
        self.n_CO = None
        self.n_CO2 = None
        self.n_CH4 = None
        self.n_H2O = None               # eau dans le gaz brut (reactif restant + humidite inerte)
        self.n_N2 = None

        # --- Indicateurs ---
        self.syngas_vol_dry = None      # dict %vol base seche (H2/CO/CO2/CH4/N2)
        self.syngas_flow_dry_Nm3s = None  # debit volumique normal du syngas sec (Nm3/s)
        self.LHV_syngas_raw_MJkg = None # PCI du gaz brut humide (MJ/kg) -- base du livre (3.4)
        self.LHV_syngas_dry_MJNm3 = None# PCI base seche (MJ/Nm3) -- Table 16.2 (4-6)
        self.HHV_biomass_MJkg = None
        self.LHV_biomass_MJkg = None
        self.cold_gas_efficiency = None # PCI(syngas)/PCI(biomasse) -- livre 70-75 %
        self.air_fuel_stoich = None     # kg air / kg biomasse seche a la stoechiometrie
        self.lambda_air = None          # facteur d'air (= equivalence_ratio)
        self.Kp_wgs = None
        self.char_free = True           # hypothese : conversion complete du carbone (pas de char)
        self.df = []

    def calculate(self):
        # --- Rapports atomiques par mol de carbone (base seche) ---
        nC, nH, nO, nN = self.C_atoms, self.H_atoms, self.O_atoms, self.N_atoms
        if nC <= 0:
            raise ValueError("Gasifier: la biomasse doit contenir du carbone (C_atoms > 0)")
        h = nH / nC          # H/C atomique
        o = nO / nC          # O/C atomique
        n_ratio = nN / nC    # N/C atomique
        M_per_C = _M_C + h * _M_H + o * _M_O + n_ratio * _M_N   # kg de biomasse seche par mol C

        # --- Flux de carbone (mol/s) ---
        if self.n_C_in is not None:
            n_C = self.n_C_in
        elif self.mdot_biomass_dry is not None:
            n_C = self.mdot_biomass_dry / M_per_C
        else:
            n_C = 1.0        # base de calcul par mol de carbone

        # --- Humidite : mol H2O par mol C (totale, reactive, inerte) ---
        if not (0.0 <= self.moisture < 1.0):
            raise ValueError("Gasifier: moisture (fraction massique) doit etre dans [0, 1[")
        m_water_per_C = M_per_C * self.moisture / (1.0 - self.moisture)   # kg eau / mol C
        w_tot = m_water_per_C / _M_H2O
        w = self.moisture_reactive_frac * w_tot     # participe a l'equilibre
        w_inert = w_tot - w                          # vaporisee, portee inerte dans le gaz brut

        # --- Air : O2 stoechiometrique (combustion complete) et O2 reel ---
        a_stoich = 1.0 + h / 4.0 - o / 2.0           # mol O2 / mol C pour C->CO2, H->H2O
        if a_stoich <= 0:
            raise ValueError("Gasifier: biomasse trop oxygenee (O2 stoechiometrique <= 0)")
        ER = self.equivalence_ratio
        if not (0.0 < ER < 1.0):
            raise ValueError("Gasifier: equivalence_ratio (lambda) doit etre dans ]0, 1[ (gazeification = defaut d'air)")
        a = ER * a_stoich
        n_N2_air = 3.76 * a

        T_K = self.T_gasif_degC + 273.15
        self.Kp_wgs = wgs_Kp(T_K)
        K1 = self.Kp_wgs

        # --- CH4 fixe (rendement kinetique) ---
        nCH4 = self.x_CH4_per_C
        if nCH4 < 0 or nCH4 >= 1.0:
            raise ValueError("Gasifier: x_CH4_per_C doit etre dans [0, 1[ (mol CH4 / mol C)")

        # --- Fermeture WGS : quadratique en n_CO ---
        #   Especes reactives (par mol C) : H2, CO, CO2, CH4(fixe), H2O.
        #   Bilans : C: nCO+nCO2+nCH4=1 ; H: 2nH2+2nH2O+4nCH4 = h+2w ; O: nCO+2nCO2+nH2O = o+w+2a
        #   WGS : nCO2*nH2 = K1*nCO*nH2O
        H_pool = h + 2.0 * w - 4.0 * nCH4
        O_pool = o + w + 2.0 * a
        C1 = 1.0 - nCH4                         # nCO + nCO2
        B = O_pool - 2.0 * (1.0 - nCH4)         # nH2O = B + nCO
        D = H_pool / 2.0 - B                    # nH2 = D - nCO
        if H_pool < 0:
            raise ValueError("Gasifier: hydrogene insuffisant pour le CH4 impose (reduire x_CH4_per_C)")

        # (C1 - nCO)(D - nCO) = K1 * nCO * (B + nCO)
        # (1 - K1) nCO^2 - (C1 + D + K1 B) nCO + C1 D = 0
        Aq = 1.0 - K1
        Bq = -(C1 + D + K1 * B)
        Cq = C1 * D
        n_CO = None
        if abs(Aq) < 1e-12:                      # K1 ~ 1 -> equation lineaire
            if abs(Bq) > 1e-15:
                n_CO = -Cq / Bq
        else:
            disc = Bq * Bq - 4.0 * Aq * Cq
            if disc < 0:
                raise ValueError("Gasifier: pas de solution reelle (verifier ER / humidite / CH4)")
            for root in sorted([(-Bq + sqrt(disc)) / (2.0 * Aq),
                                (-Bq - sqrt(disc)) / (2.0 * Aq)]):
                nCO2_ = C1 - root
                nH2O_ = B + root
                nH2_ = D - root
                if root > 0 and nCO2_ >= -1e-9 and nH2O_ >= -1e-9 and nH2_ >= -1e-9:
                    n_CO = root
                    break
        if n_CO is None:
            raise ValueError("Gasifier: aucune racine physique (composition incoherente)")

        n_CO2 = C1 - n_CO
        n_H2O_react = B + n_CO
        n_H2 = D - n_CO
        if min(n_CO2, n_H2O_react, n_H2) < -1e-9:
            raise ValueError("Gasifier: composition non physique (mole negative)")

        # --- Passage aux flux reels (x n_C) ; le gaz brut porte l'humidite inerte ---
        self.n_H2 = n_H2 * n_C
        self.n_CO = n_CO * n_C
        self.n_CO2 = n_CO2 * n_C
        self.n_CH4 = nCH4 * n_C
        self.n_N2 = (n_N2_air + 0.5 * n_ratio) * n_C   # N2 de l'air + N du combustible (-> N2)
        self.n_H2O = (n_H2O_react + w_inert) * n_C

        # --- Composition en volume, base seche (H2O exclue) ---
        n_dry = self.n_H2 + self.n_CO + self.n_CO2 + self.n_CH4 + self.n_N2
        self.syngas_vol_dry = {
            'H2': 100.0 * self.n_H2 / n_dry,
            'CO': 100.0 * self.n_CO / n_dry,
            'CO2': 100.0 * self.n_CO2 / n_dry,
            'CH4': 100.0 * self.n_CH4 / n_dry,
            'N2': 100.0 * self.n_N2 / n_dry,
        }

        # --- Energie : PCI du syngas (especes combustibles) ---
        LHV_flow_kW = (self.n_H2 * _LHV_H2 + self.n_CO * _LHV_CO + self.n_CH4 * _LHV_CH4)  # kJ/s = kW
        # masse du gaz brut (humide) et volume normal (base seche)
        m_raw = (self.n_H2 * _M_H2 + self.n_CO * _M_CO + self.n_CO2 * _M_CO2
                 + self.n_CH4 * _M_CH4 + self.n_H2O * _M_H2O + self.n_N2 * _M_N2)   # kg/s
        n_tot = n_dry + self.n_H2O
        vol_dry_Nm3s = n_dry * 22.414e-3        # Nm3/s (base seche)
        self.syngas_flow_dry_Nm3s = vol_dry_Nm3s
        self.LHV_syngas_raw_MJkg = (LHV_flow_kW / 1000.0) / m_raw if m_raw > 0 else 0.0
        self.LHV_syngas_dry_MJNm3 = (LHV_flow_kW / 1000.0) / vol_dry_Nm3s if vol_dry_Nm3s > 0 else 0.0

        # --- PCS/PCI de la biomasse (analyse elementaire massique, base seche) ---
        m_bio = _M_C + h * _M_H + o * _M_O + n_ratio * _M_N     # kg par mol C
        C_pc = 100.0 * _M_C / m_bio
        H_pc = 100.0 * (h * _M_H) / m_bio
        O_pc = 100.0 * (o * _M_O) / m_bio
        N_pc = 100.0 * (n_ratio * _M_N) / m_bio
        self.HHV_biomass_MJkg = channiwala_HHV_MJkg(C_pc, H_pc, O_pc, N_pc)
        # PCI = PCS - chaleur latente de l'eau formee (9 kg H2O / kg H, hfg 2.442 MJ/kg)
        self.LHV_biomass_MJkg = self.HHV_biomass_MJkg - 0.2198 * H_pc

        # --- Efficacite gaz froid (cold gas efficiency) ---
        P_biomass_kW = n_C * m_bio * self.LHV_biomass_MJkg * 1000.0   # kW
        self.cold_gas_efficiency = LHV_flow_kW / P_biomass_kW if P_biomass_kW > 0 else 0.0

        # --- Air / stoechiometrie ---
        self.air_fuel_stoich = a_stoich * 4.76 * _M_AIR / m_bio       # kg air / kg biomasse seche
        self.lambda_air = ER

        # --- Bilan atomique interne (conservation C/H/O/N) ---
        C_in = n_C
        C_out = self.n_CO + self.n_CO2 + self.n_CH4
        H_in = (h + 2.0 * w_tot) * n_C
        H_out = 2.0 * self.n_H2 + 4.0 * self.n_CH4 + 2.0 * self.n_H2O
        O_in = (o + w_tot + 2.0 * a) * n_C
        O_out = self.n_CO + 2.0 * self.n_CO2 + self.n_H2O
        self._atom_balance_ok = (abs(C_in - C_out) < 1e-9 * max(1.0, n_C)
                                 and abs(H_in - H_out) < 1e-9 * max(1.0, n_C)
                                 and abs(O_in - O_out) < 1e-9 * max(1.0, n_C))

        # --- Peuplement des ports (masse) ; conservation entree = sortie ---
        m_biomass_dry = n_C * m_bio
        m_moisture = w_tot * n_C * _M_H2O
        m_air = a * n_C * (_M_O2 + 3.76 * _M_N2)
        self.Biomass_Inlet.F = m_biomass_dry + m_moisture
        self.Air_Inlet.F = m_air
        self.Syngas_Outlet.F = m_raw
        # Port de sortie (item 16, 2026-12-01) : il etait declare fluid='air',
        # ce qui est FAUX pour un gaz de synthese. La composition voyage comme
        # DONNEE (base molaire, gaz brut humide), avec P et T de reaction.
        # h N'EST PAS CALCULEE, ecart declare : CoolProp borne CO a 500 K et
        # CH4 a 625 K, sous les 900 C du gazeifieur ; une voie d'enthalpie de
        # gaz parfait haute temperature (thermo/chemicals) reste a brancher.
        self.Syngas_Outlet.set_composition(
            {'H2': self.n_H2 / n_tot, 'CO': self.n_CO / n_tot,
             'CO2': self.n_CO2 / n_tot, 'CH4': self.n_CH4 / n_tot,
             'H2O': self.n_H2O / n_tot, 'N2': self.n_N2 / n_tot},
            basis='mole', P=self.P_atm * 101325.0, F=m_raw)
        self.Syngas_Outlet.T = self.T_gasif_degC + 273.15
        self._mass_balance_ok = abs(
            (m_biomass_dry + m_moisture + m_air) - m_raw) < 1e-9 * max(1.0, m_raw)

        self.df = pd.DataFrame(
            {'Gasifier': [
                self.Timestamp,
                round(n_C * 3600.0, 4),
                round(self.lambda_air, 4),
                round(self.T_gasif_degC, 1),
                round(self.syngas_vol_dry['H2'], 2),
                round(self.syngas_vol_dry['CO'], 2),
                round(self.syngas_vol_dry['CO2'], 2),
                round(self.syngas_vol_dry['CH4'], 2),
                round(self.syngas_vol_dry['N2'], 2),
                round(self.LHV_syngas_raw_MJkg, 3),
                round(self.LHV_syngas_dry_MJNm3, 3),
                round(self.LHV_biomass_MJkg, 3),
                round(100.0 * self.cold_gas_efficiency, 2),
            ]},
            index=['Timestamp', 'C_in_mol_h', 'lambda_air', 'T_gasif_degC',
                   'H2_%vol_dry', 'CO_%vol_dry', 'CO2_%vol_dry', 'CH4_%vol_dry', 'N2_%vol_dry',
                   'LHV_syngas_raw_MJ_kg', 'LHV_syngas_dry_MJ_Nm3', 'LHV_biomass_MJ_kg',
                   'cold_gas_efficiency_%'])
