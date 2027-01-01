from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd 
from ThermodynamicCycles.recalcul import refuser
from ThermodynamicCycles.results_frame import completer_df, etat_port, stamp, tableaux_demandes, with_timestamp

class Object :
    """Condenseur d'un cycle : la sortie est le liquide saturé à la pression d'entrée, moins le
    sous-refroidissement ``subcooling`` ; ``Q_cond`` est la chaleur cédée par le fluide.

    VALIDATION (test/Reference/test_vb175_cycle_frigorifique_cengel.py, 25/12/2026)
    Y. A. Çengel et M. A. Boles, Thermodynamics: An Engineering Approach, 7e éd., McGraw-Hill, 2011,
    problème 11-26 (manuel des solutions, p. 11-19) : R-134a, 0,025 kg/s, condenseur à 1,4 MPa.
    * sous-refroidissement de 4,4 K (liquide à 48 °C), refoulement d'un compresseur de rendement 0,88 :
      h2 - h3 = 181,40 kJ/kg pour 181,35 publié, Q_cond = 4,535 kW pour 4,534 (0,02 %) ;
    * cycle idéal, liquide saturé : 3,946 kW pour 3,947 publié (0,02 %).
    Tolérance du test : 2e-3. Le manuel prend l'enthalpie du liquide sous-refroidi égale à celle du liquide
    saturé à 48 °C ; la classe la lit à (1,4 MPa ; 48,02 °C) : 0,02 kJ/kg d'écart.
    En condenseur de cycle à vapeur (test/Reference/test_vb175_rankine_hirn_meunier.py) : F. Meunier,
    Aide-mémoire Thermodynamique de l'ingénieur, 2e éd., Dunod, 2009, tableau 5.1 p. 157 : liquide saturé
    à 40 °C, 167,53 kJ/kg pour 167,46 (0,04 %).
    Second fluide, R-22 (test/Reference/test_vb177_cycle_frigorifique_r22_cengel.py, 25/12/2026, VB177) :
    Çengel et Boles 2011, problème 11-25 (c), manuel des solutions p. 11-18, cycle idéal entre −15 et
    40 °C, liquide saturé en sortie : chaleur cédée 191,22 kJ/kg pour 190,9 publié (0,2 %). L'en-tête
    du manuel nomme le R-134a ; ses enthalpies sont celles du R-22. Tolérance 3e-3.
    Validations antérieures : test/Reference/test_moran_2003_cycles_assembles.py (Moran et al. 2003,
    ex. 8.1, 8.2, 8.5 à 8.7).
    LIMITE : le sous-refroidissement est une DONNÉE ; ni surface d'échange ni fluide secondaire ne sont
    calculés ici, et la désurchauffe n'est pas distinguée de la condensation.
    """
    INTERFACE = {'titre': 'Condenseur (cycle frigorifique)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'subcooling', 'l': 'Sous-refroidissement', 'u': 'K', 'defaut': 2}], 'choix': [], 'resultats': [{'k': 'Q_cond', 'l': 'Puissance de condensation', 'u': 'W'}, {'k': 'Tl_sat', 'l': 'Température de saturation liquide', 'u': 'K'}, {'k': 'To', 'l': 'Température de sortie', 'u': 'K'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet=FluidPort() 
        self.Outlet=FluidPort()
        self.Tl_sat=0
        self.Hl_sat = 0
        self.Sl_sat = 0
        self.subcooling=2
        self.Q_cond=0
        #Output Data
        self.df=[]
        
    def calculate (self):
        if self.subcooling < 0:              # VB49
            refuser(self, "Condenser : subcooling = %r K, sous-refroidissement >= 0 attendu"
                    % (self.subcooling,))
        # sortie = liquide sature - sous-refroidissement : calcul commun a l'echangeur
        # monofluide (VB167) ; sous-refroidissement nul -> lu par le titre Q = 0.
        from ThermodynamicCycles.HEX.SingleStreamBalanceSetpointHEX import saturated_outlet
        self.Tl_sat, self.Hl_sat, self.Sl_sat, self.To, self.Ho, self.So = saturated_outlet(
            self.Inlet.P, self.Inlet.fluid, 'saturated_liquid', self.subcooling)
        #print("H5=",self.Hl_sat )
        #print("self.Inlet.P=",self.Inlet.P )
        #print("self.Inlet.fluid=",self.Inlet.fluid )
        
        if self.Inlet.h < self.Ho - 1.0:           # VB49 : la puissance serait negative
            h_in, h_l, h_o = self.Inlet.h / 1e3, self.Hl_sat / 1e3, self.Ho / 1e3
            refuser(self, "Condenser : l'entree est deja liquide et plus froide que la sortie "
                    "(Inlet.h = %.1f kJ/kg, liquide sature %.1f, sortie %.1f) : rien a condenser"
                    % (h_in, h_l, h_o))
        self.Outlet.fluid=self.Inlet.fluid
        self.Outlet.h=self.Ho
        self.Outlet.F=self.Inlet.F
        self.Outlet.P=self.Inlet.P
        
        self.Q_cond=self.Inlet.F*(self.Inlet.h-self.Outlet.h)

        #self.Outlet.calculate_properties()
        if not tableaux_demandes():          # point fixe d'un appelant : tableau non construit
            stamp(self)
            return
        self.df = pd.DataFrame({'Condenser': [self.Inlet.fluid,self.Outlet.F,self.Tl_sat-273.15,self.Hl_sat/1000,self.Sl_sat/1000,self.To-273.15,self.Ho/1000,self.So/1000,self.Q_cond/1000,], },
                      index = ['fluid','Outlet.F',"Tl_sat(°C)",    "Hl_sat(kJ/kg)",      "Sl_sat(kJ/kg-K)",       "To(°C)",      "Ho(kJ/kg)",       "So(kJ/kg-K)",     "Q_cond(kW)", ])
        with_timestamp(self)
        completer_df(self, {
            'Pcond(bar)': self.Inlet.P / 1e5,
            'T_entrée(°C)': etat_port(self.Inlet)[0],
            'h_entrée(kJ/kg)': self.Inlet.h / 1000,
            'Sous-refroidissement(K)': self.subcooling,
            'Chaleur massique cédée(kJ/kg)': (self.Inlet.h - self.Ho) / 1000,
        })

      