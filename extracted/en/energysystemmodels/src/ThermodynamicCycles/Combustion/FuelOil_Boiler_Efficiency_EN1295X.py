"""Rendement d'une chaudiere fioul -- methode indirecte (pertes separees)
EN 12952-15 / EN 12953-11.

Meme usage que `NG_Boiler_Efficiency` et `SolidFuel_Boiler_Efficiency`
(parametres au constructeur, `calculate()` qui renvoie `df`, resultats en
attributs, ports eau `Inlet` / `Outlet` / `To`, port fumees `FG_Outlet`,
`plot()`).

Source : classeur de calcul « Fuel Oil boiler efficiency EN1295X -
rev20190718 » (registre : `en12952_15_boiler_excel_fuel_oil_2019`). Sa methode est
celle du classeur combustible solide restreinte a un combustible sans humidite
ni cendres : analyse elementaire C, H, O, N, S en fractions massiques, PCI en
kWh/kg fourni par le livreur, PCS deduit (HHV = LHV + 21832 H), debit en l/h
et masse volumique, CO en ppm sur sec, un seul flux d'air. Le modele est donc
une specialisation de `SolidFuel_Boiler_Efficiency`, dont il herite le bilan
et les proprietes (HumidGasMixturePort / CoolProp, Air_Pv_sat, IF97).

Ce qui differe du solide, repris du classeur fioul :

* pertes par rayonnement : 0,0113 * Q^0,7 (tubes d'eau, EN 12952-15) et
  0,0072 * Q^0,6 (tubes de fumees, EN 12953-11), Q en MW (Data!K5, K7) --
  les deux lois sont celles des normes (relues le 09/12/2026, voir VALIDATION) ;
* le debit de fioul est une donnee (classeur en mode direct) ; la chaleur
  utile, ou les ports eau, restent possibles comme pour le solide.

ECART AU CLASSEUR -- DOCUMENTE, CORRIGE ICI (sans effet sur son cas, qui ne
condense pas) : en cas de condensation, la perte « condensat » en base PCS
(G164 = E122 + E127) compte le sous-refroidissement du condensat (E122) comme
une PERTE, alors que cette chaleur est recuperee. Le modele ne compte en perte
que le condensat sortant a la temperature des fumees par rapport a T_ref
(E127), comme le classeur combustible solide.
"""
import pandas as pd

from ThermodynamicCycles.Combustion.SolidFuel_Boiler_Efficiency_EN1295X import SolidFuel_Boiler_Efficiency
from ThermodynamicCycles.References import cite


_CLASSEUR = 'en12952_15_boiler_excel_fuel_oil_2019'


class FuelOil_Boiler_Efficiency(SolidFuel_Boiler_Efficiency):
    """
    EN12952-15 / EN12953-11 indirect method efficiency of a fuel oil boiler.

    Exemple ::

        boiler = FuelOil_Boiler_Efficiency(
            fuel_composition={'C': 0.8571, 'H': 0.1387, 'O': 0.0010, 'N': 0.0009, 'S': 0.0023},
            fuel_LHV_kWh_kg=11.818, fuel_flow_l_h=6800, fuel_density_kg_l=0.81774,
            fuel_temperature_C=140, fuel_cp_kJ_kgK=2.0,
            flue_gas_temperature_C=140, O2_measured=0.03, CO_ppm=40,
            boiler_type='water_tube', design_useful_heat_kW=69000)
        boiler.calculate()
        print(boiler.df)

    VALIDATION (09/12/2026, VA72) -- statut PARTIEL : regles des normes,
    aucun exemple chiffre publie (les deux normes n'en donnent pas).
    * Pertes par rayonnement relues sur les normes (registre ``en12953_11``,
      ``en_12952_15``) : NF EN 12953-11:2003 eq. (8.5-4) p. 20,
      Q_RC = C Q_E^0,6, C = 0,0072 fioul et gaz naturel ; NF EN 12952-15:2003
      eq. (8.3-42) p. 40, Q_RC = C Q_N^0,7, C = 0,0113 fioul et gaz naturel.
      ``RADIATION_LAW`` les reprend a l'identique.
    * Ecart declare : la norme tubes de fumees prend la puissance thermique
      NOMINALE Q_E, la norme tubes d'eau la puissance utile MAXIMALE Q_N ; le
      modele prend ``design_useful_heat_kW`` dans les deux cas.
    * Le bilan complet reste confronte au seul classeur interne (cas fioul
      69 MW, test_FuelOil_Boiler_Efficiency_EN1295X.py).
    Test : test/Combustion/test_fuel_oil_boiler_rayonnement_normes_en1295x.py.
    * Exces d'air du fioul n. 2 par le CO2 (Kreider 2001, table 4.1.4, p. PDF 212) et analyse des fumees en option
      (Siegert, CO, coherence) : test/Reference/test_vb164_combustion_et_eclairage.py, formules dans ``FlueGasAnalysis``.
    """

    # Data!K5, K7 : (constante, exposant), Q en MW
    RADIATION_LAW = {
        'water_tube': (0.0113, 0.7),   # EN 12952-15
        'fire_tube': (0.0072, 0.6),    # EN 12953-11
    }

    OIL_KEYS = ('C', 'H', 'O', 'N', 'S')

    citations = {
        **SolidFuel_Boiler_Efficiency.citations,
        'methode': cite(_CLASSEUR, section='BOILER_HMB', note='methode indirecte EN 12952-15 / EN 12953-11'),
        'constantes': cite(_CLASSEUR, section='CONSTANTS',
                           note='valeurs attribuees par le classeur a EN 12952-15 §4.2 (norme non detenue)'),
        'pcs_pci': cite(_CLASSEUR, section='BOILER_HMB', note='E17 : HHV = LHV + 21832 H'),
        'rayonnement': cite(_CLASSEUR, section='Data', note='K5, K7 : 0,0113 Q^0,7 / 0,0072 Q^0,6, Q en MW'),
    }

    INTERFACE = {'titre': 'Rendement d’une chaudière fioul (EN 12952-15 / EN 12953-11)', 'entrees': ['Inlet'], 'sorties': ['Outlet', 'FG_Outlet'], 'exemple_entrees': [{'fluide': 'water', 'debit_kg_s': 10.0, 't_c': 70.0, 'p_bar': 5.0}], 'constructeur': {'fuel_composition': {'C': 0.8571, 'H': 0.1387, 'O': 0.001, 'N': 0.0009, 'S': 0.0023}, 'fuel_LHV_kWh_kg': 11.9, 'fuel_flow_kg_h': 1000.0, 'O2_measured': 0.03, 'design_useful_heat_kW': 11000.0}, 'parametres': [{'k': 'fuel_composition', 'l': 'Analyse élémentaire du fioul C, H, O, N, S (fractions massiques)', 'u': '', 'defaut': None}, {'k': 'fuel_LHV_kWh_kg', 'l': 'PCI du fioul', 'u': 'kWh/kg', 'defaut': None}, {'k': 'fuel_flow_kg_h', 'l': 'Débit de fioul', 'u': 'kg/h', 'defaut': None}, {'k': 'fuel_flow_l_h', 'l': 'Débit volumique de fioul', 'u': 'l/h', 'defaut': None}, {'k': 'fuel_density_kg_l', 'l': 'Masse volumique du fioul', 'u': 'kg/l', 'defaut': None}, {'k': 'flue_gas_temperature_C', 'l': 'Température des fumées', 'u': '°C', 'defaut': 180.0}, {'k': 'O2_measured', 'l': 'O2 mesuré dans les fumées', 'u': '', 'defaut': 0.03}, {'k': 'CO_ppm', 'l': 'CO des fumées (sur sec)', 'u': 'ppm', 'defaut': 0.0}, {'k': 'ambient_temperature_C', 'l': 'Température ambiante', 'u': '°C', 'defaut': 25.0}, {'k': 'design_useful_heat_kW', 'l': 'Puissance utile nominale', 'u': 'kW', 'defaut': 1000.0}, {'k': 'air_temperature_C', 'l': "Température de l'air comburant (vide : ambiante)", 'u': '°C', 'defaut': None}, {'k': 'CO2_measured', 'l': 'CO2 mesuré dans les fumées sèches (vide : non mesuré)', 'u': '', 'defaut': None}, {'k': 'CO2_tolerance', 'l': 'Écart de CO2 signalé (fraction ; seuil au choix)', 'u': '', 'defaut': 0.005}, {'k': 'excess_air_entered_pct', 'l': "Excès d'air relevé par ailleurs, à contrôler", 'u': '%', 'defaut': None}, {'k': 'siegert_coefficient', 'l': 'Coefficient de Siegert saisi', 'u': '', 'defaut': None}, {'k': 'To', 'l': 'Température de sortie d’eau (vide : côté eau non calculé)', 'u': '°C', 'defaut': 90.0}], 'choix': [{'k': 'boiler_type', 'l': 'Type de chaudière', 'options': ['water_tube', 'fire_tube'], 'defaut': 'water_tube'}, {'k': 'siegert_fuel', 'l': 'Pertes de Siegert', 'options': [ 'Aucun', 'Fioul lourd', 'Petrol (BREF)', 'Coefficient saisi'], 'defaut': 'Aucun'}, {'k': 'CO_in_excess_air', 'l': 'Excès d’air tenant compte du CO', 'options': [False, True], 'defaut': False}], 'resultats': [{'k': 'fuel_flow_kg_h_calc', 'l': 'Débit de fioul calculé', 'u': 'kg/h'}, {'k': 'heating_values_kJ_kg', 'l': 'Pouvoirs calorifiques (PCI, PCS)', 'u': 'kJ/kg'}, {'k': 'excess_air_pct', 'l': 'Excès d’air', 'u': '%'}, {'k': 'efficiency_fuel_LHV', 'l': 'Rendement sur le PCI du combustible seul', 'u': '-'}, {'k': 'efficiency_fuel_HHV', 'l': 'Rendement sur le PCS du combustible seul', 'u': '-'}, {'k': 'CO2_dry_pct', 'l': 'CO2 des fumées sèches, calculé', 'u': '%'}, {'k': 'CO2_max_pct', 'l': 'CO2 maximal du combustible', 'u': '%'}, {'k': 'excess_air_from_CO2_pct', 'l': 'Excès d’air d’après le CO2 mesuré', 'u': '%'}, {'k': 'siegert_c', 'l': 'Coefficient de Siegert retenu', 'u': ''}, {'k': 'siegert_loss_pct', 'l': 'Pertes par les fumées selon Siegert', 'u': '% du PCI'}, {'k': 'siegert_efficiency_pct', 'l': 'Rendement de combustion selon Siegert', 'u': '%'}, {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(
        self,
        fuel_composition: dict,
        fuel_LHV_kWh_kg: float,
        fuel_flow_l_h: float = None,
        fuel_density_kg_l: float = None,
        fuel_flow_kg_h: float = None,
        fuel_temperature_C: float = 25.0,
        fuel_cp_kJ_kgK: float = None,
        flue_gas_temperature_C: float = 180.0,
        O2_measured: float = 0.03,
        O2_basis: str = 'dry',
        CO_ppm: float = 0.0,
        ambient_temperature_C: float = 25.0,
        ambient_RH: float = 0.5,
        ambient_pressure_mbar: float = 1013.25,
        air_temperature_C: float = None,
        boiler_type: str = 'water_tube',
        design_useful_heat_kW: float = 1000.0,
        useful_heat_kW: float = None,
        electrical_credit_kW: float = 0.0,
        other_heat_credit_kW: float = 0.0,
        T_ref: float = 25.0,
        # --- OPTION : pertes de cycle, transmise a SolidFuel (defaut inchange)
        pertes_cycle: bool = False,
        cycles_par_heure: float = None,
        profil_demande: list = None,
        pas_profil_s: float = 60.0,
        regulation_pid: bool = True,
        Kp_pid: float = None,
        Ki_pid: float = None,
        duree_balayage_s: float = None,
        volume_foyer_m3: float = None,
        debit_air_balayage_m3s: float = None,
        tau_refroidissement_s: float = 60.0,
        q1_fraction: float = 0.045,
        qs_fraction: float = 0.015,
        # --- OPTION : analyse des fumees (FlueGasAnalysis) ---------------
        CO2_measured: float = None,
        CO2_tolerance: float = 0.005,
        excess_air_entered_pct: float = None,
        CO_in_excess_air: bool = False,
        siegert_fuel: str = 'Aucun',
        siegert_coefficient: float = None,
    ):
        """
        Parameters
        ----------
        fuel_composition : dict
            Analyse elementaire du fioul (fractions massiques) : C, H, O, N, S. Somme = 1.
        fuel_LHV_kWh_kg : PCI du fioul (kWh/kg), donne par le livreur.
        fuel_flow_l_h, fuel_density_kg_l : debit volumique et masse volumique ;
            ou directement `fuel_flow_kg_h`.
        fuel_cp_kJ_kgK : Cp du fioul, requis si la temperature du fioul differe de T_ref
            (le classeur laisse la valeur a l'utilisateur, « usually around 2.0 kJ/kg/K »).
        CO_ppm : CO des fumees, ppm sur sec.
        boiler_type : 'water_tube' (EN 12952-15) ou 'fire_tube' (EN 12953-11).
        """
        manquants = [k for k in self.OIL_KEYS if k not in fuel_composition]
        inconnus = [k for k in fuel_composition if k not in self.OIL_KEYS]
        if manquants or inconnus:
            raise ValueError(f"Analyse elementaire du fioul : cles attendues {self.OIL_KEYS} "
                             f"(manquantes {manquants}, inconnues {inconnus})")
        if boiler_type not in self.RADIATION_LAW:
            raise ValueError(f"boiler_type inconnu : {boiler_type!r} (choix : {sorted(self.RADIATION_LAW)})")
        if fuel_flow_l_h is not None:
            if fuel_density_kg_l is None:
                raise ValueError("fuel_density_kg_l requis avec fuel_flow_l_h")
            if fuel_flow_kg_h is not None:
                raise ValueError("Donner fuel_flow_l_h OU fuel_flow_kg_h, pas les deux")
            fuel_flow_kg_h = fuel_flow_l_h * fuel_density_kg_l
        self.boiler_type = boiler_type
        self.fuel_flow_l_h = fuel_flow_l_h
        self.fuel_density_kg_l = fuel_density_kg_l
        self.CO_ppm = CO_ppm
        self.fuel_LHV_kWh_kg = fuel_LHV_kWh_kg

        # CO : ppm sur sec -> mg/Nm3 sur sec (masse volumique normale du CO)
        rho_CO = self._M('CO') / self.VMOL  # kg/Nm3 = g/l
        super().__init__(
            fuel_composition_dry={**fuel_composition, 'Cl': 0.0, 'F': 0.0, 'ash': 0.0},
            fuel_moisture=0.0,
            fuel_LHV_ar_kJ_kg=fuel_LHV_kWh_kg * 3600.0,
            fuel_temperature_C=fuel_temperature_C,
            fuel_cp_daf_kJ_kgK=fuel_cp_kJ_kgK,
            flue_gas_temperature_C=flue_gas_temperature_C,
            O2_measured=O2_measured,
            O2_basis=O2_basis,
            CO_mg_Nm3_dry=CO_ppm * rho_CO,
            ambient_temperature_C=ambient_temperature_C,
            ambient_RH=ambient_RH,
            ambient_pressure_mbar=ambient_pressure_mbar,
            air_temperature_C=air_temperature_C,
            radiation_constant=self.RADIATION_LAW[boiler_type][0],
            design_useful_heat_kW=design_useful_heat_kW,
            useful_heat_kW=useful_heat_kW,
            fuel_flow_kg_h=fuel_flow_kg_h,
            electrical_credit_kW=electrical_credit_kW,
            other_heat_credit_kW=other_heat_credit_kW,
            T_ref=T_ref,
            pertes_cycle=pertes_cycle,
            cycles_par_heure=cycles_par_heure,
            profil_demande=profil_demande,
            pas_profil_s=pas_profil_s,
            regulation_pid=regulation_pid,
            Kp_pid=Kp_pid,
            Ki_pid=Ki_pid,
            duree_balayage_s=duree_balayage_s,
            volume_foyer_m3=volume_foyer_m3,
            debit_air_balayage_m3s=debit_air_balayage_m3s,
            tau_refroidissement_s=tau_refroidissement_s,
            q1_fraction=q1_fraction,
            qs_fraction=qs_fraction,
            CO2_measured=CO2_measured,
            CO2_tolerance=CO2_tolerance,
            excess_air_entered_pct=excess_air_entered_pct,
            CO_in_excess_air=CO_in_excess_air,
            siegert_fuel=siegert_fuel,
            siegert_coefficient=siegert_coefficient,
        )

    def _radiation_loss_kW(self):
        C, n = self.RADIATION_LAW[self.boiler_type]
        return C * (self.design_useful_heat_kW / 1000.0) ** n * 1000.0

    def calculate(self):
        df = super().calculate()
        # Lignes propres au fioul en tete ; celles du solide sans objet ici retirees
        tete = [('Boiler type', self.boiler_type), ('Fuel LHV (kWh/kg)', self.fuel_LHV_kWh_kg),
                ('Fuel HHV (kWh/kg)', round(self.heating_values_kJ_kg['HHV_ar'] / 3600.0, 4)),
                ('Fuel flow (kg/h)', round(self.fuel_flow_kg_h_calc, 2))]
        if self.fuel_density_kg_l:
            tete.append(('Fuel flow (l/h)', round(self.fuel_flow_kg_h_calc / self.fuel_density_kg_l, 1)))
        sans_objet = {'Fuel moisture (%)', 'Fuel LHV as received (kJ/kg)', 'Fuel HHV as received (kJ/kg)',
                      'Fuel flow (kg/h)', 'Radiation constant (-)',
                      'Efficiency HHV, blowdown as loss (%)', 'Efficiency LHV, blowdown as loss (%)'}
        sans_objet |= {i for i in df.index if i.startswith('Ash loss')}
        corps = df.drop(index=[i for i in df.index if i in sans_objet])
        corps.loc['Source'] = f"{_CLASSEUR} (BOILER_HMB)"
        self.df = pd.concat([pd.DataFrame({'Value': [v for _, v in tete]},
                                          index=pd.Index([k for k, _ in tete], name='Parameter')), corps])
        return self.df
