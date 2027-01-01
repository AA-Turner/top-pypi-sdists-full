from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd
from ThermodynamicCycles.results_frame import completer_df, etat_port, with_timestamp


def polytropic_outlet_enthalpy(fluid, P_in, h_in, P_out, eta_poly, n_stages, compression):
    """Enthalpie de sortie d'une compression ou d'une detente POLYTROPIQUE.

    Le rendement polytropique est le rendement isentropique d'un etage
    ELEMENTAIRE (R. Gicquel, *Energy Systems*, 2021, ch.8, Fig. 8.5,
    p.195-196) : la transformation est decoupee en `n_stages` etages de meme
    rapport de pression, chacun isentropique a eta_poly pres, sur les
    proprietes REELLES du fluide (aucune hypothese de gaz parfait ni de
    gamma constant). Verifie contre Thermoptim : detente de vapeur
    165 -> 0,023 bar, eta_is 0,85 <=> eta_poly 0,80501 (Gicquel p.196).
    """
    if not 0.0 < eta_poly <= 1.0:
        raise ValueError("rendement polytropique %r hors de ]0, 1]" % (eta_poly,))
    if n_stages < 1:
        raise ValueError("nombre d'etages %r < 1" % (n_stages,))
    r = (P_out / P_in) ** (1.0 / n_stages)
    P, h = P_in, h_in
    for _ in range(int(n_stages)):
        s = ThermoPropsSI('S', 'P', P, 'H', h, fluid)
        P_next = P * r
        h_is = ThermoPropsSI('H', 'P', P_next, 'S', s, fluid)
        if compression:
            h = h + (h_is - h) / eta_poly
        else:
            h = h - eta_poly * (h - h_is)
        P = P_next
    return h

class Object:
    """Turbine adiabatique : détente de ``Inlet`` à la pression ``LP`` avec le rendement isentropique
    ``IsenEff`` (ou polytropique ``eta_poly``) ; ``Q_turb`` est la puissance cédée par le fluide.

    VALIDATION (test/Reference/test_vb175_rankine_hirn_meunier.py, 25/12/2026)
    F. Meunier, Aide-mémoire Thermodynamique de l'ingénieur, 2e éd., Dunod, 2009, § 5.2 : cycle de Rankine
    entre 40 et 300 °C (tableau 5.1 p. 157), 0,0738 / 85,81 bar.
    * détente isentropique de la vapeur saturée (p. 158) : titre 0,668 pour 0,668 publié, sortie à
      1 775,08 kJ/kg pour 1 774,99, travail 974,55 kJ/kg pour 973,62 (0,1 %) ;
    * rendement isentropique 0,85 (p. 164) : sortie à 1 921,27 kJ/kg pour 1 921,04 (0,01 %) ;
    * cycle de Hirn, vapeur à 500 °C (tableau 5.2 p. 169) : titre 0,796 pour 0,795, sortie à
      2 082,27 kJ/kg pour 2 080,61 (0,08 %), rendement du cycle 0,405 pour 0,405.
    Tolérance du test : 2e-3 (logiciel non nommé du livre contre CoolProp, IAPWS-95).
    Erreurs du livre : le tableau 5.2 imprime 1 967,50 kJ/kg pour le point 6 (2 080,61 dans le texte de la
    même page) ; la p. 160 écrit h4 - h5 = 998 kJ/kg pour 973,62.
    Validations antérieures : test/Reference/test_moran_2003_cycles_assembles.py (Moran et al. 2003,
    ex. 8.1 et 8.2, Brayton ex. 9.3 et 9.4) ; rendement polytropique : Gicquel 2021 p. 196, voir
    ``polytropic_outlet_enthalpy``.
    VALIDATION, détentes avec resurchauffes et à contre-pression (test/Reference/
    test_vb177_detentes_exergie_meunier.py, 25/12/2026, VB177)
    F. Meunier 2009, § 5.2.5, tableau 5.3 p. 177 (cycle supercritique, trois détentes isentropiques depuis
    600 °C) : 250 → 50 bar, sortie à 330,2 °C pour 330 et 3 015,4 kJ/kg pour 3 013 ; 50 → 2,5 bar, 168,6 °C
    pour 168 et 2 804,0 kJ/kg pour 2 803 ; 2,5 → 0,1 bar, 147,1 °C pour 147 et 2 777,4 kJ/kg pour 2 776 ;
    travaux 478,1 / 862,8 / 927,0 kJ/kg pour 478 / 863 / 927. Tolérance 1,5e-3 (points lus par le livre
    sur un diagramme).
    § 5.2.6, tableau 5.4 p. 180 (85,81 bar et 500 °C → 5 bar) : isentropique, 2 691,2 kJ/kg pour 2 689 et
    titre 0,973 pour 0,972 ; rendement isentropique 0,85, 172,8 °C pour 172, 2 796,4 kJ/kg pour 2 794,4,
    travail 596,0 kJ/kg pour 596,5 (p. 182). Tolérance 2e-3.
    Erreur du livre, p. 179 : rendement du cycle supercritique imprimé 0,537 ; les points du tableau 5.3
    donnent 2 268 / 4 852 = 0,467 (la classe : 0,4673). La formule imprimée écrit 3 073 pour h9 = 3 703.
    LIMITE : le rendement est une DONNÉE, constant ; le fonctionnement hors nominal (droite de Willans)
    est dans ``SteamTurbineWillans``.
    """
    INTERFACE = {
        'titre': 'Turbine',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'IsenEff', 'l': 'Rendement isentropique', 'u': '-', 'defaut': 0.7},
            {'k': 'LP', 'l': 'Pression de sortie', 'u': 'Pa', 'defaut': 100000},
            {'k': 'eta_poly', 'l': 'Rendement polytropique (remplace IsenEff)', 'u': '-', 'defaut': None},
            {'k': 'n_stages_poly', 'l': 'Nombre de pas du calcul polytropique', 'u': '-', 'defaut': 100},
        ],
        'choix': [],
        'resultats': [
            {'k': 'Q_turb', 'l': 'Puissance produite', 'u': 'W'},
            {'k': 'To', 'l': 'Température de sortie', 'u': 'K'},
            {'k': 'Ho', 'l': 'Enthalpie de sortie', 'u': 'J/kg'},
            {'k': 'To_is', 'l': 'Température de sortie isentropique', 'u': 'K'},
            {'k': 'IsenEff_equivalent', 'l': 'Rendement isentropique équivalent', 'u': '-'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.IsenEff=0.7
        self.Inlet=FluidPort()
        self.F=0.1
        self.Inlet.F=self.F
        self.Outlet=FluidPort()
        self.So_is=0
        self.To_is=0
        self.Ho_is=0
        self.LP=1*100000
        self.Ho=0
        self.To=0
        self.So=0

        self.Q_turb=0
        self.df = None
        # Rendement POLYTROPIQUE (10/11/2026) : s'il est donne, il remplace
        # IsenEff ; le rendement isentropique EQUIVALENT est publie dans
        # `IsenEff_equivalent` (IsenEff, donnee de l'appelant, n'est pas ecrase).
        self.eta_poly = None
        self.n_stages_poly = 100
        self.IsenEff_equivalent = None
   
        
    def calculate (self):
        self.F=self.Inlet.F
        self.So_is = ThermoPropsSI('S','P',self.Inlet.P,'H',self.Inlet.h,self.Inlet.fluid)
        self.To_is=ThermoPropsSI('T','P',self.LP,'S',self.So_is,self.Inlet.fluid)
        self.Ho_is = ThermoPropsSI('H','P',self.LP,'S',self.So_is,self.Inlet.fluid)
        
        if self.eta_poly is None:
            self.Ho = (self.Ho_is-self.Inlet.h)*self.IsenEff+self.Inlet.h
            self.IsenEff_equivalent = self.IsenEff
        else:
            self.Ho = polytropic_outlet_enthalpy(
                self.Inlet.fluid, self.Inlet.P, self.Inlet.h, self.LP,
                self.eta_poly, self.n_stages_poly, compression=False)
            self.IsenEff_equivalent = (self.Inlet.h - self.Ho) / (self.Inlet.h - self.Ho_is)
        self.To=ThermoPropsSI('T','P',self.LP,'H',self.Ho,self.Inlet.fluid)
        self.So=ThermoPropsSI('S','P',self.LP,'H',self.Ho,self.Inlet.fluid)      
        
        self.Outlet.fluid=self.Inlet.fluid
        self.Outlet.h=self.Ho
        self.Outlet.F=self.F
        self.Outlet.P=self.LP
        
        self.Q_turb=-self.Inlet.F*(self.Ho-self.Inlet.h)

        self.df = pd.DataFrame({'Turbine': [
                self.Inlet.fluid, round(self.IsenEff, 3),
                round(self.Inlet.P / 1e5, 2), round(self.LP / 1e5, 2),
                round(self.F, 4),
                round(self.To - 273.15, 2), round(self.Ho, 1),
                round(self.So, 2), round(self.Q_turb, 1)]},
                index=['Fluid', 'IsenEff', 'Inlet.P (bar)', 'LP (bar)',
                'F (kg/s)', 'To (C)', 'Ho (J/kg)', 'So (J/kg.K)',
                'Q_turb (W)'])
        with_timestamp(self)
        completer_df(self, {
            'T_entrée(°C)': etat_port(self.Inlet)[0],
            'h_entrée(kJ/kg)': self.Inlet.h / 1000,
            'Taux de détente(-)': self.Inlet.P / self.LP,
            'T_sortie isentropique(°C)': self.To_is - 273.15,
            'h_sortie isentropique(kJ/kg)': self.Ho_is / 1000,
            'h_sortie(kJ/kg)': self.Ho / 1000,
            'Titre en sortie(-)': etat_port(self.Outlet)[1],
            'Rendement isentropique équivalent(-)': self.IsenEff_equivalent,
            'Rendement polytropique imposé(-)': self.eta_poly,
            'Travail massique(kJ/kg)': (self.Inlet.h - self.Ho) / 1000,
            'Q_turb(kW)': self.Q_turb / 1000,
        })

        