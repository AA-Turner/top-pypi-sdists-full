from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd 
from ThermodynamicCycles.results_frame import completer_df, etat_port, stamp, tableaux_demandes, with_timestamp
from ThermodynamicCycles.Source.Source import MissingInputError

class Object :
    """Détendeur : laminage isenthalpique de ``Inlet`` à la pression ``Outlet.P`` fixée par l'appelant.

    VALIDATION (test/Reference/test_vb175_cycle_frigorifique_cengel.py, 25/12/2026)
    Y. A. Çengel et M. A. Boles, Thermodynamics: An Engineering Approach, 7e éd., McGraw-Hill, 2011,
    problème 11-26 (manuel des solutions, p. 11-19) : R-134a détendu de 1,4 MPa à 200 kPa, h4 = h3.
    * liquide à 48 °C : effet frigorifique en aval h1 - h4 = 132,70 kJ/kg pour 132,66 publié (0,03 %),
      sortie à -10,08 °C (publié -10,1), titre 0,398 ;
    * liquide saturé : h1 - h4 = 117,22 kJ/kg pour 117,24 publié (0,02 %), titre 0,431.
    Tolérance du test : 2e-3 sur les différences d'enthalpie ; h4 = h3 à 1e-12 près.
    Second fluide, R-22 (test/Reference/test_vb177_cycle_frigorifique_r22_cengel.py, 25/12/2026, VB177) :
    Çengel et Boles 2011, problème 11-25 (c), manuel des solutions p. 11-18 : liquide saturé à 40 °C
    détendu à la pression de saturation de −15 °C, h4 = h3, effet frigorifique en aval 149,52 kJ/kg pour
    149,2 publié (0,2 %), COP du cycle 3,585 pour 3,582.
    Validations antérieures : test/Reference/test_moran_2003_cycles_assembles.py (Moran et al. 2003,
    ex. 8.5 à 8.7).
    LIMITE : le débit est celui de l'amont ; ni section de passage ni loi d'ouverture ne sont calculées.
    """
    INTERFACE = {'titre': 'Détendeur', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [], 'choix': [], 'resultats': [{'k': 'Q_exp', 'l': 'Puissance échangée dans la détente', 'u': 'W'}]}

    def __init__(self):
        self.Timestamp = None
        self.Inlet=FluidPort() 
        self.Outlet=FluidPort()
       
  
        self.Q_exp=0

         #Output Data
        self.df=[]

    def calculate(self):
        """Détente isenthalpique de `Inlet` à `Outlet.P` (Pa).

        Refuse une pression de sortie supérieure à l'entrée : un détendeur ne
        comprime pas (accepté sans message jusqu'au 10/12/2026)."""
        for nom, valeur in (("Inlet.P", self.Inlet.P), ("Inlet.h", self.Inlet.h),
                            ("Outlet.P", self.Outlet.P)):
            if valeur is None:
                raise MissingInputError("Détendeur : %s n'est pas renseigné." % nom)
        if self.Outlet.P > self.Inlet.P * (1.0 + 1e-9):
            raise ValueError(
                "Détendeur : pression de sortie %.4g bar supérieure à l'entrée "
                "%.4g bar." % (self.Outlet.P / 1e5, self.Inlet.P / 1e5))
        self.Outlet.fluid=self.Inlet.fluid
        #print(self.Inlet.h)
        self.Outlet.h = self.Inlet.h
        #print("Ho=",self.Outlet.h)
        self.Outlet.T=ThermoPropsSI('T','P',self.Outlet.P,'H',self.Outlet.h,self.Inlet.fluid)
     
        #print("self.Outlet.T °C=",self.Outlet.T-273.15)
        #print("valv self.Outlet.P=",self.Outlet.P)
        self.Outlet.S =ThermoPropsSI('S','P',self.Outlet.P,'H',self.Outlet.h,self.Inlet.fluid)
        
        
        self.Outlet.F=self.Inlet.F
        #self.Outlet.P=self.LP
        #pour calculate une detente avec travail exterieur :(=0)
        self.Q_exp=self.Inlet.F*(self.Outlet.h-self.Inlet.h)

        self.Outlet.calculate_properties()
        
        if not tableaux_demandes():          # point fixe d'un appelant : tableau non construit
            stamp(self)
            return
        self.df = pd.DataFrame({'Expansion_Valve': [self.Inlet.fluid,self.Outlet.F,self.Outlet.T-273.15, self.Outlet.h/1000, self.Outlet.S/1000,], },
                      index = ['fluid','Outlet.F', "To(°C)", "Ho (kJ/kg)", "So(kJ/kg-K)", ])
        with_timestamp(self)
        T_entree = etat_port(self.Inlet)[0]
        completer_df(self, {
            'P_entrée(bar)': self.Inlet.P / 1e5,
            'P_sortie(bar)': self.Outlet.P / 1e5,
            'T_entrée(°C)': T_entree,
            'Chute de température(K)': (None if T_entree is None
                                        else T_entree - (self.Outlet.T - 273.15)),
            'Titre en sortie(-)': etat_port(self.Outlet)[1],
        })


       