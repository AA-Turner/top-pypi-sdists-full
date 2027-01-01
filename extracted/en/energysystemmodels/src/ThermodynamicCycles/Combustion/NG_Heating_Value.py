"""Pouvoirs calorifiques, densite et indice de Wobbe d'un gaz naturel.

Methode de sommation (ISO 6976) : Hs = somme x_i Hs_i, Z = 1 - (somme x_i
sqrt(b_i))^2, PCS volumique = Hs P / (R T Z), aux conditions normales
0 degC et 1,01325 bar.

VALIDATION (test/Combustion/test_ng_heating_value_dewerdt_1984.py, 07/12/2026)
-----------------------------------------------------------------------------
Dewerdt, *Combustibles gazeux -- Gaz naturel*, Techniques de l'Ingenieur
A 1 755 (1984) (`dewerdt_1984_a1755`), relu sur l'image des pages :
* exemple resolu p. 6 (CH4 0,8130 ; C2H6 0,0475 ; C3H8 0,0487 ; n-C4H10
  0,0242 ; i-C4H10 0,0241 ; N2 0,0425) : somme x Hs = 1 047,44 kJ/mol,
  Z = 0,99608, PCS = 46,9157 MJ/m3 (13,032 kWh/m3) ;
* tableau 1 p. 3 : PCS de 6 gaz distribues en France (Lacq 11,225 ...
  Arzew 12,417 kWh/m3).
**Ecart DECLARE du jeu par defaut** (table ``data``, attribuee a ISO 6976
a 15 degC par test_NG_Heating_Value.py ; norme NON detenue) :
46,822 MJ/m3 pour 46,916 sur l'exemple (-0,20 %) ; somme x Hs 1 046,08 pour
1 047,44 (-0,13 %) et Z 0,99677 pour 0,99608. Ses Hs et b ne sont PAS ceux
de 0 degC (methane 891,56 kJ/mol et sqrt(b) 0,0447 contre 892,70 et 0,0490
au tableau 2) alors que le volume est calcule a 0 degC : references de
temperature melangees. Non corrige (scenes et classeurs existants) :
**option** ``reference='atg_1983_0C'`` = constantes du tableau 2 p. 3
(ATG 1983, 1,01325 bar, 273,15 K ; sqrt(b_i) = sqrt(1 - Z_i)). Avec elle :
exemple a 2,4e-5 (46,9146 MJ/m3 ; le volume molaire de R T / P differe de
1,2e-5 des 22,41383 L du texte), Z 0,996088 ; 6 gaz du tableau 1 a 0,1 %
(Ekofisk : C5+ compte en n-pentane). Constituant absent du tableau 2
(H2, n-hexane) : refuse dans cette option. Cp non concerne.
Scene PyqtSimulator « Pouvoir calorifique du gaz naturel (Dewerdt 1984 TI A
1755) » (famille « 4 - Composants et utilites »), noeud 715.
"""

import copy
import pandas as pd
import re
from typing import List

#: Tableau 2 p. 3 de Dewerdt (TI A 1 755, 1984), constantes ATG 1983 a
#: 1,01325 bar et 273,15 K : formule -> (Hi kJ/mol, Hs kJ/mol, Z_i).
ATG_1983_0C = {
    "CH4": (802.56, 892.70, 0.9976),
    "C2H6": (1428.35, 1563.55, 0.9900),
    "C3H8": (2044.64, 2224.86, 0.9788),
    "n-C4H10": (2657.74, 2883.04, 0.9572),
    "i-C4H10": (2649.42, 2874.70, 0.9583),
    "n-C5H12": (3272.95, 3543.30, 0.9184),
    "i-C5H12": (3264.94, 3535.30, 0.9370),
    "neo-C5H12": (3253.40, 3523.75, 0.9430),
    "CO2": (0.0, 0.0, 0.9925),
    "N2": (0.0, 0.0, 0.9995),
}


class NG_Heating_Value:

    # Masse atomique en g/mol
    atomic_weights = {"C":12.011, "H":1.00794, "O":15.9994, "N":14.00674}

    @staticmethod
    def molar_mass(formula):
        """Calcule la masse molaire d'une formule chimique simple (C,H,O,N)"""
        formula_clean = formula.replace("n-","").replace("i-","").replace("neo-","")
        matches = re.findall(r'([CHON])(\d*)', formula_clean)
        mass = 0
        for elem, num in matches:
            n = int(num) if num else 1
            mass += NG_Heating_Value.atomic_weights[elem] * n
        return mass

    # Données des composants
    data = [
        ["Methane", "CH4", 891.56, 802.69, 0.0447,  2.232],
        ["Ethane", "C2H6", 1562.14, 1428.84, 0.0922, 1.756],
        ["Propane", "C3H8", 2221.10, 2043.37, 0.1338, 1.685],
        ["n-Butane", "n-C4H10", 2879.76, 2657.60, 0.1871,  1.731],
        ["i-Butane", "i-C4H10", 2870.58, 2648.42, 0.1789,  1.693],
        ["n-Pentane", "n-C5H12", 3538.60, 3272.00, 0.251,  2.313],
        ["i-Pentane", "i-C5H12", 3531.68, 3265.08, 0.228,  2.313],
        ["neo-Pentane", "neo-C5H12", 3517.43, 3250.83, 0.2121,  2.313],
        ["n-Hexane", "n-C6H14", 4198.24, 3887.21, 0.295,  2.259],
        ["Nitrogen", "N2", 0.0, 0.0, 0.0173,  1.025],
        ["Carbon dioxide", "CO2", 0.0, 0.0, 0.0748,  0.650],
        ["Hydrogen", "H2", 286.15, 241.72, -0.0048,  10.140]
    ]
    columns = ["Component","Formula","HHV","LHV","b_factor","Cp"]
    df = pd.DataFrame(data, columns=columns)

    class GasComponent:
        """Classe interne pour représenter un composant gazeux"""
        def __init__(self, formula: str, x: float):
            self.formula = formula
            self.x = x
            # Masse molaire
            self.M = NG_Heating_Value.molar_mass(formula)
            # Chercher les propriétés dans le DataFrame
            row = NG_Heating_Value.df.loc[NG_Heating_Value.df['Formula'] == formula]
            if not row.empty:
                self.HHV = row['HHV'].values[0]
                self.LHV = row['LHV'].values[0]
                self.b = row['b_factor'].values[0]
                self.Cp = row['Cp'].values[0]
            else:
                self.HHV = 0
                self.LHV = 0
                self.b = 0
                self.Cp = 0

    def __init__(self, comps: List['NG_Heating_Value.GasComponent'], reference=None):
        """``reference`` : None (jeu historique, defaut inchange) ou
        ``'atg_1983_0C'`` (tableau 2 de Dewerdt 1984, voir VALIDATION)."""
        self.reference = reference
        if reference is None:
            self.c = comps
        elif reference == 'atg_1983_0C':
            self.c = []
            for ci in comps:
                if ci.formula not in ATG_1983_0C:
                    raise ValueError(
                        "reference 'atg_1983_0C' : %s absent du tableau 2 de "
                        "Dewerdt 1984 (constituants : %s)"
                        % (ci.formula, ", ".join(ATG_1983_0C)))
                hi, hs, z = ATG_1983_0C[ci.formula]
                c2 = copy.copy(ci)
                c2.LHV, c2.HHV, c2.b = hi, hs, (1.0 - z) ** 0.5
                self.c.append(c2)
        else:
            raise ValueError("reference inconnue %r (None ou 'atg_1983_0C')" % (reference,))
        self.df = self.to_dataframe()

    def M_mix(self):
        return sum(ci.x * ci.M for ci in self.c)

    def Cp_mix(self):
        return sum(ci.x * ci.Cp for ci in self.c)

    def HHV_mol(self):
        return sum(ci.x * ci.HHV for ci in self.c)

    def LHV_mol(self):
        return sum(ci.x * ci.LHV for ci in self.c)

    def sum_b(self):
        return sum(ci.x * ci.b for ci in self.c)

    def Z(self):
        return 1 - self.sum_b()**2

    def to_dataframe(self):
        M = self.M_mix()
        Cp = self.Cp_mix()
        Hs = self.HHV_mol()
        Hi = self.LHV_mol()
        Z = self.Z()
        R = 8.314510
        P = 101.325
        T = 273.15
        M_AIR = 28.9626
        Z_AIR = 0.99958

        HHV_vol_MJ_Nm3 = Hs * P / (R * T)
        LHV_vol_MJ_Nm3 = Hi * P / (R * T)
        HHV_vol_real_MJ_Nm3 = HHV_vol_MJ_Nm3 / Z
        LHV_vol_real_MJ_Nm3 = LHV_vol_MJ_Nm3 / Z
        HHV_vol_kWh_Nm3 = HHV_vol_real_MJ_Nm3 / 3.6
        LHV_vol_kWh_Nm3 = LHV_vol_real_MJ_Nm3 / 3.6

        density = (P / (R * T)) * M
        density_real = density / Z
        d_rel = M / M_AIR
        relative_d_rel = d_rel * Z_AIR / Z

        HHV_mass_MJ_kg = Hs / M
        LHV_mass_MJ_kg = Hi / M

        Wobbe_index = HHV_vol_MJ_Nm3 / (d_rel ** 0.5)
        Wobbe_real = (HHV_vol_MJ_Nm3 / Z) / (relative_d_rel ** 0.5)

        data = [
            ["Cp", Cp, "J/kg/K"],
            ["Z mix", Z, "-"],
            ["HHV mass (PCS)", HHV_mass_MJ_kg, "MJ/kg"],
            ["LHV mass (PCI)", LHV_mass_MJ_kg, "MJ/kg"],
            ["HHV vol", HHV_vol_MJ_Nm3, "MJ/Nm3"],
            ["LHV vol", LHV_vol_MJ_Nm3, "MJ/Nm3"],
            ["HHV real", HHV_vol_real_MJ_Nm3, "MJ/Nm3"],
            ["LHV real", LHV_vol_real_MJ_Nm3, "MJ/Nm3"],
            ["HHV vol", HHV_vol_kWh_Nm3, "kWh/Nm3"],
            ["LHV vol", LHV_vol_kWh_Nm3, "kWh/Nm3"],
            ["Density", density, "kg/Nm3"],
            ["Density real", density_real, "kg/Nm3"],
            ["Relative density", d_rel, "-"],
            ["Relative density real", relative_d_rel, "-"],
            ["Wobbe index", Wobbe_index, "MJ/Nm3"],
            ["Wobbe real", Wobbe_real, "MJ/Nm3"],
        ]
        return pd.DataFrame(data, columns=["Property", "Value", "Unit"])


