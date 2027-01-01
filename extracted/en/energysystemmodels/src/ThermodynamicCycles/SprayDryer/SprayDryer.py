"""SprayDryer -- sechage par atomisation dans un courant de gaz chaud.

Le produit a secher, initialement liquide, est atomise en fines gouttelettes dans
un courant d'air (ou de gaz de combustion) chaud. Les gouttelettes sechent au
contact de l'air, dont l'humidite absolue augmente et la temperature chute. Le
produit sec (poudre) tombe au fond de l'appareil. A la difference de
l'evapoconcentration, le produit final est SOLIDE, a tres faible humidite (< ~3 %).

Reference : R. Gicquel, "Energy Systems", chap. 17, section "Drying by hot gas /
Modeling a spray dryer" (Fig. 17.18/17.19), proprietes des gaz humides du chap. 12.

Modele (bilans de masse et d'energie, comme la classe SprayDryer de Thermoptim) :
    - concentration du produit connue en sortie -> eau evaporee (conservation du
      solute) ;
    - humidite absolue de l'air d'entree -> debit d'air sec ; humidite de sortie
      w_out = w_in + eau_evaporee / air_sec ;
    - on itere sur la temperature de sortie de l'air : quand la variation
      d'enthalpie de l'air egale l'enthalpie necessaire pour evaporer l'eau
      (humidification quasi adiabatique), la solution est trouvee (on neglige la
      chaleur sensible du produit sec) ;
    - une fraction de pertes peut etre prise en compte.

L'humidification se decompose en deux processus fictifs (chap. 12) :
    dHt = refroidissement a humidite constante (gain de chaleur sensible),
    dHw = humidification isotherme (gain de chaleur latente),
    dQ' = dHt - dHw  (variation nette d'enthalpie de l'air, tres faible : quasi
          adiabatique). SHR = dHt / dQ'.

Consommation specifique = chaleur d'evaporation / eau extraite (~2500-2700 kJ/kg).
Exemple du livre (lait ecreme, Bimbenet 2002) : air 2.471 kg/s sec, w 0.008,
160 C ; lait 121.1 g/s a 25 C, 39.42 % -> 94.2 % ; 96.5 % de l'eau evaporee ;
air sortie 91.7 C, HR 7.44 % ; consommation specifique 2673 kJ/kg.
"""

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from CoolProp.CoolProp import HAPropsSI, PropsSI
import pandas as pd


class Object:
    """Sécheur par atomisation : bilans de matière et d'énergie (voir l'en-tête du module).

    VALIDATION (test/Reference/test_vb177_sechage_atomisation_gicquel.py, 25/12/2026, VB177 ; script
    historique test/ThermodynamicCycles/SprayDryer/test_SprayDryer_Gicquel.py)
    R. Gicquel, Energy Systems: A New Approach to Engineering Thermodynamics, 2e éd., CRC Press, 2021
    (``gicquel_2021``), ch. 17, p. 487-488, figures 17.18 et 17.19 : 2,471 kg/s d'air sec à 160 °C et
    0,008 kg/kg, 121,1 g/s de lait écrémé à 25 °C séché de 39,42 à 94,2 % de matière sèche.
    Calculé / publié :
    * consommation spécifique 2 666,5 / 2 673 kJ par kg d'eau extraite (−0,24 %) ;
    * chaleur latente 187,8 / 189,5 kW (−0,9 %) ;
    * eau évaporée 96,0 / 96,5 % de l'eau du produit.
    ÉCART CONNU, NON CORRIGÉ : air en sortie à 89,1 °C pour 91,7 publié (−2,6 K) et 8,3 % d'humidité
    relative pour 7,44 ; variation d'enthalpie de l'air 7,4 kW pour 15,9. La classe ferme le premier
    principe (7,38 kW = eau évaporée × enthalpie de l'eau liquide à 25 °C).
    CAUSE (relue le 25/12/2026 sur l'écran du composant, figure 17.19 p. 489, et rejouée dans
    test/ThermodynamicCycles/SprayDryer/test_SprayDryer_Gicquel.py) : l'écran imprime 121,8 g/s de
    produit (le texte dit 121,1), 3 % de pertes, 70,899 g/s d'eau, T = 91,08 °C, ΔQ' = 14 246,5 W,
    ΔHw = 189 451,1 W, 2 672,2 kJ/kg. Ces valeurs sont retrouvées (91,04 °C, 13,9 kW, 189,3 kW) en
    égalant la chute d'enthalpie sensible du gaz à (1 + pertes) × eau évaporée × chaleur latente prise
    À LA TEMPÉRATURE DE SORTIE : le modèle du livre ne compte pas le réchauffage de l'eau liquide de
    25 °C à la température de sortie (276 kJ/kg, 11 % de l'enthalpie d'évaporation). Des vingt
    fermetures essayées, c'est la seule à moins de 1 K. L'équation n'est pas imprimée dans l'ouvrage :
    aucune option n'est ajoutée. Avec les données de l'écran (3 % de pertes), la classe rend 86,6 °C
    pour 91,08 (−4,5 K).
    APPORT DE COMBUSTION (p. 490-491, figures 17.22 et 17.23) : ``combustion_heat_kW`` vaut par défaut
    2 × ΔHw, règle tirée du « about twice » de la p. 491 : 375,6 kW pour 340,6 publiés (+10,3 %).
    OPTION ``T_air_before_heater_degC`` (défaut ``None`` = règle historique, au bit près) : l'apport
    devient l'échauffement de l'air humide de cette température à ``T_air_in_degC``, à humidité
    constante, ce que montre la figure 17.22 (2 480 g/s d'air à 25 °C portés à 160 °C, 340 641 W
    achetés). Calculé / publié : 340,9 / 340,641 kW sans régénération (25 °C), 204,2 / 204,270 kW
    avec l'échangeur de la figure 17.23 (air préchauffé à 79,32 °C). L'eau et la masse du combustible
    brûlé (6,99 g/s) ne sont pas ajoutées au gaz.
    Incohérence du livre : 96,5 % d'eau évaporée correspondrait à une poudre à 94,9 %, pas à 94,2 %
    (bilan du soluté : 95,99 %).
    LIMITE : la concentration de sortie est une DONNÉE ; ni cinétique de séchage ni temps de séjour.
    """
    INTERFACE = {'titre': 'Sécheur par atomisation', 'entrees': ['Air_Inlet', 'Product_Inlet'], 'sorties': ['Air_Outlet', 'Powder_Outlet'], 'parametres': [{'k': 'mdot_product_in', 'l': 'Débit de produit liquide', 'u': 'kg/s', 'defaut': 0.1211}, {'k': 'x_in', 'l': 'Fraction de matière sèche en entrée', 'u': '-', 'defaut': 0.3942}, {'k': 'x_out', 'l': 'Fraction de matière sèche en sortie', 'u': '-', 'defaut': 0.942}, {'k': 'T_product_in_degC', 'l': 'Température du produit en entrée', 'u': '°C', 'defaut': 25.0}, {'k': 'mdot_dry_air', 'l': "Débit d'air sec", 'u': 'kg/s', 'defaut': 2.471}, {'k': 'w_in', 'l': "Humidité absolue de l'air en entrée", 'u': 'kg/kg air sec', 'defaut': 0.008}, {'k': 'T_air_in_degC', 'l': "Température de l'air en entrée", 'u': '°C', 'defaut': 160.0}, {'k': 'P_bar', 'l': 'Pression', 'u': 'bar', 'defaut': 1.01325}, {'k': 'loss_fraction', 'l': 'Pertes thermiques (fraction)', 'u': '-', 'defaut': 0.0}], 'choix': [], 'resultats': [{'k': 'mdot_evaporated', 'l': 'Eau évaporée', 'u': 'kg/s'}, {'k': 'mdot_powder', 'l': 'Débit de poudre', 'u': 'kg/s'}, {'k': 'T_air_out_degC', 'l': "Température de sortie de l'air", 'u': '°C'}, {'k': 'RH_out_pct', 'l': 'Humidité relative de sortie', 'u': '%'}, {'k': 'w_out', 'l': 'Humidité absolue de sortie', 'u': 'kg/kg air sec'}, {'k': 'dHw_kW', 'l': 'Chaleur latente d’évaporation', 'u': 'kW'}, {'k': 'specific_consumption_kJ_kg', 'l': 'Consommation spécifique', 'u': 'kJ/kg'}]}

    def __init__(self):
        self.Timestamp = None

        # --- Ports ---
        self.Air_Inlet = FluidPort(fluid='air')
        self.Product_Inlet = FluidPort(fluid='water')
        self.Air_Outlet = FluidPort(fluid='air')
        self.Powder_Outlet = FluidPort(fluid='water')

        # --- Entrees produit ---
        self.mdot_product_in = None    # kg/s de produit liquide en entree
        self.x_in = None               # fraction massique de matiere seche a l'entree
        self.x_out = None              # fraction massique de matiere seche en sortie (poudre)
        self.T_product_in_degC = 25.0

        # --- Entrees air chaud ---
        self.mdot_dry_air = None       # kg/s d'air SEC
        self.w_in = 0.008              # humidite absolue de l'air d'entree (kg eau / kg air sec)
        self.T_air_in_degC = 160.0
        self.P_bar = 1.01325

        # --- Parametres ---
        self.loss_fraction = 0.0       # pertes thermiques (fraction de la chaleur d'evaporation)
        # Température de l'air avant son réchauffeur ou sa chambre de combustion (°C). None (défaut) :
        # combustion_heat_kW garde la règle historique 2 x dHw. Renseignée : combustion_heat_kW est
        # l'échauffement de l'air humide de cette température à T_air_in_degC (Gicquel 2021, ch. 17,
        # p. 490-491, figures 17.22 et 17.23).
        self.T_air_before_heater_degC = None

        # --- Sorties ---
        self.mdot_evaporated = None    # eau evaporee (kg/s)
        self.mdot_powder = None        # produit sec en sortie
        self.w_out = None
        self.T_air_out_degC = None
        self.RH_out_pct = None
        self.dHt_kW = None             # gain de chaleur sensible (refroidissement air)
        self.dHw_kW = None             # gain de chaleur latente (humidification)
        self.dQ_kW = None              # variation nette d'enthalpie de l'air
        self.SHR = None
        self.specific_consumption_kJ_kg = None
        self.combustion_heat_kW = None  # si l'air est chauffe par combustion (~2x dHw)
        self.df = []

    def alimenter(self, air=None, produit=None):
        """Lit les entrées sur des courants : ``air`` est un ``AirPort`` (air humide), ``produit``
        un ``FluidPort``. Un courant absent laisse les valeurs déjà posées.

        La fraction de matière sèche vient de la composition du produit (tout ce qui n'est pas
        de l'eau) ; un courant d'eau pure n'en porte pas, ``x_in`` reste alors la valeur posée."""
        if air is not None:
            self.w_in = air.w / 1000.0
            self.mdot_dry_air = air.F / (1.0 + self.w_in)
            self.T_air_in_degC = float(air.T)
            self.P_bar = air.P / 1e5
        if produit is not None:
            self.mdot_product_in = produit.F
            if produit.T is not None:
                self.T_product_in_degC = produit.T - 273.15
            if produit.composition:
                from ThermodynamicCycles.FluidPort.debits_especes import _cas, debits_massiques
                m = debits_massiques(produit)
                self.x_in = sum(v for e, v in m.items() if _cas(e) != '7732-18-5') / sum(m.values())
        return self

    def air_sortant(self):
        """Air humide sortant (``AirPort``) : w, débit humide, P et h."""
        from AHU.AirPort.AirPort import AirPort
        from AHU.air_humide import air_humide
        a = AirPort()
        a.w = 1000.0 * self.w_out
        a.F_dry, a.F = self.mdot_dry_air, self.mdot_dry_air * (1.0 + self.w_out)
        a.P = 1e5 * self.P_bar
        a.h = air_humide.Air_h(T_db=self.T_air_out_degC, w=a.w)
        return a

    def calculate(self):
        if None in (self.mdot_product_in, self.x_in, self.x_out, self.mdot_dry_air):
            raise ValueError("SprayDryer: definir mdot_product_in, x_in, x_out, mdot_dry_air")
        if not (0 < self.x_in < self.x_out <= 1):
            raise ValueError("SprayDryer: il faut 0 < x_in < x_out <= 1 (on seche)")

        P = self.P_bar * 1e5

        # --- Bilan de matiere : conservation du solute -> eau evaporee ---
        solute = self.x_in * self.mdot_product_in
        self.mdot_powder = solute / self.x_out
        self.mdot_evaporated = self.mdot_product_in - self.mdot_powder

        # --- Humidite absolue de l'air en sortie ---
        self.w_out = self.w_in + self.mdot_evaporated / self.mdot_dry_air

        # --- Bilan d'energie (humidification quasi adiabatique) ---
        # enthalpie de l'air d'entree (J/kg air sec)
        h_in = HAPropsSI('H', 'T', self.T_air_in_degC + 273.15, 'P', P, 'W', self.w_in)
        # l'eau ajoutee entre a l'etat liquide a la temperature du produit
        h_w_liq = PropsSI('H', 'T', self.T_product_in_degC + 273.15, 'Q', 0, 'water')
        # pertes : chaleur soustraite au bilan de l'air
        Q_loss = self.loss_fraction * self.mdot_evaporated * \
            (PropsSI('H', 'P', P, 'Q', 1, 'water') - h_w_liq)
        # h_out par kg d'air sec (adiabatique corrige des pertes)
        h_out = (self.mdot_dry_air * h_in + self.mdot_evaporated * h_w_liq - Q_loss) / self.mdot_dry_air
        self.T_air_out_degC = HAPropsSI('T', 'H', h_out, 'P', P, 'W', self.w_out) - 273.15
        self.RH_out_pct = HAPropsSI('R', 'T', self.T_air_out_degC + 273.15, 'P', P, 'W', self.w_out) * 100.0

        # --- Decomposition en deux processus fictifs (chap. 12) ---
        T_out_K = self.T_air_out_degC + 273.15
        # dHt : refroidissement a humidite constante w_in, de T_in a T_out
        h_cool = HAPropsSI('H', 'T', T_out_K, 'P', P, 'W', self.w_in)
        self.dHt_kW = self.mdot_dry_air * (h_in - h_cool) / 1000.0
        # dHw : humidification isotherme a T_out, de w_in a w_out
        h_humid = HAPropsSI('H', 'T', T_out_K, 'P', P, 'W', self.w_out)
        self.dHw_kW = self.mdot_dry_air * (h_humid - h_cool) / 1000.0
        self.dQ_kW = self.mdot_dry_air * (h_out - h_in) / 1000.0
        self.SHR = self.dHt_kW / self.dQ_kW if abs(self.dQ_kW) > 1e-9 else float('inf')

        # --- Consommation specifique (chaleur d'evaporation / eau extraite) ---
        self.specific_consumption_kJ_kg = self.dHw_kW / self.mdot_evaporated
        # si chauffage par combustion : l'apport ~ 2x la chaleur de sechage (pertes du cycle)
        if self.T_air_before_heater_degC is None:
            self.combustion_heat_kW = 2.0 * self.dHw_kW
        else:
            # Bilan du réchauffage (Gicquel 2021, ch. 17, fig. 17.22 p. 490) : l'air humide est porté
            # de T_air_before_heater_degC à T_air_in_degC à humidité constante.
            if not self.T_air_before_heater_degC < self.T_air_in_degC:
                raise ValueError(
                    "SprayDryer: T_air_before_heater_degC = %g doit etre inferieure a T_air_in_degC = %g"
                    % (self.T_air_before_heater_degC, self.T_air_in_degC))
            h_before = HAPropsSI('H', 'T', self.T_air_before_heater_degC + 273.15, 'P', P, 'W', self.w_in)
            self.combustion_heat_kW = self.mdot_dry_air * (h_in - h_before) / 1000.0

        # --- Ports (bilan de masse) ---
        self.Air_Inlet.F = self.mdot_dry_air * (1 + self.w_in)
        self.Product_Inlet.F = self.mdot_product_in
        self.Air_Outlet.F = self.mdot_dry_air * (1 + self.w_out)
        self.Powder_Outlet.F = self.mdot_powder

        self.df = pd.DataFrame(
            {'SprayDryer': [
                self.Timestamp,
                round(self.mdot_product_in * 1000, 2),
                round(self.mdot_evaporated * 1000, 2),
                round(self.mdot_powder * 1000, 2),
                round(self.w_out, 5),
                round(self.T_air_out_degC, 2),
                round(self.RH_out_pct, 2),
                round(self.dHt_kW, 1),
                round(self.dHw_kW, 1),
                round(self.dQ_kW, 2),
                round(self.specific_consumption_kJ_kg, 0),
            ]},
            index=['Timestamp', 'product_in_g_s', 'evaporated_g_s', 'powder_g_s', 'w_out',
                   'T_air_out_C', 'RH_out_pct', 'dHt_kW', 'dHw_kW', 'dQ_prime_kW',
                   'specific_consumption_kJ_kg'])
