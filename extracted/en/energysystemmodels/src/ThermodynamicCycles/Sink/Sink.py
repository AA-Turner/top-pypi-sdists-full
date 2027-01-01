from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd 
from datetime import datetime
from ThermodynamicCycles.results_frame import stamp
import logging

logger = logging.getLogger(__name__)

class Object:
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Sortie de fluide (puits du procédé)',
        'entrees': ['Inlet'], 'sorties': [],
        'parametres': [{'k': 'Po_bar', 'l': 'Pression imposée (sinon : celle de l\'amont)', 'u': 'bar', 'defaut': None}],
        'choix': [],
        'resultats': [
            {'k': 'F', 'l': 'Débit massique', 'u': 'kg/s'},
            {'k': 'To_degC', 'l': 'Température', 'u': '°C'},
            {'k': 'H', 'l': 'Enthalpie massique', 'u': 'J/kg'},
            {'k': 'Q', 'l': 'Puissance (enthalpie transportée)', 'u': 'W'},
            {'k': 'F_m3h', 'l': 'Débit volumique', 'u': 'm3/h'},
        ],
    }
    def __init__(self):
        self.Timestamp = None
        #Input and Output Connector
       # self.Inlet=FluidPort() 
        self.Inlet=FluidPort()

        #output Data
        self.fluid=None #"air"
        self.F_Sm3s=0
        self.F_m3s=0
        self.Po_bar=None  # Pas de pression imposée par défaut
        self._Po_lue=None  # derniere pression lue en amont (non imposee)
        self.To_degC=0

        self.F_Sm3h=0
        self.F_m3h=0
        self.F_kgh=0
        


        

        #Initial Values
        self.Inlet.fluid=None #"air"
        self.Inlet.P=None #101325
        self.F=None #0.1
        self.H=None
        self.D=None
        
        self.Q=0
        self.fluid_quality="liquid"
        self.df = pd.DataFrame()
       
    
        
    def calculate (self):
        stamp(self)
        try:
            self.F=self.Inlet.F
            self.fluid=self.Inlet.fluid
            # Une pression LUE au calcul precedent n'est pas une pression IMPOSEE
            # (VB49, 23/12/2026) : recalcule apres un changement d'amont, le
            # puits remettait l'ancienne pression.
            if self.Po_bar is not None and self.Po_bar != self._Po_lue:
                self._Po_lue=None
                self.Inlet.P=self.Po_bar*100000
            else:
                self.Po_bar=self._Po_lue=self.Inlet.P/100000
        
            #calcul de l'état du fluid
            try:
                self.To_degC=ThermoPropsSI("T", "P", 100000*self.Po_bar, "H", self.Inlet.h,self.fluid)-273.15
            except:
                self.To_degC=0-273.15

            # Liquide incompressible CoolProp (INCOMP:: eau de mer, eau glycolée...) :
            # ni point critique ni titre, donc liquide ; même règle que Source (VB128).
            try:
                pressure_critical = ThermoPropsSI("Pcrit", None, None, None, None, self.fluid)
            except Exception:
                pressure_critical = None

            if pressure_critical is None:
                self.Q = None
                self.fluid_quality = "liquid" if 'INCOMP::' in str(self.fluid).upper() else "unknown"
            elif (100000*self.Po_bar)<pressure_critical: #comparer à la pression critique
                Hv=ThermoPropsSI("H", "P", 100000*self.Po_bar, "Q", 1, self.fluid)
            # print("Hv=",Hv)
                Hl=ThermoPropsSI("H", "P", 100000*self.Po_bar, "Q", 0, self.fluid)
            #  print("Hl=",Hl)
                self.Q=1-((Hv-self.Inlet.h)/(Hv-Hl))
                
                if self.Q>=1:
                # print(self.fluid+" vapeur"+"%.2f" % self.Q) #"%d" % 
                    self.fluid_quality="vapor"
                elif (self.Q<1 and self.Q>0):
                # print(self.fluid+" diphasique"+"%.2f" % self.Q) #"%d" % 
                    self.fluid_quality="two-phase"
                else:
                    #print(self.fluid+" liquide"+"%.2f" % self.Q) #"%d" % 
                    self.fluid_quality="liquid"
            # print("Qualité=",self.Q)
                
            else:
                #print(self.fluid+" supercritique") #"%d" % 
                self.fluid_quality="supercritical"
                
            
            if pressure_critical is not None and (100000*self.Po_bar)<pressure_critical: #comparer à la pression critique
                if self.Q>1:
                    self.F_m3s=self.Inlet.F/ThermoPropsSI("D", "P", 100000*self.Po_bar, "T", (self.To_degC+273.15), self.fluid)
                elif (self.Q<=1 and self.Q>=0):
                    self.F_m3s=self.Q*self.Inlet.F/ThermoPropsSI("D", "P", 100000*self.Po_bar, "Q", 1, self.fluid)+(1-self.Q)*self.Inlet.F/ThermoPropsSI("D", "P", 100000*self.Po_bar, "Q", 0, self.fluid)
                else:
                    self.F_m3s=self.Inlet.F/ThermoPropsSI("D", "P", 100000*self.Po_bar, "T", (self.To_degC+273.15), self.fluid)        
            else:    
                self.F_m3s=self.Inlet.F/ThermoPropsSI("D", "P", 100000*self.Po_bar, "T", (self.To_degC+273.15), self.fluid)
            
            try:
                self.F_Sm3s=self.Inlet.F/ThermoPropsSI("D", "P", 100000*1.01325, "T", (15+273.15), self.fluid)
            except Exception:
                if pressure_critical is not None:
                    raise
                self.F_Sm3s=None  # liquide INCOMP hors de son domaine à 15 °C

            self.F_Sm3h=self.F_Sm3s*3600 if self.F_Sm3s is not None else None
            self.F_m3h=self.F_m3s*3600
            self.F_kgh=self.Inlet.F*3600

            self.H=self.Inlet.h*self.F
            self.D=ThermoPropsSI("D", "P", 100000*self.Po_bar, "T", (self.To_degC+273.15), self.fluid)
            
            self.Inlet.calculate_properties()
       

            self.df = pd.DataFrame({'Sink': [self.Timestamp,self.Inlet.fluid,round(self.Inlet.F,3),round(self.Inlet.P,1),round(self.Inlet.P/100000,1),round(self.Inlet.h,0),round(self.H,0),self.fluid_quality,self.Q,round(self.D,1),(round(self.F_Sm3h,0) if self.F_Sm3h is not None else None),round(self.F_m3h,0),round(self.F_kgh,0),], },
                        index = ['Timestamp','fluid','F_kgs','Inlet.P(Pa)','Inlet.P(bar)','Inlet.h(J/kg)','H(W)','fluid_quality','Q','D (kg/m3)','F_Sm3h','F_m3h', 'F_kgh',])
            #print(self.df)
            
        except:
            logger.error('''Error! please connect the sink to another model or check that: \nInlet.fluid, Inlet.F, Inlet.P and Inlet.h \nare known''')