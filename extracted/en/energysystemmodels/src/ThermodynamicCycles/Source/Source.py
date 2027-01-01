import functools
import logging
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort, ThermoPropsSI
import warnings

import pandas as pd 
from datetime import datetime
from ThermodynamicCycles.results_frame import stamp


class MissingInputError(ValueError):
    """Entrée obligatoire de la source absente (``None``) au moment du calcul.

    Levée par :meth:`Object.calculate` AVANT toute arithmétique, en nommant
    l'attribut manquant : sans elle, un ``Ti_degC`` oublié finissait en
    ``TypeError: unsupported operand type(s) for +: 'NoneType' and 'float'``
    (invariant n° 2 de CLAUDE.md -- défaut relevé par le guide, corrigé le
    28/09/2026). Hérite de ``ValueError`` : un ``except ValueError`` existant
    continue de l'attraper.
    """


class StateNotComputableError(ValueError):
    """La température ne se recalcule pas depuis (P, H) pour ce fluide.

    Levée par :meth:`Object.calculate` à la place de l'ancien repli muet
    ``Ti_degC = -273,15`` (0 K), interdit par l'invariant n° 2 de CLAUDE.md.
    Le message nomme le fluide, P et H. Hérite de ``ValueError`` : un
    ``except ValueError`` existant continue de l'attraper.
    """


#: Entrées sans lesquelles l'état de sortie ne peut pas être calculé.
REQUIRED_INPUTS = ("fluid", "Pi_bar", "Ti_degC")


# --------------------------------------------------------------------------- #
# Point critique et saturation d'un MÉLANGE CoolProp (``HEOS::A[x]&B[y]``,
# ``PR::…``, ``SRK::…``) -- corrigé le 24/12/2026.
#
# MESURES AVANT CORRECTION (CoolProp 8.0.0) : la recherche du point critique
# d'un mélange HEOS coûte 0,2 s (R32/R125) à 15 s (gaz naturel à quatre corps),
# et elle était refaite à CHAQUE ``calculate()`` -- le cache de
# ``ThermoPropsSI`` ne couvre pas les grandeurs sans état (``I1 is None``) et
# ne garde jamais un échec. Or elle échoue pour la plupart des mélanges de gaz
# (air humide, fumées sèches, gaz naturel, O2/N2 en PR ou SRK), ou rend une
# valeur sans usage (1 330 bar pour des fumées à 14 % d'eau), après quoi le
# liquide saturé, qui n'existe pas, faisait échouer toute la source.
#
# Le résultat ne dépend que du nom du mélange (resp. du nom et de P) : il est
# gardé en mémoire, ÉCHEC COMPRIS (``None``). Les valeurs sont celles de
# CoolProp, inchangées ; rien n'est recodé (invariant n° 6). Les corps purs ne
# passent pas par ici : leur chemin est le chemin historique, au bit près.
# --------------------------------------------------------------------------- #

def _is_coolprop_mixture(fluid):
    """Vrai pour un mélange CoolProp à composition écrite (``X::A[x]&B[y]``) :
    même critère que ``FluidPort._mixture_props_one_flash``. Un corps pur, un
    mélange prédéfini (``R410A``), un liquide ``INCOMP::MEG[0.3]`` ou un
    dictionnaire (fumées, solution) rendent Faux."""
    return (isinstance(fluid, str) and '&' in fluid and '::' in fluid
            and '[' in fluid)


def _critical_pressure(fluid):
    """Pression critique rendue par CoolProp, ou ``None`` quand le fluide n'en
    a pas (liquide ``INCOMP::``, fumées ou solution en dictionnaire) ou que
    CoolProp ne la trouve pas (mélange)."""
    try:
        return ThermoPropsSI("Pcrit", None, None, None, None, fluid)
    except Exception:
        return None


@functools.lru_cache(maxsize=1024)
def _mixture_critical_pressure(fluid):
    """Pression critique d'un MÉLANGE, cherchée une seule fois par composition
    (échec ``None`` gardé lui aussi : il ne dépend que du nom du mélange)."""
    return _critical_pressure(fluid)


@functools.lru_cache(maxsize=4096)
def _mixture_saturation_enthalpies(fluid, P):
    """(H rosée, H bulle) d'un MÉLANGE à la pression P, ou ``None`` quand
    CoolProp ne sait pas calculer l'un des deux (fumées humides : pas de
    liquide saturé). Gardé en mémoire par (mélange, P), échec compris."""
    try:
        return (ThermoPropsSI("H", "P", P, "Q", 1, fluid),
                ThermoPropsSI("H", "P", P, "Q", 0, fluid))
    except Exception:
        return None


def clear_mixture_cache():
    """Vide les deux mémoires ci-dessus (mesure d'un temps à froid, ou après
    un changement de l'état global de CoolProp)."""
    _mixture_critical_pressure.cache_clear()
    _mixture_saturation_enthalpies.cache_clear()


#: Phase CoolProp (``PhaseSI``) -> libellé de ``fluid_quality``. Sous la
#: pression critique, un gaz plus chaud que la température critique reste
#: « vapor », comme dans le calcul historique (air à 1 bar).
_PHASE_LABELS = {
    'gas': 'vapor', 'supercritical_gas': 'vapor', 'liquid': 'liquid',
    'twophase': 'two-phase', 'supercritical': 'supercritical',
    'supercritical_liquid': 'supercritical',
}


def _below_triple_pressure(fluid, P):
    """Vrai si P est sous la pression du point triple du corps pur (CoolProp
    ``ptriple``) : il n'existe alors ni liquide ni saturation liquide-vapeur,
    et l'échec de H(P, Q) n'est pas une erreur. Faux si CoolProp ne donne pas
    de point triple pour ce fluide."""
    try:
        return P < ThermoPropsSI("ptriple", None, None, None, None, fluid)
    except Exception:
        return False


def _phase_label(fluid, P, T):
    """Libellé de phase lu dans CoolProp à (P, T) ; « unknown » s'il n'en
    donne pas."""
    from CoolProp.CoolProp import PhaseSI
    try:
        return _PHASE_LABELS.get(PhaseSI('P', P, 'T', T, fluid), 'unknown')
    except Exception:
        return 'unknown'


class Object:
    # Interface déclarée (energysystemmodels.interface) : purement descriptive, sans effet sur le calcul.
    INTERFACE = {
        'titre': 'Source de fluide (entrée du procédé)',
        'entrees': [], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'fluid', 'l': 'Fluide (nom CoolProp)', 'u': '', 'defaut': 'water'},
            {'k': 'Ti_degC', 'l': 'Température', 'u': '°C', 'defaut': 15.0},
            {'k': 'Pi_bar', 'l': 'Pression', 'u': 'bar', 'defaut': 1.01325},
            {'k': 'F', 'l': 'Débit massique', 'u': 'kg/s', 'defaut': 0.2777777},
            {'k': 'F_m3h', 'l': 'Débit volumique (au lieu du débit massique)', 'u': 'm3/h', 'defaut': None},
            {'k': 'F_Sm3h', 'l': 'Débit standard (au lieu du débit massique)', 'u': 'Sm3/h', 'defaut': None},
            {'k': 'F_Nm3h', 'l': 'Débit normal (au lieu du débit massique)', 'u': 'Nm3/h', 'defaut': None},
        ],
        'choix': [],
        'resultats': [
            {'k': 'Q', 'l': 'Puissance (enthalpie transportée)', 'u': 'W'},
            {'k': 'F_kgh', 'l': 'Débit massique', 'u': 'kg/h'},
            {'k': 'fluid_quality', 'l': 'État du fluide (liquide, vapeur…)', 'u': ''},
        ],
    }
    def __init__(self):
        self.Timestamp = None
        #Input and Output Connector
       # self.Inlet=FluidPort() 
        self.Outlet=FluidPort()

        #Input Data
        self.fluid=None #"air"
        self.Ti_degC=None #15 #♣°C
        self.Pi_bar=None #1.01325
        self.F=None
        self._debits_controles=False
        
        # Callback réseau : adapte le DÉBIT ET recalcule l'enthalpie quand la
        # PRESSION est imposée en aval (le port n'a qu'un seul callback pour F et P).
        self.Outlet.callback = self._on_outlet_change
        
        #(ISO 2533) : 288.15K (15°C) / 1.01325 bar
        self.F_Sm3s=None
        self.F_Sm3h=None


        self.F_m3s=None
        
        self.F_m3h=None
        self.F_kgh=None

        # (DIN 1343) : 273.15K (0°C) / 1.01325 bar
        self.F_Nm3s=None
        self.F_Nm3h=None

     
        
        

        #Initial Values
        
        
        self.Q=0
        self.fluid_quality="liquid"
        #: Mélange CoolProp (``X::A[x]&B[y]``) : chercher son point critique
        #: et sa saturation (titre ``Q``, ``fluid_quality``) -- calcul
        #: historique, résultat gardé en mémoire par composition. La première
        #: recherche d'une composition coûte 0,2 à 15 s (voir en tête de
        #: module) : mettre ``False`` pour un courant de gaz dont le titre
        #: n'est pas lu ; ``Q`` vaut alors ``None`` et ``fluid_quality``
        #: « unknown », ce que rend déjà un mélange sans point critique
        #: trouvé. Sans effet sur un corps pur.
        self.mixture_critical_point = True
        self.df = pd.DataFrame()
    
    def _on_outlet_change(self):
        """Dispatcher du callback unique du port : gère à la fois un changement de
        PRESSION (réseau imposé -> recalcul de h à T constante) et de DÉBIT."""
        if hasattr(self, '_calculating'):
            return
        self.on_pressure_change()
        self.on_flow_change()

    def on_pressure_change(self):
        """Callback quand self.Outlet.P change (pression réseau imposée en aval).

        Principe : la source CONSERVE sa température (Ti_degC, paramètre) et
        recalcule l'enthalpie à la nouvelle pression :
            Outlet.h = ThermoPropsSI('H','P',Outlet.P,'T',Ti_degC+273.15,fluid).
        On NE recalcule PAS T. Pi_bar suit la pression réseau vue par la source.
        """
        if hasattr(self, '_calculating') or hasattr(self, '_calculating_inverse'):
            return
        if (self.Outlet.P is None or self.Ti_degC is None or self.fluid is None):
            return
        new_pbar = self.Outlet.P / 100000.0
        if self.Pi_bar is not None and abs(new_pbar - self.Pi_bar) <= 1e-9:
            return  # pas de vrai changement
        self._calculating_inverse = True
        try:
            self.Pi_bar = new_pbar   # la source voit la pression réseau
            # T conservée (Ti_degC) ; h recalculé à la nouvelle P (attribut simple,
            # pas de nouveau callback -> pas de boucle).
            self.Outlet.h = ThermoPropsSI('H', 'P', self.Outlet.P,
                                          'T', self.Ti_degC + 273.15, self.fluid)
        except Exception:
            logging.getLogger(__name__).info("Erreur contournée : source : enthalpie non recalculée à la pression du réseau", exc_info=True)
        finally:
            if hasattr(self, '_calculating_inverse'):
                delattr(self, '_calculating_inverse')

    def on_flow_change(self):
        """
        Callback appelé lorsque self.Outlet.F change (débit demandé par le réseau en aval).
        Adapte automatiquement le débit de la source pour correspondre au réseau.
        """
        if hasattr(self, '_calculating'):
            return  # Éviter les boucles infinies pendant le calcul
        
        # Si le débit de sortie a changé (imposé par la pompe en aval), adapter
        if self.Outlet.F is not None and self.Outlet.F != self.F:
            print(f"[SOURCE-CALLBACK] flow update: {self.F:.3f} -> {self.Outlet.F:.3f} kg/s")
            self._calculating_inverse = True
            try:
                self.F = self.Outlet.F
                # Recalculer les débits volumiques avec le nouveau débit massique
                if self.Pi_bar is not None and self.Ti_degC is not None and self.fluid is not None:
                    rho = ThermoPropsSI("D", "P", 100000*self.Pi_bar, "T", (self.Ti_degC+273.15), self.fluid)
                    self.F_m3h = self.F * 3600 / rho
                    print(f"   New volumetric flow: {self.F_m3h:.2f} m3/h")
            finally:
                if hasattr(self, '_calculating_inverse'):
                    delattr(self, '_calculating_inverse')
       
    
        
    def _signaler_debits_multiples(self):
        """Au PREMIER calcul, avertit si plusieurs debits sont donnes (VB49) :
        le dernier lu l'emporte. Ensuite, tous sont des resultats."""
        if self._debits_controles:
            return
        self._debits_controles = True
        donnes = [n for n in ("F", "F_Sm3h", "F_Nm3h", "F_m3s", "F_m3h", "F_kgh",
                              "F_Sm3s", "F_Nm3s") if getattr(self, n) is not None]
        if len(donnes) > 1:
            warnings.warn("Source : plusieurs debits donnes (%s) ; seul %s est retenu"
                          % (", ".join(donnes), donnes[-1]), stacklevel=3)

    def calculate (self):
        # Entrées obligatoires : les nommer plutôt que laisser l'arithmétique
        # échouer sur None (corrigé le 28/09/2026).
        missing = [name for name in REQUIRED_INPUTS if getattr(self, name, None) is None]
        if missing:
            raise MissingInputError(
                "Source.calculate() : entrée(s) obligatoire(s) non renseignée(s) : "
                + ", ".join(missing)
                + " (fluid = nom CoolProp, Pi_bar = pression en bar, "
                "Ti_degC = température en °C)."
            )
        # Marquer le début du calcul pour éviter les callbacks récursifs
        self._signaler_debits_multiples()
        stamp(self)
        self._calculating = True
        
        try:
            if self.F_Sm3h is not None:
                self.F=self.F_Sm3h/3600*ThermoPropsSI("D", "P", 100000*1.01325, "T", (15+273.15), self.fluid)

            if self.F_Nm3h is not None:
                self.F=self.F_Nm3h/3600*ThermoPropsSI("D", "P", 100000*1.01325, "T", (0+273.15), self.fluid)
        
            if self.F_m3s is not None:
                self.F=self.F_m3s*ThermoPropsSI("D", "P", 100000*self.Pi_bar, "T", (self.Ti_degC+273.15), self.fluid)

            if self.F_m3h is not None:
                self.F=self.F_m3h/3600*ThermoPropsSI("D", "P", 100000*self.Pi_bar, "T", (self.Ti_degC+273.15), self.fluid)

            if self.F_kgh is not None:
                self.F=self.F_kgh/3600
        
            if self.F_Sm3s is not None:
                self.F=self.F_Sm3s*ThermoPropsSI("D", "P", 100000*1.01325, "T", (15+273.15), self.fluid)
        


            if self.F_Nm3s is not None:
                self.F=self.F_Nm3s*ThermoPropsSI("D", "P", 100000*1.01325, "T", (0+273.15), self.fluid)

            #print("self.F",self.F)
            if self.F is None:
                self.F=0


            self.Outlet.fluid=self.fluid
            
            # Temporairement désactiver le callback pendant la mise à jour
            temp_callback = self.Outlet.callback
            self.Outlet.callback = None
            
            self.Outlet.F=self.F
            self.Outlet.P=self.Pi_bar*100000
            
            # Réactiver le callback
            self.Outlet.callback = temp_callback

            #Inlet temperature calculation
            self.Outlet.h=ThermoPropsSI('H','P',self.Outlet.P,'T',self.Ti_degC+273.15,self.fluid)
            #print("sink h",self.Outlet.h)
            #calcul de l'état du fluid
            # Un échec de T(P, H) n'est plus remplacé par 0 K (24/12/2026,
            # invariant n° 2) : il est dit, avec le fluide, P et H. Aucun cas
            # ne passait grâce à ce repli : la masse volumique demandée
            # ensuite à 0 K échouait à son tour, avec un message sans rapport
            # (« p is not a valid number »).
            try:
                self.Ti_degC=ThermoPropsSI("T", "P", 100000*self.Pi_bar, "H", self.Outlet.h,self.fluid)-273.15
            except Exception as exc:
                raise StateNotComputableError(
                    "Source.calculate() : température non calculable depuis "
                    "(P, H) pour le fluide %r : P = %r Pa, H = %r J/kg "
                    "(enthalpie calculée à Ti_degC = %r °C). Cause : %s"
                    % (self.fluid, 100000*self.Pi_bar, self.Outlet.h,
                       self.Ti_degC, exc)) from exc

            # Pression critique : indisponible pour un liquide INCOMPRESSIBLE
            # CoolProp (eau glycolee, saumures, caloporteurs -- 2026-09-24). Un
            # tel liquide n'a ni point critique ni titre : il est monophasique
            # par construction. Les corps purs gardent leur chemin inchange.
            # Un MELANGE passe par les memoires du haut du module (24/12/2026).
            mixture = _is_coolprop_mixture(self.fluid)
            if not mixture:
                pressure_critical = _critical_pressure(self.fluid)
            elif self.mixture_critical_point:
                pressure_critical = _mixture_critical_pressure(self.fluid)
            else:
                pressure_critical = None
            incompressible = 'INCOMP::' in str(self.fluid).upper()

            # Saturation (H rosee, H bulle) : seulement sous la pression
            # critique, et seulement si elle existe. None = pas de saturation
            # liquide-vapeur a cette pression (le titre n'est alors pas defini).
            subcritical = (pressure_critical is not None
                           and (100000*self.Pi_bar)<pressure_critical) #comparer à la pression critique
            saturation = None
            if subcritical and mixture:
                saturation = _mixture_saturation_enthalpies(self.fluid, 100000*self.Pi_bar)
            elif subcritical:
                try:
                    saturation = (ThermoPropsSI("H", "P", 100000*self.Pi_bar, "Q", 1, self.fluid),
                                  ThermoPropsSI("H", "P", 100000*self.Pi_bar, "Q", 0, self.fluid))
                except ValueError:
                    # Corps pur SOUS son point triple (CO2 a 0,1 bar : point
                    # triple a 5,18 bar) : ni liquide ni saturation, mais
                    # l'etat gazeux est defini et CoolProp le calcule. Toute
                    # autre erreur de saturation remonte, comme avant.
                    if not _below_triple_pressure(self.fluid, 100000*self.Pi_bar):
                        raise

            if pressure_critical is None:
                self.Q = None
                self.fluid_quality = "liquid" if incompressible else "unknown"
            elif subcritical and saturation is None:
                # Pas de saturation a cette pression : titre non defini (None,
                # jamais une valeur inventee). Corps pur sous le point triple :
                # phase lue dans CoolProp. Melange : « unknown », comme un
                # melange sans point critique trouve.
                self.Q = None
                self.fluid_quality = ("unknown" if mixture else _phase_label(
                    self.fluid, 100000*self.Pi_bar, self.Ti_degC+273.15))
            elif subcritical:
                Hv, Hl = saturation
                self.Q=1-((Hv-self.Outlet.h)/(Hv-Hl))
            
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
            
         
            if subcritical and self.Q is not None:
                if self.Q>1:
                    self.F_m3s=self.Outlet.F/ThermoPropsSI("D", "P", 100000*self.Pi_bar, "T", (self.Ti_degC+273.15), self.fluid)
                elif (self.Q<=1 and self.Q>=0):
                    self.F_m3s=self.Q*self.Outlet.F/ThermoPropsSI("D", "P", 100000*self.Pi_bar, "Q", 1, self.fluid)+(1-self.Q)*self.Outlet.F/ThermoPropsSI("D", "P", 100000*self.Pi_bar, "Q", 0, self.fluid)
                else:
                    self.F_m3s=self.Outlet.F/ThermoPropsSI("D", "P", 100000*self.Pi_bar, "T", (self.Ti_degC+273.15), self.fluid)        
            else:    
                self.F_m3s=self.Outlet.F/ThermoPropsSI("D", "P", 100000*self.Pi_bar, "T", (self.Ti_degC+273.15), self.fluid)
        
            try:
                self.F_Sm3s=self.Outlet.F/ThermoPropsSI("D", "P", 100000*1.01325, "T", (15+273.15), self.fluid)
            except Exception:
                if pressure_critical is not None and not mixture:
                    raise
                # liquide INCOMP hors de son domaine a 15 degC, ou melange
                # sans etat calculable a 15 degC : pas de debit
                # << standard >>, plutot qu'une valeur extrapolee
                self.F_Sm3s = None
            try:
                self.F_Nm3s=self.Outlet.F/ThermoPropsSI("D", "P", 100000*1.01325, "T", (0+273.15), self.fluid)
                self.F_Nm3h=self.F_Nm3s*3600
            except:
                self.F_Nm3s=None
                self.F_Nm3h=None


            self.F_Sm3h=self.F_Sm3s*3600 if self.F_Sm3s is not None else None
        

            self.F_m3h=self.F_m3s*3600
            self.F_kgh=self.Outlet.F*3600


            self.Outlet.calculate_properties()

            self.df = pd.DataFrame({'Source': [self.Timestamp,self.Outlet.fluid,round(self.Ti_degC,1),round(self.Pi_bar,2),(round(self.F_Sm3h,1) if self.F_Sm3h is not None else None),self.F_Nm3h,round(self.F_m3h,1),round(self.F_kgh,3),round(self.F,3),round(self.F_m3s,3),(round(self.F_Sm3s,3) if self.F_Sm3s is not None else None),self.Outlet.h], },
                      index = ['Timestamp','fluid','Ti_degC','Pi_bar','F_Sm3h','F_Nm3h','F_m3h', 'F_kgh','F_kgs','F_m3s','F_Sm3s','self.Outlet.h'])

            #réinitialiser les débits
            self.F_Sm3s=None
            self.F_Nm3s=None

            self.F_m3s=None
            self.F_Sm3h=None
            self.F_Nm3h=None
            self.F_m3h=None
            self.F_kgh=None
        
        finally:
            # Retirer le flag de calcul
            if hasattr(self, '_calculating'):
                delattr(self, '_calculating')
        
 
