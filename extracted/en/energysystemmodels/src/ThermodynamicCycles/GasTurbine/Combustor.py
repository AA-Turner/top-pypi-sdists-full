"""Combustor -- chambre de combustion (Modelica GasTurbine.Combustor).

Modelisation simplifiee : pas de chimie, juste apport de chaleur via le
pouvoir calorifique inferieur du combustible.

Equations :
    Bilan masse : m_a + m_fuel = m_b
    Pression : port_a.p = port_b.p (sans perte de charge)
    Bilan energie :
        m_b * h_b = (m_a + m_fuel) * h_a + P_fuel - Q_cooling
        avec P_fuel = m_fuel * LHV * eta_combustion

Hypothese du modele Modelica : enthalpie du combustible = enthalpie du gaz amont,
donc le terme P_fuel apparait directement comme apport.

Convention Python :
    Inlet      -> port_a : COMBURANT (air comprime)
    fuel_Inlet -> COMBUSTIBLE (facultatif) : son debit `F` donne m_fuel
    Outlet     -> port_b : FUMEES (gaz brules)
    m_fuel : debit de combustible (kg/s), a defaut de fuel_Inlet

AMELIORATIONS DU 23/11/2026 (sans regression : sans les nouvelles entrees, les
sorties sont identiques au bit pres)
-------------------------------------------------------------------------
* **Port combustible** ``fuel_Inlet`` : on le branche par
  ``Fluid_connect(chambre.fuel_Inlet, source_combustible.Outlet)`` ; son debit
  remplace ``m_fuel``. Les deux renseignes et differents : ``ValueError``.
  L'enthalpie du combustible n'entre pas dans le bilan (hypothese Modelica
  conservee : combustible a l'enthalpie de l'air amont ; les references
  d'enthalpie de CoolProp different d'un fluide a l'autre).
* **Composition du combustible** ``fuel_composition`` (fractions molaires,
  ex. ``{'CH4': 0.95, 'C2H6': 0.03, 'N2': 0.02}`` ; un combustible pur CoolProp
  branche sur ``fuel_Inlet`` -- methane, ethane, propane, hydrogene... -- la
  donne d'office) : combustion complete, d'ou l'air stoechiometrique
  ``AFR_stoich_calc`` (kg air / kg combustible), le facteur d'air ``lambda_air``,
  l'exces d'air ``excess_air_pct`` et la **composition des fumees**
  ``flue_gas_composition`` (fractions molaires humides : CO2, H2O, O2, N2, Ar).
  L'air sec est celui des modeles de chaudiere EN 12952-15 de la bibliotheque
  (``NG_Boiler_Efficiency.DRY_AIR``), les masses molaires celles de CoolProp.
  ``AFR_stoich`` saisi par l'utilisateur reste prioritaire ; sinon la garde de
  richesse utilise ``AFR_stoich_calc``. Les PROPRIETES de la sortie restent
  celles de l'air (ecart documente ci-dessous, inchange).

GARDES (corrige le 28/09/2026)
------------------------------
Auparavant `h_b = h_a + (P_fuel - Q_cooling)/m_b` etait applique quel que soit
le rapport air/combustible, et `Inlet.F = None` comptait comme un debit d'air
nul. Avec les defauts de `GasTurbine` (6 g/s d'air pour 70 g/s de combustible),
l'enthalpie de sortie atteignait 40 MJ/kg et CoolProp levait une `ValueError`
brute (« unable to solve 1phase PY flash »). Desormais :

* `Inlet.F` absent, ou nul avec `m_fuel > 0`, leve `ValueError` ;
* `AFR_stoich` (kg d'air / kg de combustible, optionnel, fourni PAR
  L'UTILISATEUR pour son combustible) : si renseigne, un rapport m_a/m_fuel
  inferieur leve `CombustionRichnessError` (melange riche : le PCI ne peut pas
  etre entierement libere faute d'oxygene). Aucune valeur n'est fournie par
  defaut : la bibliotheque ne detient pas de source citable pour ce rapport ;
* une enthalpie de sortie hors du domaine des proprietes leve
  `CombustionRichnessError` (et non plus l'erreur brute de CoolProp), avec le
  rapport air/combustible en cause.

ECART DOCUMENTE, NON CORRIGE : LES FUMEES GARDENT LES PROPRIETES DE L'AIR
------------------------------------------------------------------------
Le fluide de sortie reste celui d'entree (`air`) : aucune composition de
fumees (CO2, H2O) n'est calculee, comme dans le modele Modelica d'origine.
La temperature de sortie est donc celle d'un air qui aurait recu la chaleur
de combustion ; `df['flue_gas_model']` le rappelle. L'option
`outlet_composition='flue_gas'` (24/12/2026) leve cet ecart : voir plus bas. Pour une combustion
chimiquement resolue : `Combustion.Combustor_cantera`.

VALIDATION (test/ThermodynamicCycles/test_combustor_colannino_2006.py, 08/12/2026)
--------------------------------------------------------------------------------
Stoechiometrie et fumees : Colannino, *Modeling of Combustion Systems* (2006)
(`colannino_2006`), Example 2.3 p. 136, Table 2.2 : combustible CH_psi,
psi = 2,5, 15 % d'exces d'air -> O2 2,56 % humide, 2,95 % sec, H2O 13,1 %
humide ; rapport air/combustible (59,80 + 196,98)/14,54 = 17,66 kg/kg.
CH2,5 represente exactement par 1/3 n-C6H14 + 2/3 C3H8 (meme H/C, meme
besoin en O2 par carbone). Mesure : O2 2,553 % humide (-0,3 %), 2,938 % sec
(-0,4 %), H2O 13,093 % (-0,05 %), AFR 17,78 kg/kg (+0,7 % : air de la
bibliotheque avec Ar et CO2, contre 79/21 et N2 a 28,02 dans l'ouvrage).
La temperature de sortie n'est PAS validee (proprietes de l'air, ecart
documente ci-dessus). Scene « Chambre de combustion (Colannino 2006 ex. 2.3) ».

OPTION ``outlet_composition = 'flue_gas'`` (24/12/2026) : LA SORTIE PORTE LES FUMÉES
-----------------------------------------------------------------------------------
Défaut ``'inlet'`` : rien ne change, au bit près (fluide de sortie = fluide
d'entrée, écart documenté ci-dessus). Avec ``'flue_gas'`` :

* **composition** : bilan par constituant combustible + comburant (combustion
  complète, ``_stoichiometry``). Le comburant est l'air sec de la bibliothèque
  quand ``Inlet.fluid`` vaut « air », sinon la composition lue dans le fluide
  d'entrée (``PR::Nitrogen[..]&Oxygen[..]…``, O2 pur…) : une seconde chambre
  alimentée par des fumées (combustion séquentielle) est donc calculée avec
  l'oxygène qui reste. Une espèce autre que CO2, H2O, O2, N2, Ar dans le
  comburant est refusée ; un manque d'oxygène lève ``CombustionRichnessError`` ;
* **fluide de sortie** : mélange Peng-Robinson de CoolProp
  (``PR::CarbonDioxide[..]&Water[..]&Oxygen[..]&Nitrogen[..]&Argon[..]``), le
  même que celui des sources de fumées des scènes ; turbine et chaudière de
  récupération en aval reçoivent donc les propriétés des fumées ;
* **enthalpie de sortie** : bilan autour de l'état de référence du PCI
  (``T_ref_LHV_degC``, 25 °C ; constituants gazeux assimilés à des gaz
  parfaits, eau vapeur -- Gicquel 2021, ch. 4, p. 95) :

      m_b·[h_f(T_b, P) − h_f(T_ref, gp)] = m_a·[h_a − h_a(T_ref, gp)]
                                           + m_fuel·[PCI·η + h_c − h_c(T_ref, gp)]
                                           − Q_cooling

  « gp » = limite du gaz parfait, lue à ``IDEAL_GAS_PRESSURE`` (1 000 Pa : choix
  numérique, pas une donnée physique ; à 1 atm l'eau des fumées condenserait à
  25 °C et l'on compterait une part du PCS). Chaque enthalpie est prise dans
  la référence de SON fluide : seules des différences d'un même fluide entrent
  dans le bilan. L'enthalpie sensible du combustible vient du port
  ``fuel_Inlet`` s'il porte une enthalpie, sinon de ``T_fuel_degC`` (gaz
  parfait, composition du combustible), sinon elle est nulle (combustible pris
  à ``T_ref``, écrit dans ``df``) ;
* sans composition du combustible : ``ValueError`` (pas de repli sur l'air) ;
  ``m_fuel = 0`` : la sortie reste le fluide d'entrée (exact) ;
* NON modélisé : dissociation (CO, OH, NO) et imbrûlés -- négligeables aux
  températures d'entrée turbine validées ci-dessous (≤ 1 255 °C) ; au-delà,
  ``Combustion.Combustor_cantera`` ou ``GibbsReactor``.

VALIDATION de l'option
(test/ThermodynamicCycles/GasTurbine/test_combustor_sortie_fumees.py, 24/12/2026)
-----------------------------------------------------------------------------------
R. Gicquel, *Energy Systems* : 1re éd. 2011 (`gicquel_2011`) et 2e éd. 2021
(`gicquel_2021`), synoptiques Thermoptim de turbines à gaz au gaz naturel de
Montoir (CH4 87,1 %, C2H6 8,8 %, C3H8 2,5 %, n-C4H10 0,8 %, N2 0,8 %), PCI
de ``NG_Heating_Value`` (48,733 MJ/kg ; 48,6 à 48,7 d'après les « purchased
power » imprimés). Température de sortie de chambre publiée / calculée avec le
débit de combustible imprimé (gaz relié à ``fuel_Inlet`` : 15 °C et 20 bar ;
35 bar pour 9.7 ; 18 °C pour 10.5) :

    fig. 12.1.18 (2011, p. 396)  0,0183 kg/kg d'air   1 150 °C / 1 149,5 °C
    fig. 9.4     (2021, p. 220)  0,0164               1 150    / 1 147,9
    fig. 9.6     (2021, p. 221)  0,0242               1 150    / 1 148,6
    fig. 9.7     (2021, p. 222)  9,78 pour 549 kg/s   1 255    / 1 253,2
    fig. 9.8     (2021, p. 223)  0,0191               1 150    / 1 150,0
    fig. 10.5    (2021, p. 269)  9,57 pour 550 kg/s   1 120    / 1 118,4
    fig. 9.7, seconde chambre (comburant = fumées de la première à
    1 067,89 °C, 15 bar ; 3,01 kg/s)                  1 255    / 1 254,9

soit −2,1 à 0,0 K (un débit imprimé à trois chiffres pèse à lui seul ±1,9 K).
À l'inverse, le débit de combustible qui donne la température publiée est
retrouvé à 0,00 … +0,37 % (+0,05 % pour la seconde chambre). Avec le défaut
(propriétés de l'air), les mêmes cas sortent 45 à 61 K trop chaud (12.1.18 :
1 201 °C). ÉCART CONNU, NON CORRIGÉ : biais de −1,6 à −1,8 K sur les deux cas
imprimés à quatre chiffres (9.7, 10.5) -- Thermoptim traite air et fumées en
gaz parfaits, la sortie est ici un gaz réel (Peng-Robinson de CoolProp) et
l'air d'entrée celui de CoolProp. Scènes Gicquel existantes : non modifiées
(elles gardent leur source de fumées à la température publiée).
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
from ThermodynamicCycles.References import cite
import pandas as pd

#: Valeurs admises de ``outlet_composition`` (la première est le défaut).
OUTLET_COMPOSITIONS = ('inlet', 'flue_gas')


class CombustionRichnessError(ValueError):
    """Rapport air/combustible hors du domaine du modele (melange trop riche,
    ou enthalpie de sortie hors du domaine des proprietes de l'air).

    Sous-classe de ValueError pour rester rattrapable, mais nomme la cause.
    """


class Object:
    INTERFACE = {'exemple_entrees': [{'fluide': 'air', 'debit_kg_s': 10, 't_c': 400, 'p_bar': 10}, {'fluide': 'methane', 'debit_kg_s': 0.2, 't_c': 25, 'p_bar': 12}], 'titre': 'Chambre de combustion', 'entrees': ['Inlet', 'fuel_Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'LHV', 'l': 'PCI du combustible', 'u': 'J/kg', 'defaut': 43000000.0}, {'k': 'eta_combustion', 'l': 'Rendement de combustion', 'u': '', 'defaut': 1.0}, {'k': 'm_fuel', 'l': 'Débit de combustible', 'u': 'kg/s', 'defaut': 0.0}, {'k': 'Q_cooling', 'l': 'Pertes de refroidissement', 'u': 'W', 'defaut': 0.0}, {'k': 'AFR_stoich', 'l': 'Rapport air/combustible stœchiométrique', 'u': 'kg/kg', 'defaut': None}, {'k': 'fuel_composition', 'l': 'Composition du combustible (fractions molaires)', 'u': '', 'defaut': None}, {'k': 'T_ref_LHV_degC', 'l': 'Température de référence du PCI (sortie fumées)', 'u': '°C', 'defaut': 25.0}, {'k': 'T_fuel_degC', 'l': 'Température du combustible (sortie fumées, sans port combustible)', 'u': '°C', 'defaut': None}], 'choix': [{'k': 'outlet_composition', 'l': 'Fluide de sortie (inlet : celui de l’entrée, historique ; flue_gas : fumées)', 'options': ['inlet', 'flue_gas'], 'defaut': 'inlet'}], 'resultats': [{'k': 'P_fuel', 'l': 'Puissance thermique apportée', 'u': 'W'}, {'k': 'To_degC', 'l': 'Température de sortie des fumées', 'u': '°C'}, {'k': 'AFR', 'l': 'Rapport air/combustible', 'u': 'kg/kg'}, {'k': 'AFR_stoich_calc', 'l': 'Rapport stœchiométrique calculé', 'u': 'kg/kg'}, {'k': 'lambda_air', 'l': 'Facteur d’air', 'u': ''}, {'k': 'excess_air_pct', 'l': 'Excès d’air', 'u': '%'}]}

    #: État de référence du bilan « sortie fumées » : constituants gazeux
    #: assimilés à des gaz parfaits, eau à l'état de vapeur (définition du PCI).
    citations = {
        'etat_de_reference': cite(
            'gicquel_2021', chapter='4', page='95',
            note="chaleurs de réaction : constituants à l'état gazeux, assimilés à des "
                 "gaz parfaits, dans un état de référence ; PCI = eau des fumées en vapeur"),
        'temperature_de_reference': cite(
            'gicquel_2021', chapter='9', page='220',
            note="fig. 9.4 : air à 15 °C, H = −9,87 kJ/kg ; gaz de Montoir à 15 °C, "
                 "H = −20,52 kJ/kg : enthalpies nulles à 25 °C dans les cas de validation"),
    }

    #: Pression (Pa) à laquelle est lue la limite du gaz parfait des enthalpies
    #: de référence. Choix NUMÉRIQUE, pas une donnée physique : assez basse pour
    #: que l'eau des fumées reste vapeur à T_ref (à 1 atm et 25 °C elle
    #: condense dès 3,1 % d'eau, et le bilan compterait une part du PCS).
    IDEAL_GAS_PRESSURE = 1000.0
    #: Équation d'état CoolProp du fluide de sortie « fumées » (celle des
    #: sources de fumées des scènes : « Mélange Peng-Robinson »).
    FLUE_GAS_BACKEND = 'PR'

    def __init__(self):
        self.Timestamp = None

        self.Inlet = FluidPort()          # comburant (air)
        self.fuel_Inlet = FluidPort()     # combustible (facultatif)
        self.Outlet = FluidPort()         # fumees

        # Parametres
        self.LHV = 43e6                   # J/kg, gas naturel par defaut
        self.eta_combustion = 1.0         # rendement de combustion
        self.m_fuel = 0.0                 # debit combustible (kg/s)
        self.Q_cooling = 0.0              # pertes refroidissement (W)
        self.AFR_stoich = None            # kg air / kg combustible (optionnel,
                                          # fourni par l'utilisateur ; aucune
                                          # valeur par defaut non sourcee)
        self.fuel_composition = None      # {espece: fraction molaire} (optionnel)
        self.outlet_composition = 'inlet'  # 'inlet' (défaut, historique) ou 'flue_gas'
        self.T_ref_LHV_degC = 25.0        # °C, référence du PCI (option 'flue_gas')
        self.T_fuel_degC = None           # °C, combustible sans port (option 'flue_gas')

        # Sorties
        self.P_fuel = None                # puissance thermique apportee (W)
        self.Ti_degC = None
        self.To_degC = None
        self.AFR = None                   # rapport air/combustible m_a/m_fuel
        self.AFR_stoich_calc = None       # kg air / kg combustible (si composition)
        self.lambda_air = None            # facteur d'air AFR / AFR_stoich
        self.excess_air_pct = None        # exces d'air (%)
        self.flue_gas_composition = None  # fumees, fractions molaires humides
        self.dh_fuel_sensible = None      # J/kg, h_c − h_c(T_ref) (option 'flue_gas')
        self.df = []

    def calculate(self):
        fluid = self.Inlet.fluid
        P_a = self.Inlet.P
        h_a = self.Inlet.h
        if self.Inlet.F is None:
            raise ValueError(
                "Combustor : Inlet.F (debit d'air, kg/s) n'est pas renseigne. "
                "Il n'est plus pris pour nul par defaut.")
        m_a = float(self.Inlet.F)
        # sorties de la stoechiometrie : remises a zero (pas de valeur perimee
        # d'un calcul precedent quand la composition est retiree)
        self.AFR_stoich_calc = None
        self.lambda_air = None
        self.excess_air_pct = None
        self.flue_gas_composition = None
        self.dh_fuel_sensible = None
        if self.outlet_composition not in OUTLET_COMPOSITIONS:
            raise ValueError(
                "Combustor : outlet_composition = %r inconnu ; attendu %s."
                % (self.outlet_composition, " ou ".join(repr(v) for v in OUTLET_COMPOSITIONS)))
        flue_gas = self.outlet_composition == 'flue_gas'
        self._fuel_from_port()
        if m_a < 0 or self.m_fuel < 0:
            raise ValueError(
                "Combustor : debits negatifs (air %r kg/s, combustible %r kg/s)"
                % (m_a, self.m_fuel))
        if self.m_fuel > 0 and m_a <= 0:
            raise CombustionRichnessError(
                "Combustor : %g kg/s de combustible pour un debit d'air nul -- "
                "aucune combustion possible." % self.m_fuel)
        self.AFR = m_a / self.m_fuel if self.m_fuel > 0 else None
        composition = self._fuel_composition()
        if composition is not None:
            # comburant lu dans le fluide d'entrée seulement avec l'option
            # « fumées » ; None = air sec de la bibliothèque (calcul historique)
            self._stoichiometry(composition,
                                self._oxidant_composition(fluid) if flue_gas else None)
        elif flue_gas and self.m_fuel > 0:
            raise ValueError(
                "Combustor : outlet_composition = 'flue_gas' demande la composition du "
                "combustible (fuel_composition, ou un combustible pur CoolProp sur "
                "fuel_Inlet). Sans elle, la composition des fumées est inconnue.")
        afr_st = self.AFR_stoich if self.AFR_stoich is not None else self.AFR_stoich_calc
        if (afr_st is not None and self.AFR is not None
                and self.AFR < float(afr_st)):
            raise CombustionRichnessError(
                "Combustor : rapport air/combustible %.3g kg/kg inferieur au "
                "stoechiometrique AFR_stoich = %.3g kg/kg (melange riche) : le "
                "PCI ne peut pas etre entierement libere faute d'oxygene."
                % (self.AFR, float(afr_st)))

        self.P_fuel = self.m_fuel * self.LHV * self.eta_combustion
        m_b = m_a + self.m_fuel

        if flue_gas and self.m_fuel > 0:
            # sans combustible, la sortie EST le fluide d'entrée : calcul ci-dessous
            self._flue_gas_outlet(composition, fluid, P_a, h_a, m_a, m_b)
            return

        if m_b < 1e-12:
            h_b = h_a
        else:
            # Bilan : m_b*h_b = m_a*h_a + m_fuel*h_a + P_fuel - Q_cooling
            #              = (m_a + m_fuel)*h_a + P_fuel - Q_cooling
            #              = m_b*h_a + P_fuel - Q_cooling
            h_b = h_a + (self.P_fuel - self.Q_cooling) / m_b

        self.Outlet.fluid = fluid
        self.Outlet.P = P_a            # iso-pression
        self.Outlet.h = h_b
        self.Outlet.F = m_b

        self.Ti_degC = ThermoPropsSI('T', 'P', P_a, 'H', h_a, fluid) - 273.15
        try:
            self.To_degC = ThermoPropsSI('T', 'P', P_a, 'H', h_b, fluid) - 273.15
        except ValueError as exc:
            raise CombustionRichnessError(
                "Combustor : enthalpie de sortie %.4g J/kg hors du domaine des "
                "proprietes de %r (rapport air/combustible %s kg/kg). Le "
                "melange est trop riche pour ce modele (qui ne calcule pas les "
                "fumees) : augmenter le debit d'air ou reduire m_fuel."
                % (h_b, fluid, "%.3g" % self.AFR if self.AFR is not None else "infini")
            ) from exc

        values = [self.Timestamp, fluid, m_a, self.m_fuel, m_b,
                  self.Ti_degC, self.To_degC,
                  self.P_fuel / 1000.0, self.eta_combustion,
                  self.AFR,
                  "proprietes de %s (fumees non modelisees)" % fluid]
        index = ['Timestamp', 'fluid', 'm_air_kgs', 'm_fuel_kgs',
                 'm_out_kgs', 'Ti_degC', 'To_degC',
                 'P_fuel_kW', 'eta_comb', 'AFR_kg_kg', 'flue_gas_model']
        if self.AFR_stoich_calc is not None:
            # lignes ajoutees seulement si la composition est connue : sans
            # elle, le tableau est celui d'avant, ligne pour ligne
            values[-1] = ("proprietes de %s pour la T de sortie ; composition des "
                          "fumees calculee (combustion complete)" % fluid)
            values += [self.AFR_stoich_calc, self.lambda_air, self.excess_air_pct]
            index += ['AFR_stoich_kg_kg', 'lambda_air', 'excess_air_pct']
            for sp, x in (self.flue_gas_composition or {}).items():
                values.append(x)
                index.append('y_%s_flue' % sp)
        self.df = pd.DataFrame({'Combustor': values}, index=index)

    # -- combustible -----------------------------------------------------------
    #: noms CoolProp des especes reconnues (masses molaires, combustible pur)
    _COOLPROP = {'CH4': 'Methane', 'C2H6': 'Ethane', 'C3H8': 'Propane',
                 'n-C4H10': 'n-Butane', 'i-C4H10': 'IsoButane',
                 'n-C5H12': 'n-Pentane', 'i-C5H12': 'Isopentane',
                 'n-C6H14': 'n-Hexane', 'H2': 'Hydrogen', 'CO': 'CarbonMonoxide',
                 'N2': 'Nitrogen', 'CO2': 'CarbonDioxide', 'O2': 'Oxygen',
                 'Ar': 'Argon', 'H2O': 'Water'}
    _INERTS = ('N2', 'CO2', 'O2', 'Ar', 'H2O')

    def _fuel_from_port(self):
        """Debit du combustible lu sur ``fuel_Inlet`` s'il est renseigne."""
        f = self.fuel_Inlet.F
        if f is None:
            return
        f = float(f)
        if self.m_fuel and abs(float(self.m_fuel) - f) > 1e-12 * max(1.0, abs(f)):
            raise ValueError(
                "Combustor : debit combustible ambigu -- m_fuel = %g kg/s et "
                "fuel_Inlet.F = %g kg/s. Renseigner l'un ou l'autre." % (self.m_fuel, f))
        self.m_fuel = f

    def _fuel_composition(self):
        """Composition explicite, ou celle d'un combustible pur branche sur fuel_Inlet."""
        if self.fuel_composition:
            comp = {k: float(v) for k, v in self.fuel_composition.items() if float(v) > 0}
        else:
            name = str(self.fuel_Inlet.fluid or "").strip().lower()
            pure = {v.lower(): k for k, v in self._COOLPROP.items()}
            if not name or name not in pure or pure[name] in self._INERTS:
                return None
            comp = {pure[name]: 1.0}
        unknown = [sp for sp in comp if sp not in self._COOLPROP]
        if unknown:
            raise ValueError("Combustor : especes inconnues %s (connues : %s)."
                             % (unknown, ", ".join(self._COOLPROP)))
        total = sum(comp.values())
        if total <= 0:
            raise ValueError("Combustor : composition du combustible vide.")
        return {sp: x / total for sp, x in comp.items()}

    @staticmethod
    def _atoms(sp):
        import re
        clean = sp.replace("n-", "").replace("i-", "")
        return {el: int(n) if n else 1 for el, n in re.findall(r'([CHON])(\d*)', clean)}

    def _stoichiometry(self, comp, oxidant=None):
        """Combustion complete par mole de combustible : air stoechiometrique,
        facteur d'air et fumees humides (air sec de la bibliotheque, EN 12952-15).

        ``oxidant`` (option « sortie fumées ») : composition molaire du comburant
        {CO2, H2O, O2, N2, Ar} quand ce n'est pas l'air ; None = air sec, calcul
        historique inchangé. « Air stœchiométrique » et facteur d'air se lisent
        alors « comburant stœchiométrique » et facteur de comburant."""
        from CoolProp.CoolProp import PropsSI
        from ThermodynamicCycles.Combustion.NG_Boiler_Efficiency_EN1295X import NG_Boiler_Efficiency
        air = NG_Boiler_Efficiency.DRY_AIR if oxidant is None else oxidant
        if air['O2'] <= 0:
            raise CombustionRichnessError(
                "Combustor : le comburant (%s) ne contient pas d'oxygène -- aucune "
                "combustion possible." % ", ".join("%s %.4g" % kv for kv in air.items() if kv[1] > 0))
        M = {sp: PropsSI('M', self._COOLPROP[sp]) for sp in set(comp) | set(air)}
        o2 = co2 = h2o = n2 = 0.0
        for sp, x in comp.items():
            if sp in self._INERTS:
                co2 += x if sp == 'CO2' else 0.0
                h2o += x if sp == 'H2O' else 0.0
                n2 += x if sp == 'N2' else 0.0
                o2 -= x if sp == 'O2' else 0.0
                continue
            a = self._atoms(sp)
            c, h, o = a.get('C', 0), a.get('H', 0), a.get('O', 0)
            o2 += x * (c + h / 4.0 - o / 2.0)
            co2 += x * c
            h2o += x * h / 2.0
        if o2 <= 0:
            raise ValueError("Combustor : la composition ne contient aucun combustible.")
        n_air_st = o2 / air['O2']                    # mol air sec / mol combustible
        M_air = sum(x * M[sp] for sp, x in air.items())
        M_fuel = sum(x * M[sp] for sp, x in comp.items())
        self.AFR_stoich_calc = n_air_st * M_air / M_fuel
        if self.AFR is None:
            self.lambda_air = self.excess_air_pct = self.flue_gas_composition = None
            return
        lam = self.AFR / self.AFR_stoich_calc
        self.lambda_air = lam
        self.excess_air_pct = 100.0 * (lam - 1.0)
        n_air = lam * n_air_st
        flue = {'CO2': co2 + air['CO2'] * n_air,
                'H2O': h2o + air.get('H2O', 0.0) * n_air,   # + 0 pour l'air sec
                'O2': max(0.0, (lam - 1.0) * o2),
                'N2': n2 + air['N2'] * n_air,
                'Ar': air['Ar'] * n_air}
        tot = sum(flue.values())
        self.flue_gas_composition = {sp: v / tot for sp, v in flue.items()}

    # -- option « sortie fumées » ----------------------------------------------
    #: espèces admises dans le comburant, sous leurs noms CoolProp ou formules
    _OXIDANT_SPECIES = {'carbondioxide': 'CO2', 'co2': 'CO2', 'water': 'H2O', 'h2o': 'H2O',
                        'oxygen': 'O2', 'o2': 'O2', 'nitrogen': 'N2', 'n2': 'N2',
                        'argon': 'Ar', 'ar': 'Ar'}

    def _oxidant_composition(self, fluid):
        """Composition molaire du comburant lue dans le fluide d'entrée, ou None
        pour l'air (air sec de la bibliothèque, comme le calcul historique).

        Reconnus : « air » ; un corps pur (« Oxygen ») ; un mélange CoolProp
        ``BACKEND::A[xa]&B[xb]`` (fractions molaires). Tout autre fluide, ou une
        espèce hors CO2, H2O, O2, N2, Ar, est REFUSÉ : pas de repli sur l'air."""
        import re
        if not isinstance(fluid, str) or not fluid.strip():
            raise ValueError(
                "Combustor (sortie fumées) : fluide d'entrée %r sans composition "
                "lisible. Attendu « air », un corps pur ou un mélange CoolProp "
                "« PR::Nitrogen[0.79]&Oxygen[0.21] »." % (fluid,))
        name = fluid.strip()
        if name.lower() == 'air':
            return None
        body = name.split('::', 1)[1] if '::' in name else name
        y = {'CO2': 0.0, 'H2O': 0.0, 'O2': 0.0, 'N2': 0.0, 'Ar': 0.0}
        for part in body.split('&'):
            m = re.fullmatch(r'\s*([^\[\]]+?)\s*(?:\[\s*([^\[\]]+?)\s*\])?\s*', part)
            if m is None or (m.group(2) is None and '&' in body):
                raise ValueError("Combustor (sortie fumées) : fluide d'entrée %r illisible "
                                 "(attendu « A[xa]&B[xb] », fractions molaires)." % name)
            sp = self._OXIDANT_SPECIES.get(m.group(1).lower())
            if sp is None:
                raise ValueError(
                    "Combustor (sortie fumées) : espèce %r du comburant %r non prise en "
                    "charge (admises : CO2, H2O, O2, N2, Ar sous leurs noms CoolProp)."
                    % (m.group(1), name))
            y[sp] += 1.0 if m.group(2) is None else float(m.group(2))
        total = sum(y.values())
        if total <= 0:
            raise ValueError("Combustor (sortie fumées) : composition du comburant %r vide." % name)
        return {sp: x / total for sp, x in y.items()}

    def _mixture_name(self, comp):
        """Nom CoolProp d'un mélange {formule: fraction molaire} : corps pur, ou
        ``PR::A[xa]&B[xb]`` (format des sources « Mélange Peng-Robinson »)."""
        present = [(self._COOLPROP[sp], float(x)) for sp, x in comp.items() if x > 0]
        if len(present) == 1:
            return present[0][0]
        return self.FLUE_GAS_BACKEND + '::' + '&'.join('%s[%r]' % kv for kv in present)

    def _reference_enthalpy(self, fluid, role):
        """h(T_ref, limite du gaz parfait) du fluide, dans SA référence d'enthalpie."""
        T_ref = float(self.T_ref_LHV_degC) + 273.15
        try:
            return ThermoPropsSI('H', 'T', T_ref, 'P', self.IDEAL_GAS_PRESSURE, fluid)
        except Exception as exc:
            raise ValueError(
                "Combustor (sortie fumées) : enthalpie de référence du %s %r non calculable "
                "à %.2f °C (gaz parfait) : %s" % (role, fluid, T_ref - 273.15, exc)) from exc

    def _fuel_sensible_enthalpy(self, composition):
        """(h_c − h_c(T_ref, gaz parfait), origine) du combustible, J/kg."""
        port = self.fuel_Inlet
        if port.F is not None and port.h is not None:
            return (float(port.h) - self._reference_enthalpy(port.fluid, "combustible"),
                    "port fuel_Inlet")
        if self.T_fuel_degC is None:
            return 0.0, "combustible pris à T_ref (ni port ni T_fuel_degC)"
        fuel = self._mixture_name(composition)
        try:
            h = ThermoPropsSI('H', 'T', float(self.T_fuel_degC) + 273.15,
                              'P', self.IDEAL_GAS_PRESSURE, fuel)
        except Exception as exc:
            raise ValueError(
                "Combustor (sortie fumées) : enthalpie du combustible %r non calculable "
                "à T_fuel_degC = %r °C : %s" % (fuel, self.T_fuel_degC, exc)) from exc
        return (h - self._reference_enthalpy(fuel, "combustible"),
                "T_fuel_degC, gaz parfait")

    def _flue_gas_outlet(self, composition, fluid, P_a, h_a, m_a, m_b):
        """Sortie « fumées » : fluide = mélange des fumées, enthalpie par le bilan
        autour de l'état de référence du PCI (voir la docstring du module)."""
        flue = self._mixture_name(self.flue_gas_composition)
        dh_fuel, origin = self._fuel_sensible_enthalpy(composition)
        self.dh_fuel_sensible = dh_fuel
        h_b = self._reference_enthalpy(flue, "mélange des fumées") + (
            m_a * (h_a - self._reference_enthalpy(fluid, "comburant"))
            + self.m_fuel * dh_fuel + self.P_fuel - self.Q_cooling) / m_b

        self.Outlet.fluid = flue
        self.Outlet.P = P_a            # iso-pression
        self.Outlet.h = h_b
        self.Outlet.F = m_b

        self.Ti_degC = ThermoPropsSI('T', 'P', P_a, 'H', h_a, fluid) - 273.15
        try:
            self.To_degC = ThermoPropsSI('T', 'P', P_a, 'H', h_b, flue) - 273.15
        except ValueError as exc:
            raise CombustionRichnessError(
                "Combustor : enthalpie de sortie %.4g J/kg hors du domaine des "
                "propriétés des fumées %r (rapport comburant/combustible %.3g kg/kg)."
                % (h_b, flue, self.AFR)) from exc

        values = [self.Timestamp, fluid, m_a, self.m_fuel, m_b,
                  self.Ti_degC, self.To_degC,
                  self.P_fuel / 1000.0, self.eta_combustion, self.AFR,
                  "fumées : composition par bilan (combustion complète), propriétés %s"
                  % self.FLUE_GAS_BACKEND,
                  self.AFR_stoich_calc, self.lambda_air, self.excess_air_pct]
        index = ['Timestamp', 'fluid', 'm_air_kgs', 'm_fuel_kgs',
                 'm_out_kgs', 'Ti_degC', 'To_degC',
                 'P_fuel_kW', 'eta_comb', 'AFR_kg_kg', 'flue_gas_model',
                 'AFR_stoich_kg_kg', 'lambda_air', 'excess_air_pct']
        for sp, x in self.flue_gas_composition.items():
            values.append(x)
            index.append('y_%s_flue' % sp)
        values += [flue, self.T_ref_LHV_degC, dh_fuel / 1000.0, origin]
        index += ['outlet_fluid', 'T_ref_LHV_degC', 'dh_fuel_sensible_kJ_kg',
                  'fuel_enthalpy_source']
        self.df = pd.DataFrame({'Combustor': values}, index=index)
