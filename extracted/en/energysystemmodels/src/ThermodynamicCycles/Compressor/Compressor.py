from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import pandas as pd 
from ThermodynamicCycles.results_frame import completer_df, stamp, tableaux_demandes
from ThermodynamicCycles.Source.Source import MissingInputError
from ThermodynamicCycles.recalcul import oublier, publier


class DischargeBelowDewPointError(ValueError):
    """Consigne de refoulement d'un compresseur refroidi sous la rosee a HP.

    Refroidir le refoulement sous la temperature de rosee a la pression de
    refoulement ferait sortir du compresseur un melange diphasique ou un
    liquide : la chaleur de condensation serait comptee en « pertes » du
    compresseur, hors du condenseur, et un cycle frigorifique publierait un
    COP negatif (cas mesure le 23/11/2026 : R134a 45/85 degC, consigne 80 degC,
    COP -0,17 pour 5,254). Le cas n'est pas un compresseur : on le refuse.
    """


class WetDischargeError(ValueError):
    """Refoulement ADIABATIQUE diphasique : compression humide.

    Avec un fluide « sec » (pente positive de la courbe de rosee dans le
    diagramme T-s : R245fa, R1233zd(E), R600a...), une compression a fort
    rendement isentropique partant d'une vapeur peu surchauffee retombe sous la
    courbe de rosee a HP : h_refoulement < h''(HP). Le bilan reste calculable
    (h2 = h1 + (h2s - h1)/eta_is), mais le compresseur aspire alors une vapeur
    qui condense en cours de compression, regime hors du domaine d'un
    rendement isentropique de catalogue. Cas mesure le 24/11/2026 (item 2m) :
    R245fa, evaporation 45 degC + 5 K, condensation 105 degC, eta_is 0,85 ->
    titre 0,986 au refoulement.

    Refuse par defaut (invariant n°2) ; `allow_wet_discharge = True` accepte le
    point et publie le titre dans `discharge_quality`.
    """


class Object:
    """Compresseur a rendement isentropique (ou polytropique) impose, adiabatique
    ou refroidi jusqu'a une temperature de refoulement.

    VALIDATION (test/Reference/test_vb132_compressor.py, 23/12/2026)
    Winandy, Saavedra & Lebrun, Applied Thermal Engineering 22 (2002) 107-120,
    Table 1 p. 110 (page 4 du PDF) : 28 essais d'un compresseur scroll
    hermetique au R22 (2,4 a 7,3 bar -> 11,9 a 25,3 bar). `eta_is` = eq. (3) de
    l'article (p. 114), tire du debit et de la puissance mesures : 0,534 a
    0,716 (Fig. 5 p. 113 : environ 0,54 a 0,72).
    * adiabatique : refoulement calcule 1,6 a 14,2 K AU-DESSUS du mesure ;
    * refoulement impose au mesure (`Tdischarge_target`) : `Q_losses` = 286 a
      1 166 W, 4,6 a 14,6 % de la puissance -- la chaleur que la carcasse cede a
      l'ambiance, que l'hypothese adiabatique ignore.
    LIMITE : `eta_is` est une DONNEE ; il varie de 0,53 a 0,72 sur la plage. Le
    modele qui le predit pour cette machine est `VolumetricCompressor` (Rv).
    """
    INTERFACE = {'titre': 'Compresseur', 'entrees': ['Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'eta_is', 'l': 'Rendement isentropique', 'u': '', 'defaut': 0.75}, {'k': 'HP_bar', 'l': 'Haute pression', 'u': 'bar', 'defaut': 15.0}, {'k': 'Tcond_degC', 'l': 'Température de condensation (au lieu de la pression)', 'u': '°C', 'defaut': None}, {'k': 'Tdischarge_target', 'l': 'Température de refoulement visée', 'u': '°C', 'defaut': None}, {'k': 'HeatLossesRatio', 'l': 'Part de pertes thermiques', 'u': '', 'defaut': 0}], 'choix': [], 'resultats': [{'k': 'Q_comp', 'l': 'Puissance du compresseur', 'u': 'W'}, {'k': 'To', 'l': 'Température de refoulement', 'u': 'K'}, {'k': 'To_is', 'l': 'Température de refoulement isentropique', 'u': 'K'}]}

    def __init__(self):
        self.Timestamp=None

        #Input and Output Connector
        self.Inlet=FluidPort() 
        self.Outlet=FluidPort()

        #Input Data
        self.eta_is=0.75
        self.HP_bar=None
        self.Tcond_degC=None
        self.HP=None #self.HP_bar*100000
        self.Tdischarge_target=None #°C
        

        #Initial Values
        self.Inlet.fluid="air"
        self.Inlet.P=None
        self.F=0.1
        self.Inlet.F=self.F

        self.F_Sm3s=None
        self.F_Sm3h=None
        
        #Output Data
        self.df=[]
        self.HeatLossesRatio=0
        self.So_is=0
        self.To_is=0
        self.Ho_is=0
        self.Ho_ref=0
        self.To_ref=0
        self.So_ref=0
        self.To=0
        self.Q_comp=None
        self.Q_losses=0
        self.Ti_degC=0
        # Rendement POLYTROPIQUE (10/11/2026) : s'il est donne, il remplace
        # eta_is ; le rendement isentropique EQUIVALENT est publie dans
        # `eta_is_equivalent` (eta_is, donnee de l'appelant, n'est pas ecrase).
        self.eta_poly = None
        self.n_stages_poly = 100
        self.eta_is_equivalent = None
        # Compression humide (item 2m, 24/11/2026) : refusee par defaut
        # (`WetDischargeError`). `discharge_quality` = titre au refoulement si
        # celui-ci est diphasique, None sinon (vapeur surchauffee, supercritique).
        self.allow_wet_discharge = False
        self.discharge_quality = None

    def _check_discharge_above_dew_point(self):
        """Leve `DischargeBelowDewPointError` si la consigne refroidie est au
        niveau ou sous la rosee a HP (sous-critique seulement : au-dessus du
        point critique il n'y a pas de rosee, le cas reste accepte)."""
        fluid = self.Inlet.fluid
        try:
            p_crit = ThermoPropsSI('Pcrit', None, None, None, None, fluid)
        except Exception:
            return              # fluide sans point critique tabule : rien a verifier
        if self.HP is None or self.HP >= p_crit:
            return
        T_dew = ThermoPropsSI('T', 'P', self.HP, 'Q', 1, fluid)
        if self.To <= T_dew:
            raise DischargeBelowDewPointError(
                "Consigne de refoulement %.2f degC au niveau ou sous la rosee "
                "%.2f degC a %.3f bar (%s) : le refoulement ne serait plus de la "
                "vapeur. Relever la consigne (au-dessus du refoulement adiabatique "
                "%.2f degC, le compresseur est adiabatique)."
                % (self.To - 273.15, T_dew - 273.15, self.HP / 1e5, fluid,
                   self.To_ref - 273.15))

    def _discharge_quality(self, h):
        """Titre de l'etat (HP, h) s'il est diphasique, None sinon.

        Sous-critique seulement ; un fluide sans point critique tabule
        (incompressible, melange) n'a pas de cloche a verifier -> None."""
        fluid = self.Inlet.fluid
        try:
            p_crit = ThermoPropsSI('Pcrit', None, None, None, None, fluid)
        except Exception:
            return None
        if self.HP is None or self.HP >= p_crit:
            return None
        try:
            h_dew = ThermoPropsSI('H', 'P', self.HP, 'Q', 1, fluid)
            if h >= h_dew:
                return None
            h_bub = ThermoPropsSI('H', 'P', self.HP, 'Q', 0, fluid)
        except Exception:
            return None         # pseudo-corps pur sans saturation tabulee
        if h < h_bub:
            return None         # liquide : hors du cas « compression humide »
        return (h - h_bub) / (h_dew - h_bub)

    def _check_inputs(self):
        """Entrées manquantes ou sans sens physique, nommées (10/12/2026).

        Avant : `TypeError` de PropsSI pour une entrée absente, et un rendement
        de 1,6 rendait une compression sous le travail isentropique."""
        for nom, valeur in (("Inlet.P", self.Inlet.P), ("Inlet.h", self.Inlet.h)):
            if valeur is None:
                raise MissingInputError(
                    "Compresseur : %s n'est pas renseigné (relier l'aspiration)." % nom)
        if self.HP_bar is None and self.Tcond_degC is None and self.HP is None:
            raise MissingInputError("Compresseur : donner HP_bar ou Tcond_degC.")
        nom, eta = (("rendement isentropique eta_is", self.eta_is) if self.eta_poly is None
                    else ("rendement polytropique eta_poly", self.eta_poly))
        if eta is None or not 0.0 < eta <= 1.0:
            raise ValueError("Compresseur : %s = %r, attendu entre 0 (exclu) et 1 "
                             "(0.75 pour 75 %%)." % (nom, eta))

    def calculate (self):


        stamp(self)
        # recalcul : HP, HP_bar, Tdischarge_target et Q_comp deduits au tour
        # precedent redeviennent inconnus (VB61, voir recalcul.py)
        oublier(self)
        self._check_inputs()
        if self.Tcond_degC is not None:
            publier(self, 'HP', ThermoPropsSI('P','T',self.Tcond_degC+273.15,'Q',1,self.Inlet.fluid))

        if self.HP_bar is not None:
            publier(self, 'HP', self.HP_bar*100000)
        if self.HP is not None:
            publier(self, 'HP_bar', self.HP/100000)
        
        #Inlet temperature calculation
        self.Ti_degC=ThermoPropsSI('T','P',self.Inlet.P,'H',self.Inlet.h,self.Inlet.fluid)-273.15
        
        self.So_is = ThermoPropsSI('S','P',self.Inlet.P,'H',self.Inlet.h,self.Inlet.fluid)
        self.To_is=ThermoPropsSI('T','P',self.HP,'S',self.So_is,self.Inlet.fluid)
        self.Ho_is = ThermoPropsSI('H','P',self.HP,'S',self.So_is,self.Inlet.fluid)
        
        if self.eta_poly is None:
            self.Ho_ref = (self.Ho_is-self.Inlet.h)/self.eta_is+self.Inlet.h
            self.eta_is_equivalent = self.eta_is
        else:
            from ThermodynamicCycles.Turbine.Turbine import polytropic_outlet_enthalpy
            self.Ho_ref = polytropic_outlet_enthalpy(
                self.Inlet.fluid, self.Inlet.P, self.Inlet.h, self.HP,
                self.eta_poly, self.n_stages_poly, compression=True)
            self.eta_is_equivalent = (self.Ho_is - self.Inlet.h) / (self.Ho_ref - self.Inlet.h)
        self.To_ref=ThermoPropsSI('T','P',self.HP,'H',self.Ho_ref,self.Inlet.fluid)
        self.So_ref=ThermoPropsSI('S','P',self.HP,'H',self.Ho_ref,self.Inlet.fluid)
        
               
        # Compresseur NON REFROIDI (adiabatique) par defaut : si aucune consigne de
        # temperature de refoulement (Tdischarge_target = None), ou si la consigne
        # est au-dessus du refoulement adiabatique reel, la machine est adiabatique.
        # Une consigne plus basse => compresseur refroidi jusqu'a cette temperature.
        self.discharge_quality = self._discharge_quality(self.Ho_ref)
        # `>=` : une consigne EGALE au refoulement adiabatique est adiabatique.
        # Indispensable au recalcul d'un meme objet : la branche adiabatique
        # reecrit Tdischarge_target = To_ref, et au passage suivant l'egalite
        # stricte basculait dans la branche « refroidie » (aller-retour P, T).
        if self.Tdischarge_target is None or self.Tdischarge_target >= (self.To_ref - 273.15):
            publier(self, 'Tdischarge_target', self.To_ref - 273.15)   # adiabatique
            self.To = self.To_ref
            if self.discharge_quality is not None and not self.allow_wet_discharge:
                raise WetDischargeError(
                    "Refoulement adiabatique diphasique (titre %.4f) a %.3f bar "
                    "(%s, eta_is %.3f) : compression humide. Augmenter la "
                    "surchauffe a l'aspiration, ou accepter explicitement ce "
                    "regime (allow_wet_discharge = True)."
                    % (self.discharge_quality, self.HP / 1e5, self.Inlet.fluid,
                       self.eta_is_equivalent))
            # Etat de refoulement par (P, h), sans aller-retour par (P, T) :
            # a saturation, T ne fixe pas l'etat (item 2m, PropsSI(H, P, T)
            # levait « within 1e-4 % of given p » pour un refoulement sur la
            # rosee) et hors saturation l'aller-retour n'apportait rien.
            self.Ho = self.Ho_ref
            self.So = self.So_ref
        else:
            self.To = self.Tdischarge_target + 273.15        # refroidi a la consigne
            self._check_discharge_above_dew_point()
            self.discharge_quality = None                    # vapeur, verifie ci-dessus
            self.Ho=ThermoPropsSI('H','P',self.HP,'T',self.To,self.Inlet.fluid)
            self.So=ThermoPropsSI('S','P',self.HP,'T',self.To,self.Inlet.fluid)
        
        #mass flow rate or Energy Power Calculation

        if self.Q_comp is not None:
            self.F=self.Q_comp/(self.Ho_ref-self.Inlet.h)
        else: # self.Inlet.F is not None:
            self.F=self.Inlet.F
            publier(self, 'Q_comp', self.F*(self.Ho_ref-self.Inlet.h))
        
        

        self.Q_losses=self.F*(self.Ho_ref-self.Ho)

        # debit nul (compresseur a l'arret, 03/12/2026) : rapports non definis
        # (None) au lieu d'une division par zero ; inchange pour F > 0
        self.HeatLossesRatio=self.Q_losses/self.Q_comp if self.Q_comp else None

        self.F_Sm3s=self.F/ThermoPropsSI("D", "P", 100000*1.01325, "T", (15+273.15), self.Inlet.fluid)
        self.F_Sm3h=self.F_Sm3s*3600

        self.eta_WhSm3=self.Q_comp/self.F_Sm3h if self.F_Sm3h else None
        
        # outlet connector calculation
        self.Outlet.fluid=self.Inlet.fluid
        self.Outlet.h=self.Ho
        self.Outlet.F=self.F
        self.Outlet.P=self.HP
        # composition (ex. air HUMIDE : vapeur d'eau portee en fraction
        # massique, voir FluidPort.humid_air) : la compression ne separe pas
        # les especes ; sans composition, aucun effet (02/12/2026)
        from ThermodynamicCycles.FluidPort import composition as _compo
        _compo.carry(self.Inlet, self.Outlet)

        # Results
        if not tableaux_demandes():          # point fixe d'un appelant : tableau non construit
            return
        self.df = pd.DataFrame({'Compressor': [self.Timestamp,self.Inlet.fluid,self.F,self.Q_comp/1000, self.Q_losses/1000, self.HeatLossesRatio,self.To_is-273.15,self.eta_WhSm3,self.To_is-273.15,self.Ho_is/1000,self.So_is/1000,self.To_ref-273.15,self.Ho_ref/1000,self.So_ref/1000,self.To-273.15,self.Ho/1000,self.So/1000,self.Outlet.P/100000,], },
                      index = ['Timestamp','comp_fluid','comp_F_kgs','Q_comp(KW)', 'Q_losses(KW)', 'HeatLossesRatio','Tis(°C)','eta_WhSm3',"To_is(°C)","H3is(kJ/kg)","S3is (J/kg-K)","T3ref(°C)","H3ref(kJ/kg)", "S3ref(J/kg-K)",
        "To(°C)", "Ho(kJ/kg)", "So(J/kg-K)","self.Outlet.P (bar)"])
        completer_df(self, {
            'P_aspiration(bar)': self.Inlet.P / 1e5,
            'T_aspiration(°C)': self.Ti_degC,
            'h_aspiration(kJ/kg)': self.Inlet.h / 1000,
            's_aspiration(kJ/kg-K)': self.So_is / 1000,
            's_refoulement(kJ/kg-K)': self.So / 1000,
            'Taux de compression(-)': self.HP / self.Inlet.P,
            'Rendement isentropique équivalent(-)': self.eta_is_equivalent,
            'Rendement polytropique imposé(-)': self.eta_poly,
            'Travail massique(kJ/kg)': (self.Ho_ref - self.Inlet.h) / 1000,
            'Titre au refoulement(-)': self.discharge_quality,
            'Débit standard 15°C(Sm3/h)': self.F_Sm3h,
        })

      
       
        
        