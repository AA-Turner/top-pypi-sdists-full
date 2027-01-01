"""Compresseur volumetrique a debit impose par la cylindree.

Debit : F = VolEff . cyl . N . rho_asp, avec VolEff = a0 - a1 . Taux ;
rendement isentropique : eta_is = K1 + K2/Taux + K3/Taux^2 ; Pel = Pth /
(eta_is . MecEff).

VALIDATION (test/ThermodynamicCycles/Compressor/test_compressor_m_winandy_2002.py, 07/12/2026)
-------------------------------------------------------------------------------------------
Winandy, Saavedra & Lebrun, *Simplified modelling of an open-type
reciprocating compressor*, Int. J. Therm. Sci. 41 (2002) 183-192
(`winandy_2002`) : Table 1 p. 187, 25 essais MESURES (compresseur ouvert a
2 cylindres, 680 cm3, R12, 366 / 495 / 665 tr/min), relue sur l'image.
Pas de coefficients publies pour cette loi : ce sont des MESURES, et la
validation porte sur la FORME de la loi.
* **Coefficients par defaut (a0 0,95, a1 0,038, K1 0,8, K2 0,0037,
  K3 -0,16) : SANS SOURCE ECRITE (invariant n. 1 non tenu, ecart DECLARE).**
  Sur les 25 essais : debit -8,8 % rms (jusqu'a -17 %), puissance sur
  l'arbre -32 % rms (jusqu'a -43 %). Conserves bit pour bit (scenes et
  scripts existants).
* **Option** ``coefficients='winandy_2002_r12'`` : a0 1,015, a1 0,0373,
  K1 0,653, K2 -0,0654, K3 -0,360, identifies par moindres carres sur les
  25 essais (eta_v = M / (rho_su N Vs), eq. 1 ; eta_s = M (h_2s - h_1) /
  W_sh, eq. 3). Debit a 3,7 % rms (-9,1 % a +6,9 %), puissance sur l'arbre
  a 5,2 % rms (-11 % a +7,4 %), Tdischarge_target=None, MecEff=1.
  Le modele physique de l'article (8 parametres) annonce -6 a +6 % sur le
  debit et -7 a +3 % sur la puissance, deux points a 17 % (p. 191).
* Validation croisee : identifiee sur les seuls 14 essais a 366 tr/min, la
  loi predit les 11 essais a 495 et 665 tr/min a 2,9 % rms sur le debit
  et 8,2 % rms sur la puissance (la loi en Taux seul ignore les pertes
  mecaniques qui croissent avec la vitesse -- limite DECLAREE).
Scene PyqtSimulator « Compresseur a piston ouvert (Winandy 2002 R12) »
(famille « 4 - Composants et utilites »), noeud existant OP_NODE_COMP_M.
"""
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd
from ThermodynamicCycles.results_frame import with_timestamp
from ThermodynamicCycles.References import cite

#: Coefficients identifies sur la Table 1 p. 187 de Winandy et al. (2002),
#: 25 essais au R12 (voir VALIDATION) : (a0, a1, K1, K2, K3).
WINANDY_2002_R12 = (1.015, 0.0373, 0.653, -0.0654, -0.360)
_COEFFICIENTS = {'winandy_2002_r12': WINANDY_2002_R12}


class Object:
    INTERFACE = {'titre': 'Compresseur volumétrique (débit imposé par la cylindrée)', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'HP', 'l': 'Pression de refoulement', 'u': 'Pa', 'defaut': 1500000}, {'k': 'cyl', 'l': 'Cylindrée', 'u': 'm³', 'defaut': 0.02}, {'k': 'f', 'l': 'Fréquence', 'u': 'Hz', 'defaut': 50}, {'k': 'p', 'l': 'Nombre de paires de pôles', 'u': '', 'defaut': 1}, {'k': 'MecEff', 'l': 'Rendement mécanique', 'u': '', 'defaut': 1}, {'k': 'a0', 'l': 'Coefficient a0 du rendement volumétrique', 'u': '', 'defaut': 0.95}, {'k': 'a1', 'l': 'Coefficient a1 du rendement volumétrique', 'u': '', 'defaut': 0.038}, {'k': 'K1', 'l': 'Coefficient K1 du rendement isentropique', 'u': '', 'defaut': 0.8}], 'choix': [{'k': 'coefficients', 'l': 'Jeu de coefficients', 'options': [None, 'winandy_2002_r12'], 'defaut': None}], 'resultats': [{'k': 'F', 'l': 'Débit massique', 'u': 'kg/s'}, {'k': 'Pel', 'l': 'Puissance électrique', 'u': 'W'}, {'k': 'Pu', 'l': 'Puissance utile', 'u': 'W'}, {'k': 'eta_is', 'l': 'Rendement isentropique', 'u': ''}, {'k': 'VolEff', 'l': 'Rendement volumétrique', 'u': ''}, {'k': 'Taux', 'l': 'Taux de compression', 'u': ''}, {'k': 'To', 'l': 'Température de refoulement', 'u': 'K'}]}

    def __init__(self):
        #: None (jeu historique, defaut inchange) ou 'winandy_2002_r12'.
        self.coefficients = None
        self.citations = [cite('winandy_2002', page='187', table='1',
                               note='25 essais R12 ; coefficients identifies')]
        ####parameter
        self.Timestamp = None
        self.eta_is=0.7
        self.MecEff = 1 #"rendement mecanique" 
        self.VolEff = 0.99 # "rendement volumetrique";
        self.cyl= 0.02 #cylindrée en m3
        self.f=50 #SIunits.Frequency rotation
        self.p = 1 #"Nb pole/2" 
        #rendement volumetrique
        self.a0=0.95 #piston, à vis= 0.9
        self.a1=0.038 #piston, à vis= 0.008
        #rendement isentropique
        self.K1=0.8
        self.K2=0.0037
        self.K3=-0.16
        # Mode alternatif (optionnel, sans regression) :
        #   k1 = eta_lim
        #   eta(t) = k1 + k2/t + k3/t^2
        # avec contraintes :
        #   eta_max = k1 - k2^2/(4*k3)
        #   t_max   = -2*k3/k2
        # Si eta_lim, eta_max et t_max sont renseignés, K2/K3 sont résolus
        # automatiquement et la loi ci-dessus est utilisée.
        self.eta_lim = None
        self.eta_max = None
        self.t_max = None
        
        
        self.Inlet=FluidPort() 
        self.F=0.1
       # self.Inlet.F=self.F
        self.Outlet=FluidPort()
        self.So_is=0
        self.To_is=0
        self.Ho_is=0
        self.HP=15*100000
        self.Ho_ref=0
        self.To_ref=0
        self.So_ref=0
        self.Tdischarge_target=80
        self.To=0
        
        
        self.Pu = 50000 # "Puissance utile";
        self.Q_losses=0
        
        #######################################################Dymola
        self.Pel=1000 #Puissance electrique W
        self.Pth= 50000 ## Puissance mécanique theorique isentropique
        self.VitesseDeRotation=0 # "tr/min";
        
        self.Inlet_rho=0 #masse volumique à l'aspiration kg/m3
        self.Vol_Bal=0 #m3/s
        self.Vol_asp=0 #m3/s
        self.Taux=1 #taux de compression
        self.F_upstream = None #debit porte par le port d'entree avant calcul (kg/s)
        self.df = None

    def _use_eta_limit_mode(self):
        return (
            self.eta_lim is not None
            and self.eta_max is not None
            and self.t_max is not None
        )

    def _solve_k2_k3_from_eta_limits(self):
        k1 = float(self.eta_lim)
        eta_max = float(self.eta_max)
        t_max = float(self.t_max)

        if t_max == 0:
            raise ValueError("t_max ne peut pas être nul")

        # Résolution directe du système utilisateur:
        # eta_max = k1 - k2^2/(4*k3)
        # t_max   = -2*k3/k2
        # => k3 = (k1-eta_max)*t_max^2 ; k2 = -2*k3/t_max
        delta = (k1 - eta_max)
        k3 = delta * (t_max ** 2)
        k2 = -2.0 * k3 / t_max
        return k1, k2, k3

    def _compute_eta_is(self):
        if self._use_eta_limit_mode():
            k1, k2, k3 = self._solve_k2_k3_from_eta_limits()
            self.K1 = k1
            self.K2 = k2
            self.K3 = k3

        if self.Taux == 0:
            raise ValueError("Taux de compression nul: impossible de calculer eta_is")

        return self.K1 + self.K2 / self.Taux + self.K3 / (self.Taux ** 2)


    def calculate (self):
        if self.coefficients is not None:
            if self.coefficients not in _COEFFICIENTS:
                raise ValueError("Compressor_m : coefficients inconnus %r (None ou %s)"
                                 % (self.coefficients, ", ".join(_COEFFICIENTS)))
            self.a0, self.a1, self.K1, self.K2, self.K3 = _COEFFICIENTS[self.coefficients]
            self.eta_lim = self.eta_max = self.t_max = None

        self.Taux=self.HP/self.Inlet.P
        self.eta_is=self._compute_eta_is()
        self.VolEff =self.a0-self.a1*self.Taux
        if self.VolEff <= 0:
            raise ValueError(
                "Compressor_m : rendement volumetrique VolEff = a0 - a1*Taux = "
                "%.4g <= 0 pour un taux de compression de %.3g (a0=%g, a1=%g ; "
                "limite Taux < a0/a1 = %.3g). Le compresseur ne debiterait "
                "plus : le debit serait nul ou negatif."
                % (self.VolEff, self.Taux, self.a0, self.a1,
                   self.a0 / self.a1 if self.a1 else float('inf')))
        self.Inlet_rho = ThermoPropsSI('D','P',self.Inlet.P,'H',self.Inlet.h,self.Inlet.fluid)
        
        self.VitesseDeRotation=(self.f/self.p)*60
        
        self.Vol_Bal = self.cyl * (self.VitesseDeRotation / 60)
        self.F = self.VolEff * self.Vol_Bal * self.Inlet_rho
        
        self.Vol_asp = self.F / self.Inlet_rho
      
      
        # Le debit est IMPOSE par la cylindree. Le port d'entree est aligne
        # sur ce debit (bilan de masse du composant), et le debit amont qu'il
        # portait est conserve dans `F_upstream` et affiche dans le df : un
        # ecart entre les deux n'est plus silencieux (corrige le 28/09/2026 --
        # auparavant Outlet.F = F et Inlet.F restait au debit amont).
        self.F_upstream = self.Inlet.F
        self.Inlet.F = self.F
        self.So_is = ThermoPropsSI('S','P',self.Inlet.P,'H',self.Inlet.h,self.Inlet.fluid)
        self.To_is=ThermoPropsSI('T','P',self.HP,'S',self.So_is,self.Inlet.fluid)
        self.Ho_is = ThermoPropsSI('H','P',self.HP,'S',self.So_is,self.Inlet.fluid)
        
        self.Ho_ref = (self.Ho_is-self.Inlet.h)/self.eta_is+self.Inlet.h
        self.To_ref=ThermoPropsSI('T','P',self.HP,'H',self.Ho_ref,self.Inlet.fluid)
        self.So_ref=ThermoPropsSI('S','P',self.HP,'H',self.Ho_ref,self.Inlet.fluid)
        
        # Compresseur REFROIDI (cible) ou NON REFROIDI (adiabatique) :
        # Tdischarge_target=None ou >= temperature adiabatique -> pas de refroidissement.
        if self.Tdischarge_target is None or self.Tdischarge_target >= self.To_ref-273.15:
            self.To=self.To_ref
            self.Ho=self.Ho_ref
            self.So=self.So_ref
        else:
            self.To=self.Tdischarge_target+273.15
            self.Ho=ThermoPropsSI('H','P',self.HP,'T',self.To,self.Inlet.fluid)
            self.So=ThermoPropsSI('S','P',self.HP,'T',self.To,self.Inlet.fluid)
        
        self.Outlet.fluid=self.Inlet.fluid
        self.Outlet.h=self.Ho
        self.Outlet.F=self.F
        self.Outlet.P=self.HP
        
        self.Pu=self.F*(self.Ho_ref-self.Inlet.h)
        
        self.Q_losses=self.F*(self.Ho_ref-self.Ho)
       # print("To_is=",self.To_is-273.15,"H3is=",self.Ho_is,"T3ref=",self.To_ref-273.15,"H3ref=",self.Ho_ref,"To=",self.To-273.15,"Ho=",self.Ho)
       # print("Q_comp=",self.Pu)
       # print("Q_losses=",self.Q_losses)
       # print("self.Inlet.F=",self.Inlet.F)
       
        self.Pth = self.F * (self.Ho_is-self.Inlet.h)
        self.Pel = self.Pth / (self.eta_is * self.MecEff)

        self.df = pd.DataFrame({'Compressor_m': [
                self.Inlet.fluid, round(self.eta_is, 4),
                round(self.VolEff, 4), round(self.Taux, 2),
                round(self.F, 4),
                (round(self.F_upstream, 4) if self.F_upstream is not None else None),
                round(self.VitesseDeRotation, 1),
                round(self.Inlet.P / 1e5, 2), round(self.HP / 1e5, 2),
                round(self.To_ref - 273.15, 2),
                (round(self.Tdischarge_target, 1) if self.Tdischarge_target is not None else "adiabatique"),
                round(self.Pu, 1), round(self.Q_losses, 1),
                round(self.Pth, 1), round(self.Pel, 1)]},
                index=['Fluid', 'eta_is', 'VolEff', 'Taux',
                'F (kg/s)', 'F_amont remplace (kg/s)', 'VitesseDeRotation (tr/min)',
                'Inlet.P (bar)', 'HP (bar)',
                'To_ref (C)', 'Tdischarge_target (C)',
                'Pu (W)', 'Q_losses (W)', 'Pth (W)', 'Pel (W)'])
        with_timestamp(self)
